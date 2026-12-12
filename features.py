"""V3 design tools: teaching equipment, discrete optimization and a fair AUTO race.

Catalog costs/masses are invented design assumptions, not retail/aircraft data.
The optimizer is a current-state grid search, not a flight controller or forecast.
"""
from dataclasses import asdict,replace
import hashlib,json,math,time
from model import Settings,pack,cabin_loads,clean_controls

CATALOG={
 'compressor':[
  dict(id='standard',name='Standard compressor',mass_kg=55,cost=30,eta=.80,flow_limit=3.,power_limit_w=150000.),
  dict(id='efficient',name='Efficient compressor',mass_kg=65,cost=50,eta=.88,flow_limit=2.4,power_limit_w=140000.),
  dict(id='high_capacity',name='High-capacity compressor',mass_kg=85,cost=45,eta=.76,flow_limit=4.,power_limit_w=180000.)],
 'heat_exchanger':[
  dict(id='standard',name='Standard exchanger',mass_kg=70,cost=25,eps_multiplier=1.,outside_flow=5.),
  dict(id='compact',name='Compact exchanger',mass_kg=40,cost=15,eps_multiplier=.85,outside_flow=4.),
  dict(id='large',name='Large exchanger',mass_kg=110,cost=40,eps_multiplier=1.15,outside_flow=6.5)],
 'turbine':[
  dict(id='standard',name='Standard turbine',mass_kg=35,cost=20,eta=.85,recovery_eta=.90),
  dict(id='efficient',name='Efficient turbine',mass_kg=45,cost=35,eta=.92,recovery_eta=.94),
  dict(id='lightweight',name='Lightweight turbine',mass_kg=22,cost=12,eta=.78,recovery_eta=.87)]}
DEFAULT_HARDWARE={key:'standard' for key in CATALOG}
RACE_SCENARIOS=['Boarding','Deplaning','Hot day','Energy saver','Cabin cooldown']


def equipment(choices):
    if not isinstance(choices,dict) or set(choices)!=set(CATALOG):
        raise ValueError('Choose one compressor, heat exchanger and turbine.')
    selected={}
    for key,items in CATALOG.items():
        match=next((x for x in items if x['id']==choices[key]),None)
        if match is None:raise ValueError('Unknown '+key+' option.')
        selected[key]=dict(match)
    return selected


def configure(settings,choices):
    parts=equipment(choices);c=parts['compressor'];h=parts['heat_exchanger'];t=parts['turbine']
    return replace(settings,compressor_eta=c['eta'],turbine_eta=t['eta'],
        recovery_eta=t['recovery_eta'],outside_flow=h['outside_flow'],
        exchanger_multiplier=h['eps_multiplier'],flow_limit=c['flow_limit'],
        power_limit_w=c['power_limit_w'])


def workshop(choices,settings,controls):
    parts=equipment(choices);candidate=configure(settings,choices)
    c=dict(controls,on=True,automatic=False,flow=min(1.5,candidate.flow_limit))
    r=pack(296.65,c,candidate)
    return dict(choices=dict(choices),parts=parts,mass_kg=sum(x['mass_kg'] for x in parts.values()),
        cost=sum(x['cost'] for x in parts.values()),settings=asdict(candidate),
        reference=r,reference_description='Steady snapshot at 23.5 °C cabin, 30 °C outside, pressure ratio 2, 1.5 kg/s command; no fault. Not a mission energy prediction.')


def design_preview(choices,settings):
    # A common reference makes hardware comparisons reproducible.
    from model import DEFAULT_CONTROLS
    return workshop(choices,settings,dict(DEFAULT_CONTROLS,outside_c=30,ratio=2))


def fingerprint(sim):
    data=dict(run_id=sim.run_id,time=sim.time,state=sim.state.tolist(),controls=sim.controls,
              settings=asdict(sim.settings),fault=bool(sim.fault_at(sim.time)),service=sim.service_end)
    return hashlib.sha256(json.dumps(data,sort_keys=True,allow_nan=False).encode()).hexdigest()


def optimize(sim,min_supply_c=0.):
    if sim.running:raise ValueError('Pause the flight-deck run before optimizing.')
    if sim.finished():raise ValueError('Reset the completed run before optimizing.')
    if sim.fault_at(sim.time) or sim.service_end is not None:
        raise ValueError('Resolve the equipment fault/service before searching healthy settings.')
    min_supply_c=float(min_supply_c)
    if not math.isfinite(min_supply_c) or not -20<=min_supply_c<=20:
        raise ValueError('Minimum supply temperature must be between −20 and 20 °C.')
    from scenarios import environment
    c=dict(sim.controls,**environment(sim.name,sim.time,sim.controls))
    load=cabin_loads(sim.state[0],c,sim.settings)['load_w']
    required=max(0.,load+sim.settings.capacity*(sim.state[0]-273.15-c['setpoint'])/240.)
    # Search the full installed flow envelope; the user must explicitly Apply.
    ratios=[round(1.2+i*.05,2) for i in range(57)]
    flows=[round(i*.05,8) for i in range(1,int(round(sim.settings.flow_limit/.05))+1)]
    feasible=[];samples=[];evaluated=0
    best=None
    if required<1e-8:
        best=dict(flow=0.,ratio=c['ratio'],on=False,automatic=False,power_kw=0.,cooling_kw=0.,cop=None,supply_c=sim.state[0]-273.15,compressor_c=sim.state[0]-273.15)
    for ratio in ratios:
        for flow in flows:
            r=pack(sim.state[0],dict(c,on=True,automatic=False,flow=flow,ratio=ratio),sim.settings)
            evaluated+=1
            eligible=(r['cooling_w']>=required-1e-6 and r['external_w']>0 and
                r['external_w']<=sim.settings.power_limit_w and r['t2_c']<=276.85 and
                r['t4_c']>=min_supply_c)
            point=dict(flow=flow,ratio=ratio,power_kw=r['external_w']/1000,
                cooling_kw=r['cooling_w']/1000,cop=r['cop'],supply_c=r['t4_c'],compressor_c=r['t2_c'],
                on=True,automatic=False)
            if eligible:
                feasible.append(point)
                if best is None or point['power_kw']<best['power_kw']:best=point
            if evaluated%8==0:samples.append(dict(**point,feasible=bool(eligible)))
    current=sim.row()
    return dict(applied=False,token=fingerprint(sim),at_s=sim.time,required_kw=required/1000,load_kw=load/1000,
        min_supply_c=min_supply_c,limits=dict(flow_kg_s=sim.settings.flow_limit,shaft_kw=sim.settings.power_limit_w/1000,compressor_k=550),evaluated=evaluated,feasible_count=len(feasible),best=best,
        samples=samples,current_power_kw=current['external_w']/1000,
        current_meets_demand=bool(current['cooling_w']>=required-1e-6),
        method='Lowest external shaft power on a 0.05 pressure-ratio × 0.05 kg/s grid, with installed flow/power limits, compressor outlet ≤550 K and the chosen minimum supply temperature. Cooling demand includes the current load and 240 s setpoint correction. Current-state snapshot, not a mission optimum.',
        status='Feasible recommendation found.' if best else 'No feasible setting found. Inspect demand, supply-temperature constraint or hardware capacity.')


class Competition:
    """Two independent simulators, common conditions and one synchronized clock."""
    def __init__(self,parent,scenario):
        if scenario not in RACE_SCENARIOS:raise ValueError('Select a non-fault competition scenario.')
        from engine import Simulator
        self.player=Simulator();self.auto=Simulator()
        for actor in (self.player,self.auto):
            actor.hardware=dict(parent.hardware);actor.reset(scenario,parent.seed)
            actor.controls.update(setpoint=parent.controls['setpoint'],shade=parent.controls['shade'])
        self.player.controls.update(on=True,automatic=False,flow=min(1.,self.player.settings.flow_limit),ratio=parent.controls['ratio'])
        self.auto.controls.update(on=True,automatic=True,flow=self.auto.settings.flow_limit,ratio=2.)
        for actor in (self.player,self.auto):actor.history=[actor.row()];actor.refresh_alerts(log=False)
        self.running=False;self.speed=20.;self.last_wall=time.monotonic()
        self.id=self.player.run_id

    def controls(self,changes):
        if not isinstance(changes,dict) or any(k not in ('flow','ratio','on') for k in changes):
            raise ValueError('Competition player controls are pack switch, airflow and pressure ratio.')
        if self.player.finished():raise ValueError('Start a new competition before changing a completed run.')
        if 'flow' in changes and float(changes['flow'])>self.player.settings.flow_limit:
            raise ValueError('Airflow exceeds installed compressor capacity.')
        self.player.handle('controls',{'changes':changes})

    def advance(self,seconds):
        seconds=float(seconds)
        if not math.isfinite(seconds) or not 0<seconds<=120:raise ValueError('Competition advance must be >0 and ≤120 s.')
        end=min(self.player.time+seconds,self.player.spec['duration'])
        while self.player.time<end-1e-9 and not self.player.finished() and not self.auto.finished():
            h=min(1.,end-self.player.time)
            self.player.advance(h);self.auto.advance(h)
        if self.player.finished() or self.auto.finished():self.running=False

    def tick(self):
        if self.running:
            now=time.monotonic();elapsed=min(1.,max(0.,now-self.last_wall))
            if elapsed>=.4:self.advance(min(120.,elapsed*self.speed));self.last_wall=now

    def verdict(self):
        a,b=self.player.stats(),self.auto.stats()
        if not a['complete'] or not b['complete']:
            if self.player.finished() or self.auto.finished():return 'Stopped at model limit; no winner.'
            return 'In progress — energy alone does not determine the winner.'
        eligible=lambda x:x['comfort_time_pct']>=90 and x['limit_seconds']==0
        qa,qb=eligible(a),eligible(b)
        if not qa and not qb:return 'Neither qualified: review comfort and equipment limits.'
        if qa and not qb:return 'Player wins: only player met comfort and equipment limits.'
        if qb and not qa:return 'AUTO wins: only AUTO met comfort and equipment limits.'
        diff=a['energy_kwh']-b['energy_kwh']
        if abs(diff)<.001:return 'Tie: both qualified; energy differs by less than 0.001 kWh.'
        return ('Player wins' if diff<0 else 'AUTO wins')+': both qualified; lower shaft energy wins.'

    def payload(self):
        def summary(actor):
            return dict(row=actor.row(),stats=actor.stats(),controls=dict(actor.controls),
                history=[{k:r[k] for k in ('time_s','cabin_c','energy_kwh','setpoint','cop')} for i,r in enumerate(actor.history) if i%5==0 or i==len(actor.history)-1])
        return dict(id=self.id,scenario=self.player.name,time_s=self.player.time,
            duration=self.player.spec['duration'],running=self.running,speed=self.speed,
            complete=self.player.finished() or self.auto.finished(),player=summary(self.player),auto=summary(self.auto),
            verdict=self.verdict(),hardware=dict(self.player.hardware),
            rules='Both start together with identical hardware, environment schedules, shade closure and target. Player uses manual flow/pressure ratio; AUTO uses ratio 2 and the full installed airflow ceiling. Winner: ≥90% comfort time after scenario grace, no operating-limit violations, then lowest external shaft energy. Mission-specific pass results are separate.',
            settings=asdict(self.player.settings))

    def export(self):
        return dict(comparison=self.payload(),player_history=self.player.history,auto_history=self.auto.history,
            player_events=self.player.events,auto_events=self.auto.events)


def energy_flows(row,settings):
    """Signed rates on pack boundary plus a separate internal shaft-work ledger."""
    return dict(boundary=[
        dict(key='shaft',label='External shaft input',value_w=row['external_w'],equation='Wexternal = Wc − ηrecovery Wt',meaning='Net shaft power supplied after useful turbine work recovery. Negative values reverse the shown direction.'),
        dict(key='cooling',label='Cabin heat removed',value_w=row['cooling_w'],equation='Qcool = ṁ cp (Tcabin − Tsupply)',meaning='Positive values remove cabin heat; negative values mean the pack is heating the cabin.'),
        dict(key='exchanger',label='Exchanger heat rejection',value_w=row['hx_w'],equation='QHX = ε Cmin (T2 − Toutside)',meaning='Heat exchanged with the separate outside stream. Negative values mean heat enters the pack from that stream.'),
        dict(key='loss',label='Recovery loss to outside',value_w=row['loss_w'],equation='Qloss = (1 − ηrecovery) Wt',meaning='Turbine shaft work not usefully recovered; assumed rejected outside.')],
        internal=[
        dict(key='compressor',label='Compressor shaft demand',value_w=row['compressor_w'],equation='Wc = ṁ cp (T2 − T1)',meaning='Gross compressor work. It is supplied by external work plus useful turbine recovery.'),
        dict(key='turbine',label='Turbine shaft output',value_w=row['turbine_w'],equation='Wt = ṁ cp (T3 − T4)',meaning='Total expansion work before the recovery loss.'),
        dict(key='recovered',label='Useful turbine recovery',value_w=settings.recovery_eta*row['turbine_w'],equation='Wrecovered = ηrecovery Wt',meaning='This reduces external shaft demand. It is internal work, not an extra external energy input.')],
        residual_w=row['external_w']+row['cooling_w']-row['hx_w']-row['loss_w'])
