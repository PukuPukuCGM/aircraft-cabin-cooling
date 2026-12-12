"""Mission schedules. Occupancy ramps are heat-load schedules, not ventilation."""
SCENARIOS = {
 'Free play':dict(description='Explore the system, inject faults and compare operating strategies.',duration=1200,initial=28.,grace=0),
 'Boarding':dict(description='Passengers board linearly from 0 to 180 over 10 minutes. Keep the cabin comfortable.',duration=1200,initial=24.,grace=120),
 'Deplaning':dict(description='Passengers leave linearly from 180 to 0 over 10 minutes. Avoid overcooling.',duration=1200,initial=24.,grace=120),
 'Hot day':dict(description='At 5 minutes, outside cooling air starts warming from 30 to 40 °C over 5 minutes.',duration=1200,initial=24.,grace=120),
 'Compressor recovery':dict(description='A compressor trips at 4 minutes. Diagnose, isolate the pack and request simulated ground service.',duration=1200,initial=24.,grace=120,fault='Compressor trip',onset=240),
 'Blocked exchanger':dict(description='Heat rejection deteriorates at 4 minutes. Inspect the state temperatures and diagnose the problem.',duration=1200,initial=24.,grace=120,fault='Heat-exchanger blockage',onset=240),
 'Airflow recovery':dict(description='At 4 minutes, measured airflow falls below its command. Find and correct the fault.',duration=1200,initial=24.,grace=120,fault='Airflow restriction',onset=240),
 'Mystery fault':dict(description='One hidden fault occurs at 4 minutes. Use the instruments to diagnose it.',duration=1200,initial=24.,grace=120,fault='random',onset=240),
 'Energy saver':dict(description='Maintain comfort for 20 minutes using no more than 7.5 kWh of external shaft energy.',duration=1200,initial=24.,grace=120,budget=7.5),
 'Cabin cooldown':dict(description='Cool the cabin from 32 °C to 25 °C by 10 minutes, then maintain comfort.',duration=1200,initial=32.,grace=600),
}


def environment(name,time,controls):
    if name=='Free play':
        return {k:controls[k] for k in ('passengers','outside_c','effectiveness','other_kw')}
    env=dict(passengers=100.,outside_c=30.,effectiveness=.8,other_kw=3.)
    if name=='Boarding': env['passengers']=180*min(max(time/600,0.),1.)
    elif name=='Deplaning': env['passengers']=180*(1-min(max(time/600,0.),1.))
    elif name=='Hot day': env['outside_c']=30+10*min(max((time-300)/300,0.),1.)
    return env


def timeline(name):
    if name in ('Boarding','Deplaning'):
        return [{'time':0,'text':'Occupancy ramp begins'}, {'time':600,'text':'Occupancy ramp ends'}, {'time':1200,'text':'Mission ends'}]
    if name=='Hot day':
        return [{'time':300,'text':'Outside temperature starts rising'},{'time':600,'text':'Outside temperature reaches 40 °C'},{'time':1200,'text':'Mission ends'}]
    if 'fault' in SCENARIOS[name]:
        return [{'time':240,'text':'Equipment disturbance'},{'time':1200,'text':'Mission ends'}]
    return [{'time':1200,'text':'End of run'}]
