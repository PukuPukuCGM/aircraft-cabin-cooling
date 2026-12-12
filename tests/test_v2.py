"""Independent V2 physics, state-property and warning-lifecycle checks."""
from pathlib import Path
from dataclasses import replace
import json,math,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Simulator
from model import Settings,DEFAULT_CONTROLS,cabin_loads,pack,thermodynamics,clean_controls,operating_point


class NewPhysicsTests(unittest.TestCase):
    def test_door_exchange_is_signed_and_zero_when_closed(self):
        c=dict(DEFAULT_CONTROLS,door_open=1,solar_wm2=0)
        self.assertAlmostEqual(cabin_loads(293.15,c,Settings())['door_w'],.4*1005*10)
        self.assertAlmostEqual(cabin_loads(313.15,c,Settings())['door_w'],-.4*1005*10)
        self.assertEqual(cabin_loads(293.15,dict(c,door_open=0),Settings())['door_w'],0)

    def test_shade_and_sun_scale_the_solar_load(self):
        c=dict(DEFAULT_CONTROLS,solar_wm2=1000,shade=0)
        self.assertAlmostEqual(cabin_loads(300,c,Settings())['solar_w'],4200)
        self.assertAlmostEqual(cabin_loads(300,dict(c,shade=.75),Settings())['solar_w'],1050)
        self.assertEqual(cabin_loads(300,dict(c,shade=1),Settings())['solar_w'],0)
        self.assertEqual(cabin_loads(300,dict(c,solar_wm2=0),Settings())['solar_w'],0)

    def test_door_heating_matches_exponential_solution(self):
        s=Simulator();s.handle('controls',{'changes':dict(on=False,door_open=.75,solar_wm2=0,passengers=0,other_kw=0)})
        initial=s.state[0];outside=303.15;k=.75*.4*1005/s.settings.capacity
        for _ in range(5):s.advance(120)
        expected=outside+(initial-outside)*math.exp(-k*600)
        self.assertAlmostEqual(s.state[0],expected,places=9)
        self.assertAlmostEqual(s.row()['door_j'],s.settings.capacity*(expected-initial),places=5)

    def test_sun_heating_matches_linear_solution(self):
        s=Simulator();s.handle('controls',{'changes':dict(on=False,door_open=0,passengers=0,other_kw=0,solar_wm2=800,shade=.25)})
        initial=s.state[0]
        for _ in range(5):s.advance(120)
        expected=initial+800*12*.35*.75*600/s.settings.capacity
        self.assertAlmostEqual(s.state[0],expected,places=9)
        self.assertAlmostEqual(s.row()['solar_j'],800*12*.35*.75*600,places=5)

    def test_loads_increase_auto_flow_and_conserve_energy(self):
        s=Simulator();s.handle('controls',{'changes':dict(solar_wm2=0,door_open=0)})
        base=s.row()['requested_flow'];s.handle('controls',{'changes':dict(door_open=1,solar_wm2=1000,shade=0)})
        self.assertGreater(s.row()['requested_flow'],base)
        for _ in range(10):s.advance(120)
        self.assertLess(s.row()['relative_error'],1e-8)
        self.assertEqual(s.row()['mass_kg'],s.settings.mass)

    def test_door_closes_exactly_at_mission_boundary(self):
        s=Simulator();s.reset('Boarding')
        for _ in range(5):s.advance(120)
        self.assertEqual(s.time,600);self.assertEqual(s.row()['door_open'],0)
        energy=s.row()['door_j'];s.advance(.5)
        self.assertEqual(s.row()['door_j'],energy)
        self.assertTrue(any(e['kind']=='environment' and e['time_s']==600 for e in s.events))
        self.assertLess(s.row()['relative_error'],1e-8)

    def test_cop_is_ratio_and_undefined_without_cooling(self):
        c=dict(DEFAULT_CONTROLS,flow=1,automatic=False);r=pack(300,c,Settings())
        self.assertAlmostEqual(r['cop'],r['cooling_w']/r['external_w'])
        self.assertIsNone(pack(300,dict(c,on=False),Settings())['cop'])
        warm=pack(270,dict(c,outside_c=45,effectiveness=.5,ratio=1.2),Settings())
        self.assertLess(warm['cooling_w'],0);self.assertIsNone(warm['cop'])

    def test_state_entropy_and_ideal_reference(self):
        s=Simulator();t=s.payload()['thermo'];states=t['states']
        for a in states:
            self.assertAlmostEqual(a['h_kjkg'],1005*(a['temperature_k']-273.15)/1000)
            self.assertAlmostEqual(a['s_kjkgk'],(1005*math.log(a['temperature_k']/273.15)-287*math.log(a['pressure_kpa']/100))/1000)
        self.assertAlmostEqual(t['ideal2']['s_kjkgk'],states[0]['s_kjkgk'])
        self.assertAlmostEqual(t['ideal4']['s_kjkgk'],states[2]['s_kjkgk'])
        self.assertGreater(states[1]['temperature_k'],t['ideal2']['temperature_k'])
        self.assertGreater(states[3]['temperature_k'],t['ideal4']['temperature_k'])

    def test_entropy_generation_includes_both_hx_streams(self):
        s=Simulator();s.controls['automatic']=False;r=s.row();t=thermodynamics(r,s.settings)
        for v in t['entropy_generation_wk'].values():self.assertGreaterEqual(v,-1e-9)
        expected=r['actual_flow']*1005*math.log((r['t3_c']+273.15)/(r['t2_c']+273.15))+5*1005*math.log((r['outside_exit_c']+273.15)/(r['outside_c']+273.15))
        self.assertAlmostEqual(t['entropy_generation_wk']['heat_exchanger'],expected)
        ideal=replace(s.settings,compressor_eta=1,turbine_eta=1)
        ti=thermodynamics(operating_point(300,s.controls,{},ideal),ideal)
        self.assertAlmostEqual(ti['entropy_generation_wk']['compressor'],0,places=9)
        self.assertAlmostEqual(ti['entropy_generation_wk']['turbine'],0,places=9)

    def test_run_cop_is_ratio_of_integrals(self):
        s=Simulator();s.advance(120)
        self.assertAlmostEqual(s.stats()['run_cop'],s.row()['cooling_j']/s.row()['external_j'])
        self.assertLess(abs(s.row()['overall_error_j']),1e-4)

    def test_new_control_validation(self):
        for key,value in [('door_open',1.1),('shade',-.1),('solar_wm2',1300),('solar_wm2',float('nan'))]:
            with self.assertRaises(ValueError):clean_controls(DEFAULT_CONTROLS,{key:value})


class NewInteractionTests(unittest.TestCase):
    def test_acknowledgement_retains_cause_and_rearms(self):
        s=Simulator();s.handle('inject',{'fault':'Airflow restriction'})
        self.assertIn('LOW_FLOW',[a['code'] for a in s.active_alerts()])
        s.handle('acknowledge');self.assertTrue(all(a['acknowledged'] for a in s.active_alerts()))
        self.assertEqual(s.fault_at(s.time),'Airflow restriction')
        s.handle('controls',{'changes':{'on':False}});s.handle('controls',{'changes':{'on':True}})
        a=next(a for a in s.active_alerts() if a['code']=='LOW_FLOW')
        self.assertFalse(a['acknowledged']);self.assertEqual(a['occurrence'],2)

    def test_guidance_does_not_reveal_or_repair_hidden_fault(self):
        s=Simulator();s.handle('training',{'enabled':False});s.handle('inject',{'fault':'Heat-exchanger blockage'})
        p=s.handle('inspect',{'component':'heat_exchanger'})
        self.assertEqual(p['inspection']['visited'],['heat_exchanger'])
        self.assertEqual(p['fault_label'],'Unidentified fault')
        self.assertIn('PACK_FAULT',[a['code'] for a in p['alerts']])
        s.diagnose('Compressor trip');self.assertIn('Recheck your hypothesis',s.diagnosis_feedback)
        self.assertFalse(s.identified);self.assertFalse(s.serviced)
        self.assertNotIn('Heat-exchanger blockage',s.diagnosis_feedback)
        s.diagnose('Heat-exchanger blockage');self.assertTrue(s.identified)

    def test_mission_shades_controlled_door_and_sun_locked(self):
        s=Simulator();s.reset('Boarding')
        for change in [{'door_open':0},{'solar_wm2':0}]:
            with self.assertRaises(ValueError):s.handle('controls',{'changes':change})
        s.handle('controls',{'changes':{'shade':1}})
        self.assertEqual(s.row()['solar_w'],0);self.assertEqual(s.row()['door_open'],1)

    def test_complete_payload_is_strict_json(self):
        s=Simulator();s.advance(120)
        for action,data in [('inspect',{'component':'compressor'}),('acknowledge',{}),('save',{'label':'A'})]:
            p=s.handle(action,data);json.dumps(p,allow_nan=False)
        self.assertEqual(p['cases'][0]['controls']['solar_wm2'],600)
        self.assertEqual(len(p['thermo']['states']),4);self.assertEqual(len(p['objectives']),3)

    def test_reset_changes_run_identity(self):
        s=Simulator();old=s.run_id;s.reset()
        self.assertNotEqual(s.run_id,old);self.assertEqual(s.inspected,[])
        self.assertIsNone(s.selected_component)


if __name__=='__main__':unittest.main()
