# Aircraft Cabin Cooling Project

A simple Streamlit application for AME 310. Cabin air circulates through a compressor, heat exchanger and expansion turbine. Users adjust the cooling equipment to balance heat from passengers.

## Run the app

Install Python 3.11 or 3.12. Open a terminal inside this extracted folder:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On macOS/Linux, use `python3` if `python` is unavailable. Streamlit opens the app in your browser. Internet is needed to install the packages the first time.

## Files

- `app.py`: plain interface, cabin cross-section, basic airflow animation, controls, missions and comparison.
- `model.py`: component equations, cabin energy balance and numerical solver.
- `validation.py`: independent numerical checks and mission feasibility checks.
- `validation_results.csv`: results from running those checks.
- `requirements.txt`: required packages.

No custom theme, logo, external images, advanced settings, extra testing framework or Plotly dependency is needed.

## Controls and starting values

| Item | Value or adjustable range |
|---|---|
| Passenger count | 100 initially; adjustable 0–180 |
| Passenger sensible heat | Fixed at 80 W/person |
| Other heat load | Fixed at 3 kW |
| Recirculating airflow | 1.5 initially; adjustable 0–3 kg/s |
| Compressor pressure ratio | 3 initially; adjustable 1.2–6 |
| Heat-exchanger effectiveness | 0.80 initially; adjustable 0.60–0.95 |
| Outside cooling-air temperature | 30 °C initially; adjustable −20 to 45 °C |
| Initial cabin temperature | 28 °C free play; 24 °C missions |
| Initial cabin pressure / volume | 75 kPa absolute / 300 m³ |
| Interior heat capacity | 1,000,000 J/K |
| Compressor / turbine efficiency | 0.80 / 0.85 |
| Turbine shaft recovery efficiency | 0.90 |
| Separate outside cooling-air flow | 5 kg/s |

These are educational assumptions, not operating specifications for a particular aircraft.

## Minimum required features

1. **Menu:** Instructions, Free play, Mission, Compare cases.
2. **Operation:** equipment on/off, airflow, pressure ratio, passenger count, outside temperature and heat-exchanger effectiveness.
3. **Time controls:** Start, Pause, Step 5 s, Advance 60 s and Reset. Automatic playback advances 10 simulated seconds per refresh (roughly twice per real second), not real-time aircraft operation.
4. **Visualization:** front-view cabin cross-section with six example seats, live temperature, passenger count, heat load, supply temperature and airflow. Supply and return arrows animate during playback and stop when paused or airflow is zero. Red arrows indicate passenger heat. The seats are illustrative; cabin air has one uniform temperature, with no computed spatial airflow or temperature distribution. Also includes the recirculating-air system diagram, cabin temperature graph, and expandable component conditions, pressure, mass and heat/work graphs. Separate outside air removes heat without mixing.
5. **Missions:** disturbances at 5 minutes change passenger count, outside temperature or heat-exchanger effectiveness. Environmental settings are fixed by the mission; control airflow, pressure ratio and on/off.
6. **Comparison:** save two paused runs and compare their results and graphs. Download the combined CSV before closing the browser; session data is temporary.
7. **Feedback:** comfort time, energy consumption, equipment limits and mass/energy conservation checks.

Missions last 20 simulated minutes. Pass by keeping the cabin between 22 and 25 °C for at least 95% of evaluated time after a 2-minute grace period, with no illustrative equipment/safety-limit violations anywhere in the sampled run and relative energy error below 10⁻⁶. Lower energy is better among passing runs. Comfort and violation durations are approximations based on 5-second samples.

Warning limits are assumed: 550 K compressor discharge, 150 kW external shaft power and 15–32 °C cabin. Below-freezing supply produces a warning; icing is not simulated. Stop and reset if cabin temperature leaves the 200–360 K model domain.

## Equations and assumptions

All calculation temperatures are kelvin. Dry-air constants: cp = 1005 J/(kg K), R = 287 J/(kg K), cv = cp − R. Let a = R/cp.

- Cabin air mass: m = p0 V / (R T0).
- Cabin pressure: p = m R T / V. Both cabin mass and volume are fixed; pressure varies.
- Compressor: T2 = T1[1 + (rp^a − 1)/ηc].
- Compressor power: Wc = mass_flow × cp × (T2 − T1).
- Heat exchanger: Qhx = ε × min(mass_flow, outside_flow) × cp × (T2 − Toutside).
- Heat-exchanger outlet: T3 = T2 − Qhx / (mass_flow × cp).
- Turbine: T4 = T3[1 − ηt(1 − rp^(−a))].
- Turbine power: Wt = mass_flow × cp × (T3 − T4).
- Cooling: Qcool = mass_flow × cp × (Tcabin − T4).
- External shaft power: Wexternal = Wc − ηrecovery × Wt.
- Shaft recovery loss: Qloss = (1 − ηrecovery) × Wt, dissipated outside.
- Cabin energy balance: (m cv + Cinterior) dT/dt = N × 80 + 3000 − Qcool.

Heat/work symbols above denote rates in watts. cp is used for flowing-air enthalpy; cv is used for stored energy in the rigid cabin air. The turbine returns air to cabin pressure. Heat-exchanger and duct pressure losses are neglected. When flow is zero or the system is off, pack heat and power rates are zero.

Cabin air and interior share one uniform temperature. Pack states are quasi-steady with negligible air inventory relative to the cabin. There is no ventilation, humidity, condensation, pressure control, detailed wall heat transfer, fan power or temperature-dependent specific heat. Other heat is prescribed at 3 kW. This is a simplified recirculating air-cycle model, not a representation of a specific aircraft installation.

## Validation

Run:

```sh
python validation.py
```

SciPy RK45 integrates temperature and cumulative energy with relative tolerance 10⁻⁸ and maximum internal step 2 s. Mission discontinuities are split at exactly 300 s. User inputs are held constant during each advancement interval.

Cabin residual = stored-energy change − (integrated cabin heat load − integrated cooling).

Overall residual = stored-energy change − (integrated load + external shaft work − HX heat − recovery loss).

The relative error uses the largest of stored-energy change, integrated load, integrated cooling and 1 J. Mass accumulation is zero by the sealed-loop assumption, and the validation script reconstructs mass independently from the computed pressure and temperature.

The included script checks ideal component temperatures, pack energy conservation, pack-off heating, the analytical active-pack cabin response, integrated energy balances, mass consistency, solver convergence, zero airflow and feasibility of all three missions. A reference controller is used only to verify feasibility; it is not an app feature or one of the five investigation studies.

**Verification status:** all 13 numerical/mission checks passed locally. The Python files compile. Actual Streamlit operation remains unverified here because Streamlit is not installed and package downloads are blocked. Run the app after installation and check all menu pages, automatic Start/Pause timing, animation, input changes, CSV downloads, saved-case comparison and mission completion. Do not treat numerical tests as browser testing.

The cabin cross-section's SVG structure and display values were checked for running, paused, zero-flow, no-passenger and heating conditions. Its browser rendering and Streamlit integration still need a local check.

## Remaining submission work

This package covers checklist Steps 2–6. You still need five investigation studies with discussion, the MLA report, complete code PDF, accessible repository/code link, PowerPoint and actual app screenshots/mission recordings.
