"""V3 hardware, independent optimization checks and synchronized race behavior."""
from pathlib import Path
import sys,unittest,math,itertools,json
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Simulator
from features import CATALOG,DEFAULT_HARDWARE,configure,optimize
from model import Settings,DEFAULT_CONTROLS,CP,R,pack,thermodynamics,operating_point


class OptimizerTests(unittest.TestCase):
    def test_search_is_nonmutating_and_matches_independent_linear_solution(self):
        s=Simulator();before=s.state.copy();controls=dict(s.controls)
        result=optimize(s,min_supply_c=0)
        self.assertTrue((before==s.state).all());self.assertEqual(controls,s.controls)
        self.assertEqual(s.time,0);self.assertIsNotNone(result['best'])
        # In this case all flows are below the outside capacity rate, so solve
        # cooling = mdot * q_per_kg analytically and round the required flow UP.
        eta_c=.8;eta_t=.85;eps=.8;eta_r=.9;temp=s.state[0];outside=303.15
        feasible=[]
        for i in range(57):
            ratio=1.2+.05*i
            t2=temp*(1+(ratio**(R/CP)-1)/eta_c)
            t3=(1-eps)*t2+eps*outside
            t4=t3*(1-eta_t*(1-ratio**(-R/CP)))
            q=CP*(temp-t4)
            if q<=0:continue
            flow=math.ceil(result['required_kw']*1000/q/.05-1e-10)*.05
            power=flow*CP*((t2-temp)-eta_r*(t3-t4))
            if 0<flow<=3 and t4>=273.15 and t2<=550 and power<=150000:
                feasible.append((power,flow,ratio))
        expected=min(feasible)
        self.assertAlmostEqual(result['best']['power_kw']*1000,expected[0],places=6)
        self.assertAlmostEqual(result['best']['flow'],expected[1])
        self.assertAlmostEqual(result['best']['ratio'],expected[2])
        self.assertGreaterEqual(result['best']['cooling_kw'],result['required_kw'])

    def test_apply_is_explicit_and_recommendation_expires(self):
        s=Simulator();s.handle('optimize');self.assertTrue(s.controls['automatic'])
        s.handle('controls',{'changes':{'shade':1}})
        self.assertTrue(s.payload()['optimizer']['stale'])
        with self.assertRaises(ValueError):s.handle('apply_optimum')
        s.handle('optimize');best=dict(s.optimization['best']);s.handle('apply_optimum')
        self.assertFalse(s.controls['automatic']);self.assertEqual(s.controls['flow'],best['flow'])
        self.assertTrue(s.optimization['applied'])
        with self.assertRaises(ValueError):s.handle('apply_optimum')

    def test_time_advancement_expires_search(self):
        s=Simulator();s.handle('optimize');s.advance(1)
        with self.assertRaises(ValueError):s.handle('apply_optimum')

    def test_no_cooling_demand_selects_pack_off(self):
        s=Simulator();s.state[0]=293.15;s.controls.update(passengers=0,other_kw=0,solar_wm2=0,door_open=0)
        best=optimize(s)['best'];self.assertFalse(best['on']);self.assertEqual(best['power_kw'],0)

    def test_infeasible_and_invalid_constraints(self):
        s=Simulator();result=optimize(s,20);self.assertIsNone(result['best'])
        self.assertEqual(result['feasible_count'],0)
        for v in [float('nan'),21,-21]:
            with self.assertRaises(ValueError):optimize(s,v)

    def test_paused_healthy_state_required(self):
        s=Simulator();s.running=True
        with self.assertRaises(ValueError):optimize(s)
        s.running=False;s.handle('inject',{'fault':'Airflow restriction'})
        with self.assertRaises(ValueError):optimize(s)


class WorkshopTests(unittest.TestCase):
    def test_catalog_changes_measured_performance(self):
        s=Settings();c=dict(DEFAULT_CONTROLS,automatic=False);base=pack(296.65,c,s)
        compressor=configure(s,dict(DEFAULT_HARDWARE,compressor='efficient'))
        r=pack(296.65,c,compressor);self.assertLess(r['compressor_w'],base['compressor_w'])
        turbine=configure(s,dict(DEFAULT_HARDWARE,turbine='efficient'))
        r=pack(296.65,c,turbine);self.assertLess(r['t4_c'],base['t4_c']);self.assertLess(r['external_w'],base['external_w'])
        hx=configure(s,dict(DEFAULT_HARDWARE,heat_exchanger='large'))
        r=pack(296.65,c,hx);self.assertGreater(r['hx_w'],base['hx_w'])
        compact=configure(s,dict(DEFAULT_HARDWARE,heat_exchanger='compact'))
        self.assertLess(pack(296.65,c,compact)['hx_w'],base['hx_w'])

    def test_capacity_enforced_and_high_capacity_available(self):
        s=Simulator();s.handle('install_hardware',{'choices':dict(DEFAULT_HARDWARE,compressor='efficient')})
        with self.assertRaises(ValueError):s.handle('controls',{'changes':{'flow':2.5}})
        s.controls['flow']=4;self.assertLessEqual(s.row()['actual_flow'],2.4)
        s.reset();s.handle('install_hardware',{'choices':dict(DEFAULT_HARDWARE,compressor='high_capacity')})
        s.handle('controls',{'changes':{'automatic':False,'flow':4}})
        self.assertEqual(s.row()['actual_flow'],4);self.assertEqual(s.settings.power_limit_w,180000)

    def test_install_is_transactional_and_requires_fresh_run(self):
        s=Simulator();choices=dict(DEFAULT_HARDWARE,heat_exchanger='large')
        for data in [dict(choices=choices,budget=1),dict(choices=choices,mass_limit=1),dict(choices=choices,budget=float('nan')),dict(choices=dict(choices,turbine='bad'))]:
            with self.assertRaises(ValueError):s.handle('install_hardware',data)
            self.assertEqual(s.hardware,DEFAULT_HARDWARE);self.assertEqual(s.time,0)
        s.advance(1)
        with self.assertRaises(ValueError):s.handle('install_hardware',{'choices':choices})
        s.reset();s.handle('install_hardware',{'choices':choices});s.reset('Boarding')
        self.assertEqual(s.hardware,choices);self.assertEqual(s.settings.outside_flow,6.5)

    def test_preview_does_not_install(self):
        s=Simulator();p=s.handle('workshop_preview',{'choices':dict(DEFAULT_HARDWARE,turbine='efficient')})
        self.assertEqual(s.hardware,DEFAULT_HARDWARE)
        self.assertEqual(p['equipment']['preview']['parts']['turbine']['eta'],.92)
        self.assertEqual(s.settings.turbine_eta,.85)

    def test_all_27_designs_conserve_and_have_nonnegative_generation(self):
        for c,h,t in itertools.product(*[[p['id'] for p in CATALOG[k]] for k in ('compressor','heat_exchanger','turbine')]):
            settings=configure(Settings(),dict(compressor=c,heat_exchanger=h,turbine=t))
            row=operating_point(300,dict(DEFAULT_CONTROLS,automatic=False),{},settings)
            self.assertLess(abs(row['pack_error_w']),1e-7)
            for value in thermodynamics(row,settings)['entropy_generation_wk'].values():self.assertGreaterEqual(value,-1e-8)
            row=pack(300,DEFAULT_CONTROLS,settings,'Heat-exchanger blockage')
            self.assertAlmostEqual(row['outside_flow'],settings.outside_flow*.35)

    def test_updated_power_rating_is_used_by_warning_panel(self):
        s=Simulator();s.handle('install_hardware',{'choices':dict(DEFAULT_HARDWARE,compressor='efficient')})
        r=s.row();r['external_w']=145000;s.refresh_alerts(r)
        self.assertIn('POWER_LIMIT',[a['code'] for a in s.active_alerts()])


class CompetitionTests(unittest.TestCase):
    def create(self):
        s=Simulator();s.handle('race_create',{'scenario':'Boarding'});return s

    def test_common_conditions_and_independent_histories(self):
        s=self.create();race=s.race
        self.assertEqual(race.player.settings,race.auto.settings)
        self.assertFalse(race.player.controls['automatic']);self.assertTrue(race.auto.controls['automatic'])
        s.handle('race_controls',{'changes':{'flow':.2,'ratio':1.4}});s.handle('race_step',{'seconds':120})
        self.assertEqual(race.player.time,race.auto.time);self.assertEqual(s.time,0)
        for key in ['passengers','outside_c','solar_wm2','door_open','shade']:
            self.assertEqual(race.player.row()[key],race.auto.row()[key])
        self.assertNotEqual(race.player.row()['cabin_c'],race.auto.row()['cabin_c'])
        self.assertEqual(race.auto.controls['ratio'],2)
        self.assertIsNot(race.auto.history,race.player.history)
        for actor in (race.player,race.auto):self.assertLess(actor.row()['relative_error'],1e-8)

    def test_unfair_controls_and_fault_scenarios_rejected(self):
        s=self.create()
        for change in [{'shade':1},{'outside_c':-20},{'automatic':True},{'flow':4}]:
            with self.assertRaises(ValueError):s.handle('race_controls',{'changes':change})
        with self.assertRaises(ValueError):s.handle('race_create',{'scenario':'Mystery fault'})
        with self.assertRaises(ValueError):s.handle('race_step',{'seconds':121})

    def test_main_changes_do_not_change_existing_competition(self):
        s=self.create();s.handle('controls',{'changes':{'shade':1}})
        self.assertEqual(s.race.player.controls['shade'],.5)
        self.assertEqual(s.race.auto.controls['shade'],.5)

    def test_tick_advances_both_and_pause_all_stops_clock(self):
        s=self.create();s.handle('race_start');self.assertFalse(s.running)
        s.race.last_wall=99
        with patch('features.time.monotonic',return_value=100):s.handle('tick')
        self.assertEqual(s.race.player.time,20);self.assertEqual(s.race.auto.time,20)
        s.handle('pause_all')
        with patch('features.time.monotonic',return_value=101):s.handle('tick')
        self.assertEqual(s.race.player.time,20);self.assertFalse(s.race.running)
        s.handle('start');self.assertTrue(s.running);self.assertFalse(s.race.running)

    def test_no_cooling_cannot_win_by_zero_energy(self):
        s=self.create();s.handle('race_controls',{'changes':{'on':False}})
        for _ in range(10):s.handle('race_step',{'seconds':120})
        self.assertEqual(s.race.player.time,1200);self.assertEqual(s.race.auto.time,1200)
        self.assertEqual(s.race.player.stats()['energy_kwh'],0)
        self.assertIn('AUTO wins',s.race.verdict())
        s.handle('race_export');export=json.loads(s.download['text'])
        self.assertEqual(len(export['player_history']),1201)
        self.assertEqual(export['comparison']['time_s'],1200)

    def test_setup_rejects_active_main_and_install_clears_race(self):
        s=Simulator();s.running=True
        with self.assertRaises(ValueError):s.handle('race_create',{'scenario':'Boarding'})
        s.running=False;s.handle('race_create');s.handle('install_hardware',{'choices':DEFAULT_HARDWARE})
        self.assertIsNone(s.race)


class FlowDiagramTests(unittest.TestCase):
    def test_signed_boundary_balances_at_cooling_heating_and_zero_flow(self):
        s=Simulator()
        for controls,temp in [(dict(automatic=False,ratio=2),300),(dict(automatic=False,ratio=1.2,outside_c=45,effectiveness=.5),270),(dict(on=False),300)]:
            s.controls.update(controls);s.state[0]=temp;p=s.payload();flows=p['energy_flows']
            vals={f['key']:f['value_w'] for f in flows['boundary']}
            self.assertAlmostEqual(vals['shaft']+vals['cooling'],vals['exchanger']+vals['loss'],places=7)
            internal={f['key']:f['value_w'] for f in flows['internal']}
            self.assertAlmostEqual(internal['compressor'],vals['shaft']+internal['recovered'],places=7)
            self.assertLess(abs(flows['residual_w']),1e-7)
            json.dumps(p,allow_nan=False)


if __name__=='__main__':unittest.main()
