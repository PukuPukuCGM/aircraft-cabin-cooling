"""Dry-air pack and well-mixed cabin. All internal units are SI.

Door exchange has equal inlet/outlet mass flow, so inventory stays fixed.
This is a sensible-heat ground-training approximation, not decompression.
"""
from dataclasses import dataclass, asdict
import math
import numpy as np

CP, R = 1005.0, 287.0
CV = CP - R

@dataclass(frozen=True)
class Settings:
    initial_c: float = 24.0
    pressure_pa: float = 75000.0
    volume: float = 300.0
    interior_capacity: float = 1000000.0
    person_w: float = 80.0
    compressor_eta: float = .80
    turbine_eta: float = .85
    recovery_eta: float = .90
    exchanger_multiplier: float = 1.0
    flow_limit: float = 3.0
    power_limit_w: float = 150000.0
    outside_flow: float = 5.0
    door_exchange_max: float = .4  # kg/s at fully open, assumed balanced exchange
    solar_area: float = 12.0       # m² equivalent exposed glazing area
    solar_gain: float = .35       # effective transmitted/absorbed fraction

    @property
    def mass(self):
        return self.pressure_pa*self.volume/(R*(self.initial_c+273.15))

    @property
    def capacity(self):
        return self.mass*CV+self.interior_capacity

DEFAULT_CONTROLS = dict(on=True, automatic=True, setpoint=23.5, flow=1.5,
    ratio=2.0, passengers=100, outside_c=30.0, effectiveness=.80, other_kw=3.0,
    door_open=0.0, solar_wm2=600.0, shade=.5)
FAULTS = ['Compressor trip', 'Heat-exchanger blockage', 'Airflow restriction']


def clean_controls(current, changes):
    """Validate every external input before using it in the numerical model."""
    result = dict(current)
    ranges = {'setpoint':(20,27),'flow':(0,4),'ratio':(1.2,4),
              'passengers':(0,180),'outside_c':(-20,45),
              'effectiveness':(.5,.95),'other_kw':(0,10),
              'door_open':(0,1),'solar_wm2':(0,1200),'shade':(0,1)}
    for key,value in changes.items():
        if key in ('on','automatic'):
            if not isinstance(value,bool): raise ValueError('Switch values must be true or false.')
        elif key in ranges:
            value=float(value)
            low,high=ranges[key]
            if not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f'{key} must be between {low} and {high}.')
            if key=='passengers' and value != int(value): raise ValueError('Passenger count must be an integer.')
        else:
            raise ValueError('Unknown control: '+key)
        result[key]=value
    return result


def pack(temp, c, s, fault=None):
    """Return steady-flow states; the turbine discharges at cabin pressure.

    HX effectiveness uses min(hot,cold) capacity rates. Blockage reduces both
    effectiveness and outside cooling airflow, using specified teaching factors.
    A compressor trip isolates the pack. There is no modeled bypass fan.
    """
    if not math.isfinite(temp) or temp<=0: raise ValueError('Invalid absolute temperature.')
    requested=min(c['flow'],s.flow_limit) if c['on'] else 0.
    flow=requested
    eps=min(.98,c['effectiveness']*s.exchanger_multiplier); outside_flow=s.outside_flow
    if fault=='Compressor trip': flow=0.
    elif fault=='Heat-exchanger blockage': eps*=.35; outside_flow*=.35
    elif fault=='Airflow restriction': flow*=.35
    outside=c['outside_c']+273.15
    p=s.mass*R*temp/s.volume
    t2=t3=t4=temp; wc=wt=qhx=0.; high=p
    if flow>1e-10:
        high=p*c['ratio']; a=R/CP
        t2=temp*(1+(c['ratio']**a-1)/s.compressor_eta)
        qhx=eps*min(flow,outside_flow)*CP*(t2-outside)
        t3=t2-qhx/(flow*CP)
        t4=t3*(1-s.turbine_eta*(1-c['ratio']**(-a)))
        wc=flow*CP*(t2-temp); wt=flow*CP*(t3-t4)
    cooling=flow*CP*(temp-t4)
    external=wc-s.recovery_eta*wt
    return dict(t1_c=temp-273.15,t2_c=t2-273.15,t3_c=t3-273.15,t4_c=t4-273.15,
        pressure_kpa=p/1000,high_pressure_kpa=high/1000,
        requested_flow=requested,actual_flow=flow,actual_ratio=high/p,
        compressor_eta=s.compressor_eta,turbine_eta=s.turbine_eta,recovery_eta=s.recovery_eta,
        flow_limit=s.flow_limit,power_limit_w=s.power_limit_w,
        compressor_w=wc,turbine_w=wt,external_w=external,cooling_w=cooling,
        hx_w=qhx,loss_w=(1-s.recovery_eta)*wt,effective_eps=eps,
        outside_flow=outside_flow,outside_c=outside-273.15,
        outside_exit_c=outside-273.15+qhx/(outside_flow*CP),
        pack_error_w=wc-wt-qhx+cooling,
        cop=cooling/external if external>1e-6 and cooling>1e-6 else None)


def cabin_loads(temp, c, s):
    """Signed door enthalpy flow and positive solar gain, in watts."""
    door_flow=s.door_exchange_max*c['door_open']
    door_w=door_flow*CP*(c['outside_c']+273.15-temp)
    solar_w=c['solar_wm2']*s.solar_area*s.solar_gain*(1-c['shade'])
    people_w=c['passengers']*s.person_w
    return dict(passenger_w=people_w,door_w=door_w,solar_w=solar_w,
        door_flow=door_flow,load_w=people_w+c['other_kw']*1000+door_w+solar_w)


def operating_point(temp, controls, environment, s, fault=None):
    c=dict(controls,**environment)
    loads=cabin_loads(temp,c,s)
    load=loads['load_w']
    if c['automatic'] and c['on']:
        # Healthy-pack feedforward + cabin-temperature feedback (240 s time scale).
        # It does not know the hidden fault. 'flow' is the user-selected ceiling.
        unit=pack(temp,dict(c,flow=1.),s)['cooling_w']
        desired=load+s.capacity*(temp-273.15-c['setpoint'])/240.
        c['flow']=min(c['flow'],s.flow_limit,max(0.,desired/unit)) if unit>0 else 0.
    result=pack(temp,c,s,fault)
    result.update(**loads,passengers=c['passengers'],outside_c=c['outside_c'],
                  nominal_eps=c['effectiveness'],other_kw=c['other_kw'],
                  door_open=c['door_open'],solar_wm2=c['solar_wm2'],shade=c['shade'])
    return result


def initial_state(s):
    # T, load, cooling, external work, HX heat, recovery loss, turbine work, door, sun.
    return np.array([s.initial_c+273.15,0.,0.,0.,0.,0.,0.,0.,0.])


def thermodynamics(row, settings):
    """Calculated states and balances for the dashboard (not a CFD solution).

    h and s are relative to 273.15 K, 100 kPa. Entropy differences are meaningful;
    the reference is shared across frames. HX generation includes BOTH streams.
    Ideal outlet markers share their actual component inlet, not an ideal cycle.
    """
    temperatures=[row[f't{i}_c']+273.15 for i in range(1,5)]
    pressures=[row['pressure_kpa'],row['high_pressure_kpa'],
               row['high_pressure_kpa'],row['pressure_kpa']]
    names=['Cabin / compressor inlet','Compressor outlet',
           'Heat exchanger outlet','Turbine / supply outlet']
    def props(temp,pressure):
        return dict(temperature_k=temp,temperature_c=temp-273.15,pressure_kpa=pressure,
            h_kjkg=CP*(temp-273.15)/1000,
            s_kjkgk=(CP*math.log(temp/273.15)-R*math.log(pressure/100.))/1000)
    states=[dict(number=i+1,name=names[i],**props(t,p))
            for i,(t,p) in enumerate(zip(temperatures,pressures))]
    flow=row['actual_flow'];t1,t2,t3,t4=temperatures
    ideal2=props(t1*row['actual_ratio']**(R/CP),pressures[1])
    ideal4=props(t3*row['actual_ratio']**(-R/CP),pressures[3])
    generation=dict(compressor=flow*CP*math.log(t2/t1)-flow*R*math.log(pressures[1]/pressures[0]),
        turbine=flow*CP*math.log(t4/t3)-flow*R*math.log(pressures[3]/pressures[2]),
        heat_exchanger=flow*CP*math.log(t3/t2)+row['outside_flow']*CP*
            math.log((row['outside_exit_c']+273.15)/(row['outside_c']+273.15)))
    return dict(states=states,ideal2=ideal2,ideal4=ideal4,entropy_generation_wk=generation,
        net_cabin_w=row['load_w']-row['cooling_w'],
        rate_kmin=60*(row['load_w']-row['cooling_w'])/settings.capacity,
        capacity_jk=settings.capacity,reference='h, s relative to 273.15 K and 100 kPa',
        active=bool(flow>1e-6))


def comfort(temp_c):
    """Teaching score based only on temperature, NOT PMV or a medical measure."""
    distance=max(22-temp_c,0.,temp_c-25)
    return max(0.,100.-20.*distance)


def band_fraction(a,b,low=22.,high=25.):
    """Fraction of a linear temperature segment lying inside the comfort band."""
    if abs(b-a)<1e-12: return float(low<=a<=high)
    x,y=sorted(((low-a)/(b-a),(high-a)/(b-a)))
    return max(0.,min(1.,y)-max(0.,x))
