"""Session state, numerical advancement, diagnosis and comparison. No UI imports."""
import copy
import csv
import io
import json
import math
import random
import time
import uuid
from dataclasses import asdict
import numpy as np
from model import (Settings, DEFAULT_CONTROLS, FAULTS, clean_controls,
                   initial_state, operating_point, comfort, band_fraction,
                   thermodynamics, pack)
from scenarios import SCENARIOS, environment, timeline, objectives
from features import (DEFAULT_HARDWARE,CATALOG,RACE_SCENARIOS,configure,design_preview,
                      optimize,fingerprint,Competition,energy_flows)

VERSION='3.0 · Design and competition lab'


class Simulator:
    def __init__(self):
        self.schema_version=3
        self.hardware=dict(DEFAULT_HARDWARE)
        self.cases=[]
        self.serial=0
        self.download=None
        self.reset('Free play',23)

    def reset(self,name=None,seed=None):
        name=name or self.name
        if name not in SCENARIOS: raise ValueError('Unknown scenario.')
        self.name=name; self.seed=int(seed if seed is not None else self.seed)
        self.run_id=uuid.uuid4().hex
        if not 0<=self.seed<=99999: raise ValueError('Seed must be 0–99999.')
        self.spec=SCENARIOS[name]
        self.settings=configure(Settings(initial_c=self.spec['initial']),self.hardware)
        self.controls=dict(DEFAULT_CONTROLS)
        self.optimization=None;self.race=None
        self.workshop_preview=design_preview(self.hardware,self.settings)
        self.state=initial_state(self.settings); self.time=0.; self.running=False
        self.speed=20.; self.last_wall=time.monotonic()
        fault=self.spec.get('fault')
        self.scheduled_fault=random.Random(self.seed).choice(FAULTS) if fault=='random' else fault
        self.injected_fault=None; self.injected_at=None; self.serviced=False; self.service_end=None
        self.identified=False; self.attempts=[]; self.events=[]
        self.selected_component=None; self.inspected=[]; self.diagnosis_feedback=''
        self.alert_state={}
        self.training=name!='Mystery fault'
        self.comfort_seconds=self.evaluated_seconds=self.score_seconds=self.violation_seconds=0.
        self.target_time=0. if self.settings.initial_c<=25 else None
        self.message='Ready. Start the run or advance one step.'
        self.download=None
        self.history=[self.row()]
        self.refresh_alerts(log=False)

    def fault_at(self,t):
        if self.serviced: return None
        if self.injected_fault and t>=self.injected_at: return self.injected_fault
        if self.scheduled_fault and t>=self.spec['onset']: return self.scheduled_fault
        return None

    def point(self,t,y):
        fault=self.fault_at(t)
        controls=self.controls
        if self.service_end is not None and t<self.service_end:
            controls=dict(controls,on=False)
        return operating_point(y[0],controls,environment(self.name,t,self.controls),self.settings,fault)

    def row(self):
        p=self.point(self.time,self.state)
        stored=self.settings.capacity*(self.state[0]-self.settings.initial_c-273.15)
        ce=stored-(self.state[1]-self.state[2])
        oe=stored-(self.state[1]+self.state[3]-self.state[4]-self.state[5])
        scale=max(abs(stored),abs(self.state[1]),abs(self.state[2]),1.)
        return dict(time_s=self.time,cabin_c=float(self.state[0]-273.15),**p,
            mass_kg=self.settings.mass,volume_m3=self.settings.volume,
            energy_kwh=float(self.state[3]/3.6e6),cooling_j=float(self.state[2]),
            turbine_j=float(self.state[6]),stored_j=float(stored),
            load_j=float(self.state[1]),external_j=float(self.state[3]),
            hx_j=float(self.state[4]),recovery_loss_j=float(self.state[5]),
            door_j=float(self.state[7]),solar_j=float(self.state[8]),
            cabin_error_j=float(ce),overall_error_j=float(oe),relative_error=float(max(abs(ce),abs(oe))/scale),
            comfort_score=comfort(self.state[0]-273.15),
            setpoint=self.controls['setpoint'],automatic=self.controls['automatic'])

    def event(self,text,kind='action'):
        self.events.append(dict(time_s=self.time,text=text,kind=kind))

    def warning_items(self,row):
        items=[]
        def add(code,label,level):items.append(dict(code=code,label=label,level=level))
        if self.fault_at(self.time):add('PACK_FAULT','PACK FAULT — diagnose from instruments','warning')
        if self.controls['on'] and self.service_end is None and row['actual_flow']<.02:
            add('PACK_FLOW_LOST','PACK FLOW LOST','warning')
        elif row['actual_flow']<.7*row['requested_flow']:
            add('LOW_FLOW','LOW FLOW — measured below command','caution')
        if self.controls['automatic'] and self.controls['on'] and self.service_end is None and self.controls['flow']>0 and row['requested_flow']>=self.controls['flow']-.001:
            add('FLOW_CEILING','AUTO AT FLOW CEILING','caution')
        if row['cabin_c']<22:add('CABIN_COLD','CABIN TOO COLD','caution')
        if row['cabin_c']>25:add('CABIN_HOT','CABIN TOO HOT','caution')
        if not 15<=row['cabin_c']<=32:add('CABIN_LIMIT','CABIN TEMPERATURE LIMIT','warning')
        if row['cooling_w']<0:add('WARM_SUPPLY','SUPPLY WARMER THAN CABIN','caution')
        if row['t2_c']>276.85:add('COMP_HOT','COMPRESSOR OVER-TEMPERATURE','warning')
        if row['external_w']>self.settings.power_limit_w:add('POWER_LIMIT','POWER LIMIT EXCEEDED','warning')
        if row['t4_c']<0 and row['actual_flow']>0:add('DRY_SUPPLY','SUBFREEZING SUPPLY — dry-air model','advisory')
        if row['door_open']>0:add('DOOR_OPEN','DOOR OPEN — balanced ground exchange','advisory')
        if self.service_end is not None:add('SERVICE','GROUND SERVICE IN PROGRESS','advisory')
        return items

    def refresh_alerts(self,row=None,log=True):
        items=self.warning_items(row or self.row())
        codes={x['code'] for x in items}
        for code,old in self.alert_state.items():
            if old['active'] and code not in codes:
                old['active']=False
                if log:self.event('Cleared: '+old['label'],'clear')
        for item in items:
            previous=self.alert_state.get(item['code'])
            if previous is None or not previous['active']:
                item.update(active=True,acknowledged=False,since_s=self.time,
                            occurrence=(previous['occurrence']+1 if previous else 1))
                self.alert_state[item['code']]=item
                if log:self.event(item['label'],'alert' if item['level']!='advisory' else 'advisory')

    def active_alerts(self):
        return [copy.deepcopy(x) for x in self.alert_state.values() if x['active']]

    def finished(self):
        return self.time>=self.spec['duration'] or not 200<self.state[0]<360

    def advance(self,seconds,dt=1.):
        seconds=float(seconds)
        if not math.isfinite(dt) or dt<=0: raise ValueError('Time step must be positive.')
        if not math.isfinite(seconds) or not 0<=seconds<=120: raise ValueError('Advance must be 0–120 s.')
        if self.finished(): self.running=False; return
        end=min(self.time+seconds,self.spec['duration'])
        while self.time<end-1e-9:
            t=self.time
            h=min(dt,end-t)
            # Break at every disturbance/service boundary, including fractional requests.
            boundaries=[self.spec.get('onset',float('inf')),300.,600.]
            if self.service_end is not None: boundaries.append(self.service_end)
            for boundary in boundaries:
                if t<boundary<t+h: h=boundary-t
            before=self.row()
            fault_before=self.fault_at(t)
            def rhs(evaluate,y):
                p=self.point(evaluate,y)
                return np.array([(p['load_w']-p['cooling_w'])/self.settings.capacity,
                    p['load_w'],p['cooling_w'],p['external_w'],p['hx_w'],p['loss_w'],p['turbine_w'],
                    p['door_w'],p['solar_w']])
            # RK4, ≤1 s by default. Use the left limit at a discontinuous right boundary.
            right=math.nextafter(t+h,t)
            y=self.state
            k1=rhs(t,y); k2=rhs(t+h/2,y+h*k1/2); k3=rhs(t+h/2,y+h*k2/2); k4=rhs(right,y+h*k3)
            self.state=y+h*(k1+2*k2+2*k3+k4)/6
            self.time=t+h
            if self.service_end is not None and self.time>=self.service_end-1e-9:
                self.serviced=True; self.service_end=None
                self.message='Simulated ground service completed. Switch the pack on when ready.'
                self.event('Simulated ground service completed','service')
            after=self.row()
            if not fault_before and self.fault_at(self.time):
                self.event('Equipment disturbance: inspect the instruments','disturbance')
            if before['door_open']!=after['door_open']:
                self.event('Scheduled doors '+('open' if after['door_open'] else 'closed'),'environment')
            self.refresh_alerts(after)
            grace=self.spec.get('grace',0)
            if self.time>grace:
                fraction=min(h,self.time-grace)/h
                left_temp=before['cabin_c']+(after['cabin_c']-before['cabin_c'])*(1-fraction)
                self.comfort_seconds+=h*fraction*band_fraction(left_temp,after['cabin_c'])
                self.evaluated_seconds+=h*fraction
            self.score_seconds+=h*(comfort(before['cabin_c'])+comfort(after['cabin_c']))/2
            bad=lambda r: r['t2_c']>276.85 or r['external_w']>self.settings.power_limit_w or not 15<=r['cabin_c']<=32
            if bad(before) or bad(after): self.violation_seconds+=h
            if self.target_time is None and after['cabin_c']<=25:
                self.target_time=self.time
            if not self.history or self.time>self.history[-1]['time_s']+1e-9: self.history.append(after)
            if not 200<self.state[0]<360: self.running=False; break
        if self.finished(): self.running=False

    def stats(self):
        last=self.row()
        pct=100*self.comfort_seconds/self.evaluated_seconds if self.evaluated_seconds else 0.
        diagnosed=any(x['correct'] and x['actual']!='No equipment fault' for x in self.attempts)
        fault_ok=not self.scheduled_fault or (diagnosed and self.serviced)
        budget=self.spec.get('budget')
        budget_ok=budget is None or last['energy_kwh']<=budget
        cooldown_ok=self.name!='Cabin cooldown' or (self.target_time is not None and self.target_time<=600)
        complete=self.time>=self.spec['duration']
        passed=(complete and pct>=90 and self.violation_seconds==0 and last['relative_error']<1e-6
                and fault_ok and budget_ok and cooldown_ok)
        correct=[x for x in self.attempts if x['correct'] and x['actual']!='No equipment fault']
        accuracy=100*sum(x['correct'] for x in self.attempts)/len(self.attempts) if self.attempts else None
        return dict(comfort_time_pct=pct,average_score=self.score_seconds/self.time if self.time else last['comfort_score'],
            energy_kwh=last['energy_kwh'],peak_power_kw=max(r['external_w'] for r in self.history)/1000,
            run_cop=last['cooling_j']/last['external_j'] if last['external_j']>1e-6 and last['cooling_j']>0 else None,
            limit_seconds=self.violation_seconds,complete=complete,passed=bool(passed),
            diagnosis_accuracy=accuracy,response_seconds=correct[0]['response_s'] if correct else None,
            target_time_s=self.target_time,fault_repaired=self.serviced,energy_budget=budget)

    def diagnose(self,choice):
        if choice not in FAULTS+['No equipment fault']: raise ValueError('Unknown diagnosis.')
        actual=self.fault_at(self.time) or 'No equipment fault'
        correct=choice==actual
        onset=self.injected_at if self.injected_fault else self.spec.get('onset',self.time)
        response=max(0.,self.time-onset)
        self.attempts.append(dict(time_s=self.time,choice=choice,actual=actual,correct=correct,response_s=response))
        if correct and actual!='No equipment fault':
            self.identified=True
            self.message='Correct diagnosis. Isolate the pack, then request simulated ground service.'
        elif correct: self.message='Correct: no active equipment fault at this time.'
        else: self.message='Diagnosis does not match. Compare commanded/measured flow and all four state temperatures.'
        row=self.row()
        lessons={'Compressor trip':'A trip isolates the pack: actual flow and compressor power fall to zero.',
            'Heat-exchanger blockage':'Blockage reduces heat rejection; compare state 3 and supply temperature with the healthy reference at the same inlet conditions.',
            'Airflow restriction':'A restriction lowers actual flow relative to the command, reducing delivered cooling.',
            'No equipment fault':'A high cabin temperature can also result from passenger, door or sunlight heat loads.'}
        self.diagnosis_feedback=(('Correct. ' if correct else 'Recheck your hypothesis. ')+lessons[choice]+
            f" Measured/commanded flow: {row['actual_flow']:.2f}/{row['requested_flow']:.2f} kg/s; compressor power: {row['compressor_w']/1000:.1f} kW.")
        self.event('Diagnosis: '+choice+(' — correct' if correct else ' — incorrect'),'diagnosis')

    def handle(self,action,data=None):
        data=data or {}
        if action=='controls':
            changes=data.get('changes',{})
            if self.name!='Free play' and any(k in changes for k in ('passengers','outside_c','effectiveness','other_kw','door_open','solar_wm2')):
                raise ValueError('Mission environment follows its schedule.')
            validated=clean_controls(self.controls,changes)
            if validated['flow']>self.settings.flow_limit:raise ValueError('Airflow exceeds installed compressor capacity.')
            self.controls=validated
            self.event('Controls: '+', '.join(f'{k}={v}' for k,v in changes.items()))
            self.events[-1]['changes']=dict(changes)
            self.history[-1]=self.row()
        elif action=='optimize':
            if self.race and self.race.running:raise ValueError('Pause the competition before optimizing the flight deck.')
            self.optimization=optimize(self,data.get('min_supply_c',0.))
            self.message=self.optimization['status']
        elif action=='apply_optimum':
            result=self.optimization
            if self.running or not result or not result['best'] or result.get('applied') or result['token']!=fingerprint(self):
                raise ValueError('Recommendation expired or unavailable. Pause and search again.')
            best=result['best']
            self.controls=clean_controls(self.controls,{k:best[k] for k in ('on','automatic','flow','ratio')})
            self.history[-1]=self.row();self.event('Applied current-state minimum-power grid recommendation')
            self.optimization=dict(result,applied=True,token=fingerprint(self))
            self.message='Recommended MANUAL settings applied. Monitor changing loads; this is a snapshot optimum.'
        elif action=='workshop_preview':
            self.workshop_preview=design_preview(data.get('choices',{}),self.settings)
        elif action=='install_hardware':
            if self.running or self.time>0 or (self.race and self.race.running):
                raise ValueError('Pause and reset the flight-deck run before installing equipment. Equipment stays fixed during each run.')
            choices=data.get('choices',{})
            preview=design_preview(choices,self.settings)
            budget=float(data.get('budget',150));mass_limit=float(data.get('mass_limit',300))
            if not math.isfinite(budget) or not 1<=budget<=1000 or not math.isfinite(mass_limit) or not 1<=mass_limit<=1000:
                raise ValueError('Design budget and mass limit must be finite values from 1 to 1000.')
            if preview['cost']>budget or preview['mass_kg']>mass_limit:
                raise ValueError('This design exceeds your selected budget or mass limit.')
            self.hardware=dict(choices);self.reset(self.name,self.seed)
            self.event('Installed teaching hardware: '+', '.join(self.hardware.values()),'equipment')
            self.message='Hardware installed. The flight-deck run starts fresh; catalog cost/mass are teaching assumptions.'
        elif action=='race_create':
            if self.running:raise ValueError('Pause the flight-deck run before creating a competition.')
            self.race=Competition(self,data.get('scenario','Boarding'))
        elif action in ('race_start','race_pause','race_step','race_controls','race_speed','race_export'):
            if self.race is None:raise ValueError('Create a competition first.')
            if action=='race_start':
                if self.race.player.finished() or self.race.auto.finished():raise ValueError('Create a new competition after completion.')
                self.running=False;self.race.running=True;self.race.last_wall=time.monotonic()
            elif action=='race_pause':self.race.running=False
            elif action=='race_step':
                if self.race.running:raise ValueError('Pause the competition before stepping.')
                self.race.advance(data.get('seconds',60))
            elif action=='race_controls':self.race.controls(data.get('changes',{}))
            elif action=='race_speed':
                value=float(data.get('value',20))
                if value not in (1.,5.,20.,60.):raise ValueError('Invalid competition playback speed.')
                self.race.speed=value
            elif action=='race_export':
                self.download=dict(token=str(uuid.uuid4()),text=json.dumps(self.race.export(),allow_nan=False,indent=2),mime='application/json',filename='player_vs_auto.json')
        elif action=='inspect':
            component=data.get('component')
            if component not in ('compressor','heat_exchanger','turbine','cabin','flow'):
                raise ValueError('Unknown component.')
            self.selected_component=component
            if component not in self.inspected:
                self.inspected.append(component)
                self.event('Inspected '+component.replace('_',' '),'inspection')
        elif action=='acknowledge':
            for alert in self.alert_state.values():
                if alert['active']:alert['acknowledged']=True
            self.event('Acknowledged active warnings; causes remain active','acknowledge')
        elif action=='start':
            if self.race:self.race.running=False
            if not self.finished(): self.running=True; self.last_wall=time.monotonic()
        elif action=='pause_all':
            self.running=False
            if self.race:self.race.running=False
        elif action=='pause': self.running=False
        elif action=='step':
            if self.running: raise ValueError('Pause before using Step.')
            self.advance(data.get('seconds',5))
        elif action=='tick':
            if self.race:self.race.tick()
            if self.running:
                now=time.monotonic()
                # Limit elapsed wall time so a background tab does not skip a mission.
                elapsed=min(1.,max(0.,now-self.last_wall))
                if elapsed>=.4:
                    self.advance(min(120.,elapsed*self.speed));self.last_wall=now
        elif action=='reset': self.reset(self.name,self.seed)
        elif action=='scenario': self.reset(data.get('name','Free play'),data.get('seed',23))
        elif action=='speed':
            value=float(data['value'])
            if value not in (1.,5.,20.,60.): raise ValueError('Invalid playback speed.')
            self.speed=value
        elif action=='training': self.training=bool(data['enabled'])
        elif action=='inject':
            if self.name!='Free play': raise ValueError('Inject faults only in Free play.')
            fault=data.get('fault')
            if fault not in FAULTS: raise ValueError('Unknown fault.')
            if self.fault_at(self.time) or self.service_end is not None: raise ValueError('Resolve the current fault first.')
            self.injected_fault=fault; self.injected_at=self.time;self.serviced=False;self.identified=False
            self.event('Equipment disturbance introduced','disturbance')
        elif action=='diagnose': self.diagnose(data.get('choice'))
        elif action=='service':
            if not self.fault_at(self.time): raise ValueError('No active fault needs service.')
            if not self.identified: raise ValueError('Diagnose the fault before service.')
            if self.controls['on']: raise ValueError('Switch PACK to ISOLATE before service.')
            if self.service_end is not None: raise ValueError('Service is already in progress.')
            self.service_end=self.time+60.; self.event('Simulated ground service started (60 s)','service')
            self.message='Ground service in progress. Advance simulation time by 60 s. This is a teaching action, not an in-flight repair procedure.'
        elif action=='save':
            if self.running: raise ValueError('Pause before saving a case.')
            if self.time<=0: raise ValueError('Advance the simulation before saving.')
            if len(self.cases)>=8: raise ValueError('Export or clear saved cases before saving more (limit 8).')
            self.serial+=1
            label=str(data.get('label','')).strip()[:70] or f'Case {self.serial}: {self.name}'
            self.cases.append(dict(label=label,scenario=self.name,seed=self.seed,
                settings=asdict(self.settings),hardware=dict(self.hardware),stats=self.stats(),controls=copy.deepcopy(self.controls),
                history=copy.deepcopy(self.history),events=copy.deepcopy(self.events),
                attempts=copy.deepcopy(self.attempts)))
            self.message='Case saved. Open Compare runs.'
        elif action=='clear_cases': self.cases=[]
        elif action in ('export_csv','export_json','export_cases'):
            if action=='export_csv':
                buffer=io.StringIO(); writer=csv.DictWriter(buffer,fieldnames=list(self.history[0]))
                writer.writeheader();writer.writerows(self.history)
                text=buffer.getvalue();mime='text/csv';filename='cabin_run.csv'
            else:
                obj=self.cases if action=='export_cases' else dict(version=VERSION,scenario=self.name,seed=self.seed,
                    settings=asdict(self.settings),hardware=dict(self.hardware),history=self.history,controls=self.controls,
                    events=self.events,diagnoses=self.attempts,stats=self.stats())
                text=json.dumps(obj,indent=2);mime='application/json';filename='saved_cases.json' if action=='export_cases' else 'cabin_run.json'
            self.download=dict(token=str(uuid.uuid4()),text=text,mime=mime,filename=filename)
        else: raise ValueError('Unknown action.')
        self.refresh_alerts()
        return self.payload()

    def payload(self):
        row=self.row(); fault=self.fault_at(self.time)
        status='TOO COLD' if row['cabin_c']<22 else 'TOO HOT' if row['cabin_c']>25 else 'COMFORTABLE'
        alerts=self.active_alerts()
        alarms=[x['label'] for x in alerts]
        plotkeys=['time_s','cabin_c','setpoint','passengers','energy_kwh','comfort_score',
                  'actual_flow','requested_flow','cooling_w','load_w','external_w','pressure_kpa','mass_kg',
                  'cop','door_w','solar_w','door_open','solar_wm2','shade','cabin_error_j','overall_error_j','relative_error']
        sample=lambda history:[{k:r[k] for k in plotkeys} for i,r in enumerate(history) if i%5==0 or i==len(history)-1]
        cases=[dict(label=x['label'],scenario=x['scenario'],seed=x['seed'],stats=x['stats'],controls=copy.deepcopy(x['controls']),
                    settings=x['settings'],hardware=x.get('hardware',{}),history=sample(x['history'])) for x in self.cases]
        visible_events=copy.deepcopy(self.events)
        reference_controls=dict(self.controls,**environment(self.name,self.time,self.controls))
        reference_controls['flow']=row['requested_flow']
        reference=pack(self.state[0],reference_controls,self.settings)
        return dict(row=row,controls=self.controls,running=self.running,speed=self.speed,
            version=VERSION,run_id=self.run_id,thermo=thermodynamics(row,self.settings),healthy_reference=reference,
            settings=asdict(self.settings),energy_flows=energy_flows(row,self.settings),
            equipment=dict(catalog=CATALOG,installed=design_preview(self.hardware,self.settings),preview=self.workshop_preview),
            optimizer=dict(self.optimization,stale=self.optimization['token']!=fingerprint(self)) if self.optimization else None,
            competition=self.race.payload() if self.race else None,race_scenarios=RACE_SCENARIOS,
            alerts=alerts,inspection=dict(selected=self.selected_component,visited=list(self.inspected)),
            diagnosis_feedback=self.diagnosis_feedback,objectives=objectives(self.name),
            time_s=self.time,duration=self.spec['duration'],scenario=self.name,seed=self.seed,
            description=self.spec['description'],scenarios=[dict(name=k,**{a:b for a,b in v.items() if a not in ('fault','onset')}) for k,v in SCENARIOS.items()],
            status=status,alarms=alarms,training=self.training,
            fault_label=fault if fault and (self.training or self.identified) else 'Unidentified fault' if fault else 'No active fault',
            fault_active=bool(fault),identified=self.identified,
            service_remaining=max(0.,self.service_end-self.time) if self.service_end is not None else 0,
            message=self.message,stats=self.stats(),history=sample(self.history),cases=cases,
            events=visible_events,timeline=timeline(self.name),download=self.download,
            model_stopped=not 200<self.state[0]<360)
