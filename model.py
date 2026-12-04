"""Thermodynamic calculations. SI units are used inside this file."""
import numpy as np
from scipy.integrate import solve_ivp

CP = 1005.0  # J/(kg K)
R = 287.0
CV = CP - R
SETTINGS = {
    'initial_c': 28.0, 'pressure_pa': 75000.0, 'volume': 300.0,
    'interior_capacity': 1000000.0, 'person_w': 80.0,
    'compressor_eta': 0.80, 'turbine_eta': 0.85, 'recovery_eta': 0.90,
    'outside_flow': 5.0
}
DEFAULTS = {'passengers': 100, 'flow': 1.5, 'ratio': 3.0,
            'effectiveness': 0.80, 'outside_c': 30.0, 'on': True}
MISSIONS = ['More passengers', 'Hot day', 'Heat exchanger problem']
DURATION = 1200.0


def cabin_mass(s):
    return s['pressure_pa'] * s['volume'] / (R * (s['initial_c'] + 273.15))


def capacity(s):
    return cabin_mass(s) * CV + s['interior_capacity']


def conditions(controls, mode, time):
    c = controls.copy()
    if mode != 'Free play':
        c.update(passengers=100, outside_c=30.0, effectiveness=0.80)
        if time >= 300:
            if mode == 'More passengers': c['passengers'] = 180
            if mode == 'Hot day': c['outside_c'] = 40.0
            if mode == 'Heat exchanger problem': c['effectiveness'] = 0.60
    return c


def calculate(temp, c, s):
    """Cabin inlet temperature is kelvin. Heat/work rates are watts."""
    if not 0 <= c['flow'] <= 3 or not 1 <= c['ratio'] <= 6:
        raise ValueError('Invalid airflow or pressure ratio.')
    if not 0 <= c['effectiveness'] <= 1 or temp <= 0:
        raise ValueError('Invalid effectiveness or absolute temperature.')
    flow = c['flow'] if c['on'] else 0.0
    pressure = cabin_mass(s) * R * temp / s['volume']
    outside = c['outside_c'] + 273.15
    t2 = t3 = t4 = temp
    wc = wt = qhx = 0.0
    if flow > 0:
        a = R / CP
        t2 = temp * (1 + (c['ratio']**a - 1) / s['compressor_eta'])
        qhx = c['effectiveness'] * min(flow, s['outside_flow']) * CP * (t2 - outside)
        t3 = t2 - qhx / (flow * CP)
        t4 = t3 * (1 - s['turbine_eta'] * (1 - c['ratio']**(-a)))
        wc = flow * CP * (t2 - temp)
        wt = flow * CP * (t3 - t4)
    cooling = flow * CP * (temp - t4)
    external = wc - s['recovery_eta'] * wt
    loss = (1 - s['recovery_eta']) * wt  # rejected outside the cabin
    load = c['passengers'] * s['person_w'] + 3000.0
    high_pressure = pressure * c['ratio'] if flow > 0 else pressure
    return dict(cabin_c=temp-273.15, pressure_kpa=pressure/1000,
                mass_kg=cabin_mass(s), t1_c=temp-273.15, t2_c=t2-273.15,
                t3_c=t3-273.15, t4_c=t4-273.15, high_pressure_kpa=high_pressure/1000,
                compressor_w=wc, turbine_w=wt, external_w=external,
                cooling_w=cooling, hx_w=qhx, loss_w=loss, load_w=load,
                passengers=c['passengers'], flow=flow, ratio=c['ratio'],
                outside_c=c['outside_c'], effectiveness=c['effectiveness'])


def initial_state(s):
    # Temperature, then cumulative load, cooling, external work, HX heat, shaft loss.
    return np.array([s['initial_c'] + 273.15, 0., 0., 0., 0., 0.])


def advance(state, start, end, controls, s, mode='Free play', max_step=2.0, rtol=1e-8):
    """Split exactly at the mission event; controls are fixed within each interval."""
    if end <= start:
        raise ValueError('End time must be greater than start time.')
    points = [start] + ([300.] if mode != 'Free play' and start < 300 < end else []) + [end]
    for left, right in zip(points[:-1], points[1:]):
        c = conditions(controls, mode, left)
        def rhs(time, y):
            p = calculate(y[0], c, s)
            return [(p['load_w']-p['cooling_w'])/capacity(s), p['load_w'],
                    p['cooling_w'], p['external_w'], p['hx_w'], p['loss_w']]
        result = solve_ivp(rhs, (left, right), state, max_step=max_step, rtol=rtol, atol=1e-7)
        if not result.success:
            raise RuntimeError(result.message)
        state = result.y[:, -1]
    return state


def record(time, state, controls, s, mode):
    c = conditions(controls, mode, time)
    p = calculate(state[0], c, s)
    stored = capacity(s) * (state[0] - s['initial_c'] - 273.15)
    cabin_error = stored - (state[1] - state[2])
    overall_error = stored - (state[1] + state[3] - state[4] - state[5])
    scale = max(abs(stored), abs(state[1]), abs(state[2]), 1.)
    return dict(time_s=time, **p, energy_kwh=state[3]/3.6e6,
                stored_j=stored, cooling_j=state[2], cabin_error_j=cabin_error,
                overall_error_j=overall_error, relative_error=max(abs(cabin_error),abs(overall_error))/scale)


def feedback(history, mission=False):
    """Comfort/limit durations are approximated from the 5-second samples."""
    good = total = violations = 0.
    for a, b in zip(history[:-1], history[1:]):
        dt = b['time_s'] - a['time_s']
        weight = max(0., b['time_s'] - max(a['time_s'], 120. if mission else 0.))
        good += weight * (int(22 <= a['cabin_c'] <= 25) + int(22 <= b['cabin_c'] <= 25)) / 2
        total += weight
        def bad(r):
            return r['t2_c'] > 276.85 or r['external_w'] > 150000 or not 15 <= r['cabin_c'] <= 32
        violations += dt * (int(bad(a)) + int(bad(b))) / 2
    comfort = 100*good/total if total else 0.
    last = history[-1]
    passed = last['time_s'] >= DURATION and comfort >= 95 and violations == 0 and last['relative_error'] < 1e-6
    return comfort, violations, bool(passed)
