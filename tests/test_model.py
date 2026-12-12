"""Independent numerical and gameplay checks; uses Python's unittest."""
from dataclasses import replace
import csv
import io
import json
import math
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from model import Settings,DEFAULT_CONTROLS,CP,R,pack,comfort,band_fraction,clean_controls
from scenarios import environment,SCENARIOS
from engine import Simulator


class ModelTests(unittest.TestCase):
    def test_ideal_compressor_and_turbine(self):
        s=Settings(compressor_eta=1.,turbine_eta=1.,recovery_eta=1.)
        c=dict(DEFAULT_CONTROLS,automatic=False,flow=1.,ratio=4.)
        p=pack(300,c,s)
        expected2=300*4**(R/CP)
        expected3=(1-.8)*expected2+.8*303.15
        self.assertAlmostEqual(p['t2_c']+273.15,expected2,places=10)
        self.assertAlmostEqual(p['t4_c']+273.15,expected3/4**(R/CP),places=10)
        self.assertAlmostEqual(p['pack_error_w'],0,places=7)

    def test_zero_flow_and_isolation(self):
        for changes in [{'flow':0.},{'on':False}]:
            p=pack(300,dict(DEFAULT_CONTROLS,**changes),Settings())
            for key in ['actual_flow','external_w','cooling_w','hx_w','compressor_w','turbine_w']:
                self.assertEqual(p[key],0.)

    def test_separate_outside_stream_balance(self):
        c=dict(DEFAULT_CONTROLS,flow=2.)
        p=pack(300,c,Settings())
        self.assertAlmostEqual(p['hx_w'],5*CP*(p['outside_exit_c']-c['outside_c']),places=7)

    def test_pack_off_analytical_heating(self):
        sim=Simulator();sim.handle('controls',{'changes':{'on':False}})
        start=sim.state[0];sim.advance(120)
        expected=start+(100*80+3000+600*12*.35*.5)*120/sim.settings.capacity
        self.assertAlmostEqual(sim.state[0],expected,places=8)
        self.assertEqual(sim.row()['energy_kwh'],0.)

    def test_manual_active_analytical_solution(self):
        sim=Simulator();sim.controls['automatic']=False
        c=sim.controls;s=sim.settings
        alpha=1+(c['ratio']**(R/CP)-1)/s.compressor_eta
        beta=1-s.turbine_eta*(1-c['ratio']**(-R/CP))
        k=c['flow']*CP*(1-beta*(1-c['effectiveness'])*alpha)
        b=c['flow']*CP*beta*c['effectiveness']*(c['outside_c']+273.15)
        equilibrium=(11000+600*12*.35*.5+b)/k
        expected=equilibrium+(sim.state[0]-equilibrium)*math.exp(-k*600/s.capacity)
        for _ in range(5):sim.advance(120)
        self.assertAlmostEqual(sim.state[0],expected,places=8)

    def test_cabin_pressure_tracks_temperature(self):
        sim=Simulator();sim.advance(120)
        row=sim.row();s=sim.settings
        self.assertAlmostEqual(row['pressure_kpa']*1000*s.volume/(R*sim.state[0]),s.mass,places=9)

    def test_mass_and_energy_through_ramps(self):
        for scenario in ['Boarding','Deplaning']:
            sim=Simulator();sim.reset(scenario)
            for _ in range(5):sim.advance(120)
            self.assertAlmostEqual(sim.state[1]-sim.state[7]-sim.state[8],6120000.,places=5)
            self.assertAlmostEqual(sim.state[8],750*12*.35*.5*600,places=5)
            self.assertLess(abs(sim.row()['overall_error_j']),1e-4)
            self.assertLess(abs(sim.row()['cabin_error_j']),1e-4)
            self.assertEqual(sim.row()['mass_kg'],sim.settings.mass)

    def test_linear_occupancy_schedule(self):
        for t in [0,1,37.5,300,599,600,1200]:
            b=environment('Boarding',t,DEFAULT_CONTROLS)['passengers']
            d=environment('Deplaning',t,DEFAULT_CONTROLS)['passengers']
            self.assertAlmostEqual(b,180*min(t/600,1))
            self.assertAlmostEqual(b+d,180)

    def test_rk4_step_convergence(self):
        a=Simulator();b=Simulator()
        a.controls['automatic']=b.controls['automatic']=False
        for _ in range(5):a.advance(120,dt=1);b.advance(120,dt=.25)
        self.assertLess(abs(a.state[0]-b.state[0]),1e-7)

    def test_faults_change_physics(self):
        c=dict(DEFAULT_CONTROLS,automatic=False,flow=1.)
        s=Settings();normal=pack(300,c,s)
        trip=pack(300,c,s,'Compressor trip')
        blocked=pack(300,c,s,'Heat-exchanger blockage')
        restricted=pack(300,c,s,'Airflow restriction')
        self.assertEqual(trip['actual_flow'],0)
        self.assertEqual(trip['compressor_w'],0)
        self.assertLess(blocked['hx_w'],normal['hx_w'])
        self.assertGreater(blocked['t4_c'],normal['t4_c'])
        self.assertAlmostEqual(restricted['actual_flow'],.35)
        self.assertLess(restricted['cooling_w'],normal['cooling_w'])

    def test_comfort_score(self):
        for t,score in [(22,100),(23.5,100),(25,100),(20,60),(27,60),(17,0),(30,0)]:
            self.assertEqual(comfort(t),score)

    def test_band_fraction(self):
        self.assertAlmostEqual(band_fraction(20,26),.5)
        self.assertAlmostEqual(band_fraction(26,20),.5)
        self.assertEqual(band_fraction(23,24),1)
        self.assertEqual(band_fraction(26,28),0)

    def test_control_validation(self):
        for changes in [{'flow':-1},{'ratio':5},{'flow':float('nan')},{'on':1},{'passengers':3.5},{'unknown':0}]:
            with self.assertRaises(ValueError):clean_controls(DEFAULT_CONTROLS,changes)

    def test_automatic_control_changes_airflow(self):
        sim=Simulator();hot=sim.row()['requested_flow'];sim.state[0]=296.65
        cooler=sim.row()['requested_flow'];self.assertGreater(hot,cooler)
        self.assertLessEqual(hot,sim.controls['flow'])


class GameplayTests(unittest.TestCase):
    def test_hidden_fault_and_repeatable_seed(self):
        a=Simulator();b=Simulator();a.reset('Mystery fault',9);b.reset('Mystery fault',9)
        a.advance(120);a.advance(120)
        self.assertEqual(a.scheduled_fault,b.scheduled_fault)
        self.assertEqual(a.payload()['fault_label'],'Unidentified fault')
        a.diagnose(a.scheduled_fault)
        self.assertEqual(a.payload()['fault_label'],a.scheduled_fault)

    def test_diagnosis_and_service_sequence(self):
        s=Simulator();s.handle('inject',{'fault':'Compressor trip'})
        with self.assertRaises(ValueError):s.handle('service')
        s.diagnose('Airflow restriction');self.assertFalse(s.identified)
        s.diagnose('Compressor trip');self.assertTrue(s.identified)
        with self.assertRaises(ValueError):s.handle('service')
        s.handle('controls',{'changes':{'on':False}});s.handle('service')
        s.advance(59);self.assertFalse(s.serviced)
        s.advance(1);self.assertTrue(s.serviced)
        s.handle('controls',{'changes':{'on':True}})
        self.assertGreater(s.row()['actual_flow'],0.)
        self.assertEqual(s.stats()['diagnosis_accuracy'],50.)

    def test_no_fault_diagnosis_does_not_unlock_service(self):
        s=Simulator();s.diagnose('No equipment fault');self.assertFalse(s.identified)

    def test_mission_environment_locked(self):
        s=Simulator();s.reset('Boarding')
        with self.assertRaises(ValueError):s.handle('controls',{'changes':{'passengers':60}})
        with self.assertRaises(ValueError):s.handle('inject',{'fault':'Compressor trip'})

    def test_snapshot_is_immutable_and_reset_keeps_cases(self):
        s=Simulator();s.advance(60);s.handle('save',{'label':'Test A'})
        old=s.cases[0]['history'][-1]['cabin_c'];s.advance(60)
        self.assertEqual(s.cases[0]['history'][-1]['cabin_c'],old)
        s.reset('Boarding');self.assertEqual(len(s.cases),1)
        self.assertEqual(s.time,0.)

    def test_exports(self):
        s=Simulator();s.advance(5);s.handle('export_csv')
        rows=list(csv.DictReader(io.StringIO(s.download['text'])))
        self.assertEqual(len(rows),6);self.assertEqual(float(rows[-1]['time_s']),5.)
        s.handle('export_json');self.assertIn('history',json.loads(s.download['text']))

    def test_incomplete_mission_cannot_pass(self):
        s=Simulator();s.reset('Boarding');s.advance(120)
        self.assertFalse(s.stats()['passed'])

    def test_all_missions_achievable(self):
        for name in SCENARIOS:
            if name=='Free play':continue
            with self.subTest(name=name):
                s=Simulator();s.reset(name)
                while not s.finished():
                    if s.fault_at(s.time) and not s.identified:
                        s.diagnose(s.fault_at(s.time));s.handle('controls',{'changes':{'on':False}});s.handle('service')
                    if s.serviced and not s.controls['on']:s.handle('controls',{'changes':{'on':True}})
                    s.advance(60)
                self.assertTrue(s.stats()['passed'],s.stats())
                self.assertLess(s.row()['relative_error'],1e-8)

if __name__=='__main__': unittest.main()
