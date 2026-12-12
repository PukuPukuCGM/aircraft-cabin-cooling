"""Air-cycle pack and sealed-cabin energy balance. All internal units are SI.

This keeps the previous project's physical assumptions. The cabin air mass and
volume are fixed, so cabin pressure changes with temperature. Passenger ramps
prescribe heat loads; they do not model doors, ventilation or added air mass.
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
    outside_flow: float = 5.0

    @property
    def mass(self):
        return self.pressure_pa*self.volume/(R*(self.initial_c+273.15))

    @property
    def capacity(self):
        return self.mass*CV+self.interior_capacity

DEFAULT_CONTROLS = dict(on=True, automatic=True, setpoint=23.5, flow=1.5,
    ratio=2.0, passengers=100, outside_c=30.0, effectiveness=.80, other_kw=3.0)
FAULTS = ['Compressor trip', 'Heat-exchanger blockage', 'Airflow restriction']


def clean_controls(current, changes):
    """Validate every external input before using it in the numerical model."""
    result = dict(current)
    ranges = {'setpoint':(20,27),'flow':(0,3),'ratio':(1.2,4),
              'passengers':(0,180),'outside_c':(-20,45),
              'effectiveness':(.5,.95),'other_kw':(0,10)}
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
    requested=c['flow'] if c['on'] else 0.
    flow=requested
    eps=c['effectiveness']; outside_flow=s.outside_flow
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
        compressor_w=wc,turbine_w=wt,external_w=external,cooling_w=cooling,
        hx_w=qhx,loss_w=(1-s.recovery_eta)*wt,effective_eps=eps,
        outside_flow=outside_flow,outside_exit_c=outside-273.15+qhx/(outside_flow*CP),
        pack_error_w=wc-wt-qhx+cooling)


def operating_point(temp, controls, environment, s, fault=None):
    c=dict(controls,**environment)
    load=c['passengers']*s.person_w+c['other_kw']*1000
    if c['automatic'] and c['on']:
        # Healthy-pack feedforward + cabin-temperature feedback (240 s time scale).
        # It does not know the hidden fault. 'flow' is the user-selected ceiling.
        unit=pack(temp,dict(c,flow=1.),s)['cooling_w']
        desired=load+s.capacity*(temp-273.15-c['setpoint'])/240.
        c['flow']=min(c['flow'],max(0.,desired/unit)) if unit>0 else 0.
    result=pack(temp,c,s,fault)
    result.update(load_w=load,passengers=c['passengers'],outside_c=c['outside_c'],
                  nominal_eps=c['effectiveness'],other_kw=c['other_kw'])
    return result


def initial_state(s):
    # T, cumulative load, cooling, external work, HX heat, recovery loss, turbine work.
    return np.array([s.initial_c+273.15,0.,0.,0.,0.,0.,0.])


def comfort(temp_c):
    """Teaching score based only on temperature, NOT PMV or a medical measure."""
    distance=max(22-temp_c,0.,temp_c-25)
    return max(0.,100.-20.*distance)


def band_fraction(a,b,low=22.,high=25.):
    """Fraction of a linear temperature segment lying inside the comfort band."""
    if abs(b-a)<1e-12: return float(low<=a<=high)
    x,y=sorted(((low-a)/(b-a),(high-a)/(b-a)))
    return max(0.,min(1.,y)-max(0.,x))
