# Aircraft Cabin Cooling — upgraded app

This version implements **items 1–6 from the numbered upgrade plan**:

1. Larger animated cabin/compressor/heat exchanger/turbine schematic, with temperature-based colors, moving particles and rotating equipment.
2. Pilot-style control panels, target-temperature dial, instruments, hot/comfortable/cold indication and a 0–100% temperature comfort score.
3. Real model disturbances, fault diagnosis and an explicit simulated ground-service workflow.
4. Ten selectable scenarios, including linear boarding and deplaning.
5. Manual airflow operation and automatic temperature control.
6. Run feedback, saved-case comparison and CSV/JSON export.

This is an educational model inspired by aircraft panels. It does not reproduce a particular aircraft or provide operational guidance.

## Run with Streamlit (assignment entry point)

Use Python 3.11 or 3.12. Extract the **whole folder** and open a terminal inside it:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On a Mac use `python3` if `python` is unavailable. For an isolated environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Windows activation is `.venv\Scripts\activate` from Command Prompt. Streamlit opens a local browser page, usually http://localhost:8501. Leave the terminal running. Stop with Ctrl+C.

**Keep `frontend/index.html` beside the Python files in the supplied folder structure.** The panel needs no npm install, external images, fonts or online JavaScript libraries. The required submission entry point is still `app.py`.

If updating a GitHub/Streamlit Cloud project, upload the entire folder contents, including `engine.py`, `scenarios.py`, and `frontend/index.html`. Replacing only the old `app.py` is insufficient. A live deployment requires you to upload these files to your repository and reboot/redeploy through your existing hosting service. This ZIP does not update an existing deployed app automatically.

## Optional local preview launcher

If Streamlit is unavailable but NumPy is installed, the same HTML panel and Python model also run with:

```sh
python local_server.py
```

Open http://127.0.0.1:8502. This launcher binds to localhost only. It is an optional preview alternative, not the Streamlit submission command. It shares the same model, state manager, missions and control handlers. No physics runs in the browser.

## First session

1. Start in Free play with AUTO and a 23.5 °C target. Press Start or use Step +5 s / +60 s while paused.
2. Set playback to 20× or 60× to see the cabin respond. Air particles and rotating symbols pause when time is paused or the pack has no flow.
3. Switch to MANUAL. The airflow slider directly commands flow. In AUTO it is the controller's maximum flow.
4. Use Mission library to load Boarding or Deplaning. The passenger heat schedule changes continuously over ten minutes, then holds its final value.
5. Try a fault mission. Compare commanded/measured flow, compressor power and all four state temperatures before diagnosing.
6. After a correct diagnosis, switch PACK to ISOLATE, request ground service, and advance 60 simulated seconds. Then switch the pack on again. This is explicitly a ground-training maintenance abstraction, not an in-flight repair.
7. Pause and save a run. Repeat with another strategy and open Compare runs. Download CSV/JSON before closing the session.

## Scenarios

| Scenario | Scheduled behavior |
|---|---|
| Free play | Editable passenger count, environment and equipment; manual fault injection |
| Boarding | 0 to 180 equivalent passengers linearly over 600 s, then hold |
| Deplaning | 180 to 0 equivalent passengers linearly over 600 s, then hold |
| Hot day | Outside cooling air rises from 30 to 40 °C over 300–600 s |
| Compressor recovery | Compressor trip at 240 s |
| Blocked exchanger | Heat-exchanger blockage at 240 s |
| Airflow recovery | Flow restriction at 240 s |
| Mystery fault | One seeded, hidden equipment fault at 240 s |
| Energy saver | Stay comfortable using at most 7.5 kWh over 20 min |
| Cabin cooldown | Reach 25 °C from 32 °C by 10 min, then maintain comfort |

Free play starts at 28 °C. Other missions start at 24 °C except Cabin cooldown. Occupancy ramps prescribe heat generation. Doors and ventilation are not modeled; cabin air mass does not grow when passengers board. Fractional counts represent a continuous equivalent occupancy load, and the display shows one decimal during the ramps.

## Model

`model.py` contains the thermodynamics. `scenarios.py` contains schedules. `engine.py` advances the system and manages scoring, faults, diagnosis and saved runs. `app.py` supplies the Streamlit bridge. `frontend/index.html` contains the HTML/CSS/JavaScript panel and illustrative SVG animation.

The previous sealed-cabin assumptions remain: ideal dry air, fixed cabin mass and 300 m³ volume, initial 75 kPa absolute pressure, cp = 1005 J/(kg K), cv = 718 J/(kg K), and a 1,000,000 J/K lumped interior capacity. Cabin pressure changes with temperature. Compressor/turbine isentropic efficiencies are 0.80/0.85. Useful shaft recovery is 90%; the rest goes outside. Outside cooling flow is nominally 5 kg/s.

- Cabin mass: `m = p0 V / (R T0)`.
- Cabin storage: `Ceff = m cv + Cinterior`.
- Cabin balance: `Ceff dT/dt = N × 80 + Qother − mdot cp (Tcabin − Tsupply)`.
- Compressor: `T2 = T1 [1 + (rp^(R/cp) − 1)/eta_c]`.
- Heat exchanger: `Qhx = eps min(mdot, mdot_outside) cp (T2 − Toutside)`.
- Turbine: `T4 = T3 [1 − eta_t (1 − rp^(−R/cp))]`.
- External shaft demand: `Wext = Wcompressor − 0.90 Wturbine`.

Temperatures inside the calculations are kelvin. Heat and power quantities above are rates. Energy histories integrate the corresponding rates. RK4 uses internal steps no greater than 1 simulated second by default, splitting exactly at schedule and service boundaries. Integrals of load, cooling, external shaft work, heat rejection, recovery loss and turbine work support first-law checks.

AUTO uses a healthy-pack estimate of cooling per kg/s plus temperature feedback with a 240 s response time scale. It clamps demand between zero and the selected flow ceiling. The controller does not know a hidden fault. It is a simplified feedforward/proportional controller, not a certified control law. MANUAL applies the chosen flow directly.

## Faults and diagnosis

- **Compressor trip:** isolates the pack. Actual pack flow and compressor/turbine power become zero.
- **Heat-exchanger blockage:** effective heat-exchanger effectiveness and outside cooling flow each fall to 35% of nominal. Heat rejection changes and the supply warms.
- **Airflow restriction:** actual circulating flow falls to 35% of its command. Flow mismatch appears on the instruments.

These are imposed teaching faults with declared severity factors, not predictions of failure mechanisms. Training hints reveal the active fault and explain its clues. Diagnosis mode conceals the name until correctly identified. The Mystery fault seed repeats the same hidden fault, useful for controlled comparisons. The event log records commands and diagnosis attempts. Ground service takes 60 simulated seconds and requires a correct diagnosis plus pack isolation.

## Comfort and engineering feedback

The instantaneous comfort score is 100% from 22 to 25 °C. Outside that band it falls 20 percentage points per degree, clamped to 0%. This is temperature-only feedback, not PMV or a physiological comfort model.

**Time comfortable** is different: it measures the fraction of evaluated simulation time inside 22–25 °C, using linear interpolation across ≤1 s internal steps. **Average comfort score** is a time average of the instantaneous teaching score.

Mission pass requires completion, at least 90% time comfortable after the mission grace period, no equipment/safety-limit violations and normalized energy residual below 10⁻⁶. Grace is 120 s for most missions and 600 s for cooldown. Fault missions also require correct diagnosis and completed ground service. Energy saver requires ≤7.5 kWh; cooldown requires reaching ≤25 °C by 600 s. Among passing strategies, compare energy use to improve efficiency. There are no arbitrary game points.

Assumed equipment limits are 550 K compressor exit and 150 kW external shaft demand. Cabin limits are 15–32 °C. Subfreezing supply creates a warning, but no icing calculation. Leaving the 200–360 K cabin model domain stops a run. These limits are educational assumptions, not aircraft operating specifications.

Saved cases are independent copies of run histories and their initial settings. Reset preserves them; Clear saved runs removes them. Up to eight cases are kept per session. Compare equivalent scenarios, durations, seeds and comfort objectives. CSV contains the full run history; JSON includes controls, action/diagnosis log and performance metrics. Export before ending the session.

## Verification

```sh
python validation.py
```

Optional frontend logic test, if Node is available:

```sh
node tests/frontend_unit_test.js
```

The Python suite verifies analytical component/cabin solutions, integrated energy, linear passenger schedules and their total heat, solver step-size convergence, all fault effects, comfort calculation, diagnosis/service guards, export, independent saved cases, mission feasibility and the actual local HTTP API.

The JavaScript test runs the real frontend code against a small DOM shim. It checks rendering logic and control messages, including mission input locking and comparison tables. **It does not prove browser layout, animation timing, downloads or the real Streamlit component bridge.**

The authoring environment has NumPy but cannot install Streamlit. The local Chromium wrapper points to a missing executable, and the separate cloud browser cannot reach this workspace's localhost. Therefore actual browser and Streamlit runtime acceptance remain pending. The included evidence identifies passing tests and skips honestly; no application screenshot is claimed.

After launching on your machine, check Start/Pause, animated colors, manual controls, boarding/deplaning, fault diagnosis and service, mission scoring, two saved runs and CSV/JSON downloads. Verify the display at your intended presentation size.

## Scope and reporting

The schematic resembles an aircraft control panel, but does not replicate the dual-pack architecture in the reference images. This upgrade implements the six numbered features, not all optional brainstorm additions. There is one uniform cabin temperature and one pack. No humidity, latent passenger heat, condensation, icing protection, fresh-air ventilation, door exchange, separate cabin zones, detailed wall conduction, duct pressure losses, or motor/fan electrical losses are modeled.

The previous app, parameter studies and report are preserved separately. New control laws, faults and mission schedules mean those earlier results should not be relabeled as results of this upgrade. Rerun the relevant investigations when updating the report/presentation.

References for the component relations and UI bridge:
- NASA compressor thermodynamics: https://www.grc.nasa.gov/www/k-12/airplane/compth.html
- NASA power turbine thermodynamics: https://www.grc.nasa.gov/www/k-12/airplane/powtrbth.html
- Streamlit fragments: https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment
