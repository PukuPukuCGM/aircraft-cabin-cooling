"""Run: python validation.py. Checks the model without needing Streamlit."""
import csv
import math
from model import *

results = []
def check(name, error, tolerance):
    passed = abs(error) <= tolerance
    results.append([name, float(error), tolerance, bool(passed)])
    print(f"{'PASS' if passed else 'FAIL'}: {name}, error = {error:.3e}")

s = SETTINGS.copy()
c = DEFAULTS.copy()
# Independent ideal-component calculation.
ideal = dict(s, compressor_eta=1., turbine_eta=1., recovery_eta=1.)
p = calculate(300., c, ideal)
t2 = 300. * c['ratio']**(R/CP)
t3 = (1-c['effectiveness'])*t2 + c['effectiveness']*(c['outside_c']+273.15)
t4 = t3 / c['ratio']**(R/CP)
check('Ideal compressor temperature (K)', p['t2_c']+273.15-t2, 1e-9)
check('Ideal turbine temperature (K)', p['t4_c']+273.15-t4, 1e-9)
check('Pack energy balance (W)', p['compressor_w']-p['turbine_w']-p['hx_w']+p['cooling_w'], 1e-8)
# No cooling: the known constant heat load raises temperature linearly.
y = advance(initial_state(s), 0., 120., dict(c, on=False), s)
expected = s['initial_c']+273.15 + 11000.*120/capacity(s)
check('Pack-off analytical heating (K)', y[0]-expected, 1e-8)
# Active pack: the constant-control ODE is linear and has an exact solution.
alpha = 1 + (c['ratio']**(R/CP)-1)/s['compressor_eta']
beta = 1-s['turbine_eta']*(1-c['ratio']**(-R/CP))
k = c['flow']*CP*(1-beta*(1-c['effectiveness'])*alpha)
b = c['flow']*CP*beta*c['effectiveness']*(c['outside_c']+273.15)
equilibrium = (11000.+b)/k
expected = equilibrium + (s['initial_c']+273.15-equilibrium)*math.exp(-k*600/capacity(s))
y = advance(initial_state(s), 0., 600., c, s)
check('Active-pack analytical cabin temperature (K)', y[0]-expected, 1e-7)
row = record(600., y, c, s, 'Free play')
check('Integrated cabin energy balance (J)', row['cabin_error_j'], 1e-5)
check('Integrated overall energy balance (J)', row['overall_error_j'], 1e-5)
check('Ideal gas mass recovered from pressure (kg)', row['pressure_kpa']*1000*s['volume']/(R*y[0])-cabin_mass(s), 1e-10)
coarse = advance(initial_state(s), 0., 600., c, s, max_step=20., rtol=1e-6)
fine = advance(initial_state(s), 0., 600., c, s, max_step=0.5, rtol=1e-10)
check('Solver convergence (K)', coarse[0]-fine[0], 1e-5)
p = calculate(300., dict(c, flow=0.), s)
check('Zero-flow work and cooling (W)', abs(p['external_w'])+abs(p['cooling_w']), 1e-10)
# All three missions must be achievable. This controller is for verification only.
for mode in MISSIONS:
    sm = dict(s, initial_c=24.)
    y = initial_state(sm)
    history = [record(0., y, c, sm, mode)]
    for t in range(0, 1200, 5):
        base = dict(c, ratio=2.)
        environment = conditions(base, mode, t)
        unit = calculate(y[0], dict(environment, flow=1.), sm)
        target_cooling = unit['load_w'] + 1500*(y[0]-296.65)
        base['flow'] = min(3., max(0., target_cooling/unit['cooling_w']))
        history[-1] = record(t, y, base, sm, mode)
        y = advance(y, t, t+5., base, sm, mode)
        history.append(record(t+5., y, base, sm, mode))
    comfort, violations, passed = feedback(history, True)
    check(mode+' reference controller', 0. if passed else 1., 0.)
    print(f'  Comfort: {comfort:.1f}%, limit violations: {violations:.1f} s')
with open('validation_results.csv', 'w', newline='') as file:
    writer = csv.writer(file)
    writer.writerow(['Check', 'Error', 'Tolerance', 'Passed'])
    writer.writerows(results)
if not all(item[3] for item in results):
    raise SystemExit('A validation check failed.')
