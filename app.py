"""Run with: python -m streamlit run app.py"""
import copy
import time
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from model import (SETTINGS, DEFAULTS, MISSIONS, DURATION, initial_state,
                   conditions, advance, record, feedback)

st.set_page_config(page_title='Aircraft cabin cooling', layout='centered')
st.title('Aircraft Cabin Cooling Project')
st.write('Adjust the cooling system to keep the cabin between 22 and 25 °C.')
ss = st.session_state
for key, value in {'running': False, 'run': None, 'cases': [], 'last_tick': 0., 'last_page': ''}.items():
    if key not in ss: ss[key] = copy.deepcopy(value)
page = st.sidebar.radio('Menu', ['Instructions', 'Free play', 'Mission', 'Compare cases'])
if page != ss.last_page:
    ss.running = False
    ss.last_page = page


def reset(mode):
    s = SETTINGS.copy()
    if mode != 'Free play': s['initial_c'] = 24.0
    y = initial_state(s)
    ss.run = {'mode': mode, 'settings': s, 'state': y, 'time': 0.,
              'history': [record(0., y, DEFAULTS, s, mode)]}
    ss.running = False


def cabin_cross_section(row, running):
    """Illustrative seating and airflow; the model has one cabin temperature."""
    active = row['flow'] > 0
    supply = '#2474b5' if row['t4_c'] < row['cabin_c'] else '#b34530'
    if not active: supply = '#888888'
    motion = 'air 1.5s linear infinite' if running and active else 'none'
    seats = ''.join(f'''<g transform="translate({x}, 0)">
        <rect x="-15" y="222" width="30" height="26" rx="4" fill="#aab4bf"/>
        <path d="M-18 250 H18 M-12 252 V267 M12 252 V267" stroke="#52606d" stroke-width="4"/>
        </g>''' for x in (235, 280, 325, 395, 440, 485))
    heat = '<path d="M280 218 V192 M440 218 V192" stroke="#b34530" stroke-width="2" marker-end="url(#heat)"/>' if row['passengers'] else ''
    supply_text = f"Supply from turbine: {row['t4_c']:.1f} °C" if active else 'No supply airflow'
    return_text = f"Return to compressor: {row['flow']:.2f} kg/s" if active else 'Recirculation stopped'
    return f'''<style>@keyframes air {{to {{stroke-dashoffset:-24}}}}</style>
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 390" width="100%" role="img" aria-labelledby="cabin-title cabin-desc">
      <title id="cabin-title">Aircraft cabin cross-section</title>
      <desc id="cabin-desc">Schematic front view with six example seats. Supply enters above the seats and return air leaves near the floor. The entire cabin uses one uniform temperature.</desc>
      <rect width="720" height="390" fill="white"/>
      <defs>
        <marker id="supply" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="{supply}"/></marker>
        <marker id="return" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="#737373"/></marker>
        <marker id="heat" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L5 3 L0 6" fill="#b34530"/></marker>
      </defs>
      <ellipse cx="360" cy="185" rx="214" ry="155" fill="#f4f7fa" stroke="#52606d" stroke-width="3"/>
      <ellipse cx="360" cy="185" rx="205" ry="146" fill="none" stroke="#b1bac4"/>
      <path d="M182 270 H538" stroke="#52606d" stroke-width="4"/>
      {seats}
      {heat}
      <g font-family="Arial, sans-serif" text-anchor="middle" fill="#222222">
        <text x="360" y="20" font-size="16" fill="{supply}">{supply_text}</text>
        <text x="360" y="139" font-size="22">Cabin: {row['cabin_c']:.1f} °C</text>
        <text x="360" y="164" font-size="14">Uniform air temperature</text>
        <text x="360" y="185" font-size="14">{row['passengers']} passengers · Heat load: {row['load_w']/1000:.1f} kW</text>
        <text x="360" y="294" font-size="13">Floor</text>
        <text x="360" y="366" font-size="16">{return_text}</text>
      </g>
      <g fill="none" stroke-width="3" stroke-dasharray="8 4" style="animation:{motion}">
        <path d="M360 28 V70 H250 Q213 70 207 110 L194 190 M360 70 H470 Q507 70 513 110 L526 190" stroke="{supply}" marker-end="url(#supply)"/>
        <path d="M194 230 V305 H335 M526 230 V305 H385" stroke="#737373" marker-end="url(#return)"/>
      </g>
    </svg>'''


if page == 'Instructions':
    st.subheader('How the system works')
    st.write('Cabin air → compressor → heat exchanger → turbine → cabin.')
    st.write('A separate outside-air stream takes heat away at the heat exchanger. Passengers add heat to the cabin.')
    st.write('Use Free play to change the inputs. In Mission mode, respond to a change at 5 minutes. Start runs automatically; Pause stops time; Step advances 5 seconds.')
    st.write('Save two runs and open Compare cases. Saved runs are lost when the browser session ends, so download the comparison CSV.')
    st.subheader('Assumptions')
    st.write('Ideal dry air, constant specific heats, uniform cabin temperature, fixed cabin mass and volume. Cabin pressure changes with temperature. No ventilation, humidity, duct losses or detailed aircraft geometry.')
    st.write('Cabin: 300 m³, initial pressure 75 kPa, interior heat capacity 1000 kJ/K. Each passenger adds 80 W of sensible heat; other heat is fixed at 3 kW.')
    st.write('Compressor efficiency 0.80; turbine efficiency 0.85. Recover 90% of turbine power; the recovery loss goes outside. Outside cooling airflow is 5 kg/s. These values are project assumptions.')
    st.write('See README.md for the equations, validation and setup instructions.')

elif page in ('Free play', 'Mission'):
    mode = st.selectbox('Mission', MISSIONS) if page == 'Mission' else 'Free play'
    mission = page == 'Mission'
    if ss.run is None or ss.run['mode'] != mode: reset(mode)
    if mission:
        events = {'More passengers': 'Passenger count changes from 100 to 180.',
                  'Hot day': 'Outside cooling air changes from 30 to 40 °C.',
                  'Heat exchanger problem': 'Heat-exchanger effectiveness changes from 0.80 to 0.60.'}
        st.info('At 5 minutes: ' + events[mode] + ' Adjust airflow, pressure ratio and pack on/off.')
    controls = DEFAULTS.copy()
    controls['on'] = st.sidebar.checkbox('Cooling system on', value=True)
    controls['flow'] = st.sidebar.slider('Airflow (kg/s)', 0.0, 3.0, 1.5, 0.05)
    controls['ratio'] = st.sidebar.slider('Compressor pressure ratio', 1.2, 6.0, 3.0, 0.05)
    if not mission:
        controls['passengers'] = st.sidebar.slider('Passengers', 0, 180, 100)
        controls['outside_c'] = st.sidebar.slider('Outside cooling air (°C)', -20., 45., 30., 1.)
        controls['effectiveness'] = st.sidebar.slider('Heat-exchanger effectiveness', 0.60, 0.95, 0.80, 0.01)

    def step(seconds):
        run = ss.run
        while seconds > 0 and run['time'] < DURATION and 200 < run['state'][0] < 360:
            dt = min(5., seconds, DURATION-run['time'])
            run['history'][-1] = record(run['time'], run['state'], controls, run['settings'], mode)
            run['state'] = advance(run['state'], run['time'], run['time']+dt, controls, run['settings'], mode)
            run['time'] += dt
            run['history'].append(record(run['time'], run['state'], controls, run['settings'], mode))
            seconds -= dt
        if run['time'] >= DURATION or not 200 < run['state'][0] < 360: ss.running = False

    @st.fragment(run_every=0.5 if ss.running else None)
    def simulation():
        run = ss.run
        finished = run['time'] >= DURATION or not 200 < run['state'][0] < 360
        buttons = st.columns(5)
        if buttons[0].button('Start', disabled=ss.running or finished):
            ss.running = True; ss.last_tick = time.monotonic(); st.rerun()
        if buttons[1].button('Pause', disabled=not ss.running):
            ss.running = False; st.rerun()
        if buttons[2].button('Step 5 s', disabled=ss.running or finished): step(5.)
        if buttons[3].button('Advance 60 s', disabled=ss.running or finished): step(60.)
        if buttons[4].button('Reset'): reset(mode); st.rerun()
        if ss.running and time.monotonic()-ss.last_tick >= 0.45:
            step(10.)
            ss.last_tick = time.monotonic()
            if not ss.running: st.rerun()
        row = record(run['time'], run['state'], controls, run['settings'], mode)
        df = pd.DataFrame(run['history'])
        st.write(f"Time: {run['time']/60:.2f} / 20 min | Passengers: {row['passengers']}")
        a, b = st.columns(2)
        a.metric('Cabin temperature', f"{row['cabin_c']:.2f} °C")
        b.metric('External shaft power', f"{row['external_w']/1000:.2f} kW")
        st.subheader('Aircraft cabin cross-section')
        components.html(cabin_cross_section(row, ss.running), height=400)
        st.caption('Schematic only: six example seats represent the cabin. Arrows show supply and return paths; red arrows show passenger heat. Airflow moves during playback. This is not a spatial airflow simulation.')
        # A basic moving dashed line represents recirculating air, not a CFD result.
        animation = 'move 1s linear infinite' if ss.running and row['flow'] > 0 else 'none'
        components.html('''<style>@keyframes move {to {stroke-dashoffset:-24}}</style>
        <svg viewBox="0 0 640 105" width="100%" role="img" aria-label="Recirculating airflow">
        <g fill="#eeeeee" stroke="black"><rect x="5" y="5" width="110" height="35"/>
        <rect x="160" y="5" width="120" height="35"/><rect x="325" y="5" width="150" height="35"/>
        <rect x="520" y="5" width="110" height="35"/></g>
        <g font-family="Arial" font-size="14" text-anchor="middle"><text x="60" y="28">Cabin</text>
        <text x="220" y="28">Compressor</text><text x="400" y="28">Heat exchanger</text><text x="575" y="28">Turbine</text>
        <text x="400" y="100" fill="gray">Separate outside air removes heat at the exchanger</text></g>
        <path d="M115 22 H160 M280 22 H325 M475 22 H520 M575 40 V65 H60 V40"
        fill="none" stroke="#555555" stroke-width="3" stroke-dasharray="8 4" style="animation:''' + animation + '''"/>
        </svg>''', height=120)
        if row['t4_c'] < 0 and row['flow'] > 0: st.warning('Supply air is below freezing. Moisture and icing are not modeled.')
        if row['t2_c'] > 276.85 or row['external_w'] > 150000: st.warning('Illustrative equipment limit exceeded: 550 K compressor outlet or 150 kW external power.')
        if not 15 <= row['cabin_c'] <= 32: st.warning('Cabin is outside the illustrative 15–32 °C mission limits.')
        if row['cooling_w'] < 0: st.warning('The system is heating the cabin.')
        if not 200 < run['state'][0] < 360: st.error('Outside the model range (200–360 K). Reset to continue.')
        plots = df.assign(minutes=df.time_s/60).set_index('minutes')
        st.write('Cabin temperature (°C), with comfort limits')
        st.line_chart(plots[['cabin_c']].assign(lower_limit=22., upper_limit=25.))
        with st.expander('Component conditions and other graphs'):
            st.dataframe(pd.DataFrame({'State': ['1: compressor inlet','2: compressor outlet','3: HX outlet','4: turbine outlet'],
                'Temperature (°C)': [row[f't{i}_c'] for i in range(1,5)],
                'Pressure (kPa)': [row['pressure_kpa'],row['high_pressure_kpa'],row['high_pressure_kpa'],row['pressure_kpa']]}), hide_index=True)
            st.write('Cabin pressure (kPa)'); st.line_chart(plots[['pressure_kpa']])
            st.write('Cabin air mass (kg), constant in this model'); st.line_chart(plots[['mass_kg']])
            st.write('Heat and work rates (kW)')
            st.line_chart(plots[['load_w','cooling_w','compressor_w','turbine_w','hx_w']]/1000)
        st.write(f"Heat load: {row['load_w']/1000:.2f} kW | Cooling: {row['cooling_w']/1000:.2f} kW | Energy used: {row['energy_kwh']:.3f} kWh")
        cop = row['cooling_w']/row['external_w'] if row['external_w'] > 0 else None
        st.write(f'Cooling COP: {cop:.2f}' if cop is not None else 'Cooling COP: undefined (system off)')
        st.write(f"Cabin energy residual: {row['cabin_error_j']:.2e} J | Overall residual: {row['overall_error_j']:.2e} J")
        st.caption('Cabin mass balance: zero accumulation, equal recirculating inlet/outlet flow. Volume is fixed. Energy residuals compare stored energy with integrated heat/work.')
        comfort, violations, passed = feedback(run['history'], mission)
        st.write(f'Comfort time: {comfort:.1f}% | Limit violation time: {violations:.1f} s')
        if mission:
            st.caption('Pass: finish 20 min, ≥95% comfort after a 2 min grace period, no limit violations throughout the run, and relative energy error <10⁻⁶. Comfort is sampled every 5 s. Minimize energy among passing runs.')
            if run['time'] >= DURATION:
                (st.success if passed else st.error)('Mission passed' if passed else 'Mission not passed')
        if st.button('Save case', disabled=ss.running or run['time']==0):
            ss.cases.append(copy.deepcopy(run)); st.success('Case saved for comparison.')
        st.download_button('Download results CSV', df.to_csv(index=False), 'results.csv', 'text/csv')
    simulation()

elif page == 'Compare cases':
    st.write('Save at least two paused runs before comparing.')
    if len(ss.cases) >= 2:
        a = st.selectbox('Case A', range(len(ss.cases)), index=0)
        b = st.selectbox('Case B', range(len(ss.cases)), index=1)
        if a == b: st.warning('Select different cases.')
        else:
            runs = [ss.cases[a], ss.cases[b]]
            if runs[0]['mode'] != runs[1]['mode'] or runs[0]['time'] != runs[1]['time']:
                st.warning('Different scenarios or durations: energy use is not directly comparable.')
            rows=[]; frames=[]
            for label, run in zip(['A','B'], runs):
                last = run['history'][-1]; comfort, violations, passed = feedback(run['history'], run['mode']!='Free play')
                rows.append({'Case':label,'Mode':run['mode'],'Time (min)':run['time']/60,
                    'Final temperature (°C)':last['cabin_c'],'Pressure (kPa)':last['pressure_kpa'],
                    'Mass (kg)':last['mass_kg'],'Volume (m³)':run['settings']['volume'],
                    'Energy (kWh)':last['energy_kwh'],'Cooling removed (MJ)':last['cooling_j']/1e6,
                    'Cooling COP':last['cooling_j']/(last['energy_kwh']*3.6e6) if last['energy_kwh']>0 else None,
                    'Turbine power (kW)':last['turbine_w']/1000,
                    'Comfort (%)':comfort,'Limit violations (s)':violations})
                frame=pd.DataFrame(run['history']); frame['case']=label; frames.append(frame)
            st.dataframe(pd.DataFrame(rows).set_index('Case').T)
            combined=pd.concat(frames)
            for field in ['cabin_c','energy_kwh']:
                st.write(field)
                st.line_chart(combined.pivot(index='time_s',columns='case',values=field))
            st.download_button('Download comparison CSV',combined.to_csv(index=False),'comparison.csv','text/csv')
    if st.button('Clear saved cases'): ss.cases=[]; st.rerun()
