"""Streamlit entry point: python -m streamlit run app.py

The HTML component displays the panel and sends user actions. All physics and
mission state stay in Python. A component rerender does not reset the run.
"""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from engine import Simulator

st.set_page_config(page_title='Aircraft Cabin Cooling',page_icon='✈',layout='wide',initial_sidebar_state='collapsed')
st.markdown('''<style>
.stApp{background:#0c1421}.block-container{padding:0 0 .5rem;max-width:1600px}
header[data-testid="stHeader"]{background:transparent;height:0}
[data-testid="stAppViewContainer"]{background:#0c1421}
</style>''',unsafe_allow_html=True)
control_panel=components.declare_component('aircraft_cooling_panel',path=str(Path(__file__).parent/'frontend'))
if 'simulator' not in st.session_state or getattr(st.session_state.simulator,'schema_version',0)!=4:
    st.session_state.simulator=Simulator()
    st.session_state.last_panel_action=None
    st.session_state.panel_error=None
sim=st.session_state.simulator

@st.fragment(run_every=.5 if (sim.running or (sim.race and sim.race.running)) else None)
def cockpit():
    was_running=sim.running or bool(sim.race and sim.race.running)
    if was_running: sim.handle('tick')
    now_running=sim.running or bool(sim.race and sim.race.running)
    if was_running and not now_running: st.rerun()
    payload=sim.payload()
    payload['error']=st.session_state.panel_error
    value=control_panel(payload=payload,key='cockpit',default=None)
    if isinstance(value,dict) and value.get('seq')!=st.session_state.last_panel_action:
        st.session_state.last_panel_action=value.get('seq')
        try:
            sim.handle(value.get('action'),value.get('data',{}))
            st.session_state.panel_error=None
        except (ValueError,TypeError,KeyError) as error:
            st.session_state.panel_error=str(error)
        st.rerun()

cockpit()
