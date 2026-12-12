"""Ground-training schedules; occupancy and door exchange are separate loads."""
SCENARIOS = {
 'Free play':dict(description='Explore the system, inject faults and compare operating strategies.',duration=1200,initial=28.,grace=0),
 'Boarding':dict(description='Board 0 to 180 passengers over 10 minutes with doors open and sunlight. Doors close at 10 minutes; use shades and cooling to maintain comfort.',duration=1200,initial=24.,grace=120),
 'Deplaning':dict(description='Deplane 180 to 0 passengers over 10 minutes with doors open and sunlight. Doors then close; reduce cooling to avoid overcooling.',duration=1200,initial=24.,grace=120),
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
        return {k:controls[k] for k in ('passengers','outside_c','effectiveness','other_kw',
                                      'door_open','solar_wm2','shade')}
    env=dict(passengers=100.,outside_c=30.,effectiveness=.8,other_kw=3.,
             door_open=0.,solar_wm2=600.,shade=controls['shade'])
    if name=='Boarding': env['passengers']=180*min(max(time/600,0.),1.)
    elif name=='Deplaning': env['passengers']=180*(1-min(max(time/600,0.),1.))
    elif name=='Hot day': env['outside_c']=30+10*min(max((time-300)/300,0.),1.)
    if name in ('Boarding','Deplaning'):
        env.update(door_open=1. if time<600 else 0.,solar_wm2=750.)
    if name=='Hot day':env['solar_wm2']=900.
    return env


def timeline(name):
    if name in ('Boarding','Deplaning'):
        return [{'time':0,'text':'Doors open · occupancy ramp · sunlight 750 W/m²'},
                {'time':600,'text':'Doors close · occupancy ramp ends'}, {'time':1200,'text':'Mission ends'}]
    if name=='Hot day':
        return [{'time':300,'text':'Outside temperature starts rising'},{'time':600,'text':'Outside temperature reaches 40 °C'},{'time':1200,'text':'Mission ends'}]
    if 'fault' in SCENARIOS[name]:
        return [{'time':240,'text':'Equipment disturbance'},{'time':1200,'text':'Mission ends'}]
    return [{'time':1200,'text':'End of run'}]


def objectives(name):
    spec=SCENARIOS[name]
    if name=='Free play':
        return ['Explore door position, sunlight and shades.',
                'Inspect the four thermodynamic states and live COP.',
                'Inject a fault, diagnose it, and compare saved strategies.']
    result=['Finish 20 minutes with at least 90% comfort time after the grace period.',
            'Stay within component/cabin limits and close both energy balances.']
    if name in ('Boarding','Deplaning'):result.append('Account for open-door exchange until 10 minutes; shades remain controllable.')
    if 'fault' in spec:result.append('Inspect measurements, diagnose the fault, isolate, and complete 60 s of ground service.')
    if 'budget' in spec:result.append('Use no more than 7.5 kWh of external shaft energy.')
    if name=='Cabin cooldown':result.append('Reach 25 °C by 10 minutes; comfort is evaluated after that point.')
    return result
