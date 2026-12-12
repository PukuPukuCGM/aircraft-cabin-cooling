# Aircraft Cabin Cooling — V4.2 Continuous Motion and Mission Scenes

Streamlit application for AME 310. Look for the **V4.2** badge next to the title to confirm the new interface is running.

## Run on your computer

Use Python 3.11 or 3.12. Extract the ZIP, open the extracted project folder, and run:

```sh
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

Keep `app.py`, `model.py`, `engine.py`, `features.py`, `scenarios.py`, `requirements.txt`, and the **entire `frontend` folder** together. Both `frontend/index.html` and `frontend/animation.js` are required. Upload the extracted contents into the existing GitHub folder containing `app.py`; do not upload the ZIP or create an extra outer folder. Include `tests`, `validation.py`, `local_server.py`, and `evidence` for a complete source submission. Skip `__pycache__`.

For an existing Streamlit Community Cloud deployment, retain the connected repository/branch and `app.py` entrypoint. Confirm the V4.2 badge after redeployment. A Discord link preview may retain an older image.

Optional local preview, using the same Python engine and frontend:

```sh
python3 local_server.py
```

This binds only to localhost, normally http://127.0.0.1:8502. It is a preview alternative; the assignment's main entrypoint remains Streamlit.

## V4.2 six-outlet cabin distribution

All six drawn ceiling outlets now have their own particle routes, downward arrows, and staggered phases. Previously, the drawing showed six branches but only the center branch had moving particles.

The diagram assumes an **equal split**: each outlet has `actual pack mass flow / 6`. The displayed per-outlet mass flows sum to the pack flow. All six use the calculated supply temperature and stop when the pack has zero flow. Header particles stop at the final outlet instead of continuing beyond it.

This is a schematic distribution assumption, not a solved duct network. It does not introduce six independently modeled cabin zones, predict local velocity, or multiply cabin cooling by six. The existing single well-mixed cabin energy balance still uses the total pack flow once. The diagram displays both total and per-outlet flow in kg/s.

## Retained V4.1 alignment correction

- Compressor particles now follow an outward clockwise spiral about the **same center used to rotate its impeller**. Turbine particles follow an inward counterclockwise spiral about its rotor center. A visible guide explains each passage; the inlet-eye and axial exhaust are projected into the front cutaway. These are teaching schematics, not computed internal streamlines.
- The exchanger's copper passage is now one connected three-pass route. Both the visible tube and its particles use the same geometry, from the inlet header to the outlet header.
- Particles have a common 36-unit spacing across connected ducts and components, avoiding doubled/clumped dots at ports.
- Outside air changes color progressively **inside the fin bank**, interpolating between its inlet and outlet temperatures. Heat-transfer marks are attached to the fins and pulse in place, replacing the floating orange marks.
- Rotor pivots, route centers and drawn guides share geometry definitions; regression checks verify the actual mounted SVG guides and pivots. The animation script URL includes a V4.2 cache marker.

## V4 visual feedback and continuous motion

- One browser-local `requestAnimationFrame` clock integrates particle distance and rotor angle. Incoming model readings update speed targets, without restarting phase. Positive speed changes ease over approximately 0.24 seconds. Simulated playback speed changes the physical mission clock; rotor speed remains an illustrative function of measured airflow, not physical RPM.
- Pause holds the drawing; resume continues from the same position. Pack trip/zero flow stops its rotors and particles. Door exchange can continue independently while the pack is isolated. Hidden/suspended tabs do not accumulate a large visual jump, and motion holds after 5 seconds without running-model updates. Reduced-motion preferences show live static readings.
- Scroll housings, inlet bells, flanges, fixed vanes, casing bolts and swept impellers replace the rectangular compressor/turbine symbols. The exchanger shows finned passages. Colored particles also cross equipment cutaways.
- Four numbered, clickable state cards have their own row, separated from machine bodies and process ducts. Leader lines identify the measurement location.
- A separate lower lane shows the **outside-air face of the same exchanger**, with ambient intake, fin bank and heated exhaust. The dashed arrow joining the two views means heat transfer only; outside air does not enter the cabin loop.

| Mission | Live visual cues |
|---|---|
| Boarding | Green boarding bridge, people entering, door angle, filling seats and boarded-passenger progress. At 600 s the door closes and the people stop. |
| Deplaning | Purple exit scene, people leaving, emptying seats and deplaned-passenger progress; door closes at 600 s. |
| Hot day | Warm backdrop, temperature-dependent heat waves, actual ambient-temperature progress, sunlight/shade cues. |
| Compressor recovery | Ground-support cart, scheduled compressor focus, measured/commanded flow gauge, onset/service/recovery phases; a trip stops the rotors. |
| Blocked exchanger | Exchanger focus, ground support, live flow gauge and service phase. Exchanger fault tint follows the disclosed training label. |
| Airflow recovery | Flow-comparison gauge, ground-support scene and disturbance/recovery phases. The gauge falls as measured flow is restricted. |
| Mystery fault | Diagnostic scene and instruments; no component highlight or hidden fault identity in the new scene. Diagnose from observable readings. |
| Energy saver | A budget symbol drains with actual cumulative energy; the phase strip reports kWh used and remaining from 7.5 kWh. |
| Cabin cooldown | Cooling arrows fade as the cabin approaches 25 °C; progress follows calculated temperature. |
| Free play | Ground-lab scene with live occupancy and all manual environment controls. |

The visuals describe the existing V3 ground-training model. These changes add no CFD, aircraft altitude effects or separate cabin temperature zones. The numerical equations and mission schedules are unchanged. Mission titles show the scheduled exercise; they are not an automatic diagnosis of an active fault.

## Retained from V3: four interactive functions

| Menu | What you can do |
|---|---|
| **Best settings** | Pause the flight deck, select a minimum supply temperature, and press **Find the best settings**. Review the candidate plot, limits, airflow, pressure ratio, power, COP and temperatures. Press **Apply recommendation** to select those MANUAL settings. |
| **Competition** | Create a fresh Boarding, Deplaning, Hot day, Energy saver or Cabin cooldown challenge. Run or step two independent aircraft together; control your aircraft's airflow, pressure ratio and pack switch while the other uses AUTO. Compare temperature, comfort, power, COP and energy. Download both complete histories. |
| **Workshop** | Select one of three compressors, three exchangers and three turbines. Preview performance, cost and mass; set budget/mass limits; install only at flight-deck time zero while paused. Selections change the actual model, limits and subsequent competition hardware. |
| **Energy flows** | Click live energy ribbons, nodes or internal-work bars. Inspect the governing formula and calculated rate. Ribbon thickness follows absolute power; negative rates reverse direction. Animation runs with the flight-deck simulation. |

Quick buttons for all four are at the top of the Flight deck. A **Pause active run** button appears in the header when the flight deck or competition is running. Only one clock runs automatically at a time. Existing controls, missions, faults, COP, thermodynamics dashboard and exports remain available.

### Optimizer meaning

This is a **current-state, minimum-power grid search**, not a full-mission energy optimizer. It tests pressure ratios 1.20–4.00 in steps of 0.05 and positive airflow commands in steps of 0.05 kg/s up to the installed compressor limit. It chooses the feasible point with lowest external shaft power. A zero-cooling-demand case also considers pack isolation at zero power.

The required cooling is:

`Qrequired = max(0, Qload + Ceff × (Tcabin - Tsetpoint) / 240 s)`.

Constraints: cooling meets that demand; positive shaft input for an active candidate; shaft power does not exceed the installed rating; compressor outlet ≤550 K; supply temperature is above the selected minimum. Default minimum is 0 °C, adjustable from −20 to 20 °C. This constraint does not calculate humidity, ice or condensation.

The search spans the full installed airflow capacity, even if the present user ceiling is lower. **Apply** explicitly changes flow, pressure ratio, pack switch and control mode. It does not silently install equipment or change passenger/weather/shade settings. Changes to flight-deck state or controls expire an unapplied recommendation. Search again after changes. Faults and service must be resolved first. The scatter plot samples the full grid for display; reported totals count every evaluated candidate.

### Competition rules and independence

Each competition starts at time zero in its selected mission using identical installed hardware, initial cabin conditions, mystery seed, shade closure and setpoint. Both receive the same passenger, door, sunlight and outside-temperature schedules. Actual door heat can differ because each cabin has its own temperature.

The player uses MANUAL airflow/pressure ratio and may isolate its pack. AUTO uses the existing healthy-pack feedforward plus temperature-feedback controller, a fixed pressure ratio of 2.00, and the full installed flow ceiling. Its controller is a transparent reference strategy, not an omniscient optimizer. Targets/shades are captured when creating the competition; later flight-deck edits do not change that competition.

Both actors advance on the same simulation clock. A winner is declared only after completion: first require ≥90% time comfortable after the scenario's grace period and zero operating-limit violations, then compare shaft energy between qualifying actors. Less than 0.001 kWh difference is a tie. Turning cooling off cannot win simply by consuming zero energy. Mission-specific pass criteria, such as the Energy saver budget, are shown separately from race qualification.

Fault scenarios are excluded from the competition so AUTO does not gain or lose an unfair maintenance/diagnosis advantage. A new competition replaces previous race results; download them first. Resetting the flight deck, changing its scenario, or installing hardware clears its associated competition. The flight-deck run and competition histories are independent. Global saved-run comparison still stores flight-deck runs; competition has its own JSON export with both full histories and logs.

### Workshop assumptions and effects

All specifications, masses and **design-credit** costs are invented teaching assumptions. No real product performance or prices are claimed.

| Part | Options and physical effects |
|---|---|
| Compressor | Standard: ηc 0.80, 3.0 kg/s, 150 kW; efficient: 0.88, 2.4 kg/s, 140 kW; high-capacity: 0.76, 4.0 kg/s, 180 kW. |
| Exchanger | Standard: nominal effectiveness ×1.00, outside flow 5.0 kg/s; compact: ×0.85, 4.0 kg/s; large: ×1.15, 6.5 kg/s. Effective effectiveness is capped at 0.98 before fault degradation. |
| Turbine | Standard: ηt 0.85, recovery 0.90; efficient: 0.92 / 0.94; lightweight: 0.78 / 0.87. |

The UI lists each part's mass and design-credit cost. These are used for the chosen design constraints; they do **not** change aircraft drag, cabin heat capacity or aircraft mass dynamics. The installer rejects over-budget/over-mass designs and changes nothing on rejection. Hardware remains fixed within a run and persists across mission resets. Installing equipment resets the active run and clears the previous competition.

The preview compares installed and proposed packs at a common 23.5 °C cabin, 30 °C outside, pressure ratio 2 and 1.5 kg/s, without faults. This is a steady snapshot, not a prediction of mission energy or a guarantee that one design is best at every load. Efficiency and recovery displays use the installed values. Warnings, limits and the optimizer use installed ratings. Existing faults degrade the selected equipment.

### Energy-flow interpretation

The top diagram uses one pack boundary:

`Wexternal + Qcool = QHX + Qrecovery_loss`.

The internal ledger separately shows `Wc`, `Wt` and `ηrecovery Wt`; these must not be added again as external inputs. `Wexternal = Wc - ηrecovery Wt`. Boundary ribbon thickness and internal bar length each scale with power magnitude, using a separate scale for each view. Negative boundary rates reverse the arrow, e.g. negative cooling means the pack heats the cabin. The residual is calculated from the Python rates. No heat/work values are inferred from graphic area.


## Previous additions and where to find them

| Feature | Where / how to use it |
|---|---|
| Thermodynamics dashboard | Open **Thermodynamics** for state properties, work/heat rates, load breakdown, stored-energy rate, COP, entropy generation, and conservation residuals. |
| Doors and sunlight | Free play has **Door opening**, **Sunlight**, and **Window shades closed** sliders. Boarding/deplaning schedule open doors for the first 600 s, then close them. Shades remain controllable in missions. |
| COP gauge | Beside external shaft power on the Flight deck. Also in Thermodynamics, Debrief, CSV/JSON, and saved-run comparison. A dash means undefined, not zero efficiency. |
| Clickable components | Click a machine on the diagram or its named button below it. The inspector shows inlet/outlet states, work or heat rate, a governing relation, and diagnostic context. |
| Cabin thermal map | Occupied seats and cabin surfaces change color with cabin temperature. Brighter seats are occupied. Every seat/surface uses the **same single calculated temperature**. |
| Equipment animation | Swept compressor/turbine blades rotate; particle color follows temperatures and motion speed follows flow. Door exchange has separate particles. Outside-air particles warm after the exchanger; heat-transfer marks move when heat is rejected. |
| Cockpit warnings | Warning/caution/advisory lights, **Acknowledge**, and optional **Sound ON/OFF**. Acknowledging does not fix a fault. A new occurrence relights; sound defaults off. |
| Mission briefing | Expand **Mission briefing / operating objectives**, or select a scenario from Missions. Begin run starts the current mission. |
| Mission debrief | Open **Debrief** anytime, or finish a scored mission. Includes comfort, energy, integrated COP, diagnosis accuracy/response, criteria, event log, and temperature/energy graphs with problem markers. |
| Guided troubleshooting | In Fault diagnosis: review flow; inspect component states and cabin loads; submit a diagnosis; isolate and request ground service. Feedback connects your selected hypothesis to measurements. |
| Four states and T–s diagram | Click a numbered state badge or select a State button in Thermodynamics. The corresponding row/point is highlighted. Ideal isentropic outlet references 2s/4s share the current actual component inlet. |

The original controls, three faults, ten scenarios, manual/AUTO operation, eight saved runs per session, comparisons and CSV/JSON exports remain available.

## Suggested demonstration

1. In Free play, use the default AUTO setpoint of 23.5 °C. Inspect the COP gauge and Thermodynamics dashboard.
2. Select MANUAL and isolate the pack. Increase sunlight; observe solar heat, positive storage rate, and cabin warming. Close the shades and compare.
3. Set outside air below cabin temperature, open the door, and inspect the **negative** door heat load. Then try hot outside air. Restart cooling as desired.
4. Load Boarding. Advance to 300 s (90 equivalent passengers), inspect the thermal map and load breakdown, then advance to 600 s and observe doors close.
5. Use a fault mission or inject a fault in Free play. Turn off training hints to conceal its name. Compare commanded/measured flow and component states; diagnose the cause.
6. After a correct diagnosis, select PACK ISOLATE, request ground service, and advance 60 s. Switch the pack on. Ground service is a teaching abstraction, not an in-flight maintenance procedure.
7. Complete the mission, inspect its debrief and event markers, then save the run. Repeat with a different control/shade strategy and compare equivalent missions.
8. Download CSV/JSON before ending the session. Optional sound requires clicking Sound ON; new unacknowledged warnings/cautions trigger a short tone. Advisories remain silent. Operating-system/browser audio settings may also mute sound.

## Physical model and default assumptions

One dry-air, well-mixed cabin and one air-cycle pack are modeled. Cabin air is recirculated through compressor → heat exchanger → turbine → cabin. A **separate exchanger cooling stream never mixes with the recirculation loop**. Door exchange is a separate, imposed equal inflow/outflow at matched pressure, representing its sensible thermal effect. It is not a pressure-driven door-flow/decompression calculation.

- Fixed volume: 300 m³; initial absolute pressure: 75 kPa.
- Fixed air inventory: `m = p0 V / (R T0)`; pressure follows `p = m R T / V`.
- Ideal-air constants: cp = 1005, cv = 718, R = 287 J/(kg K).
- Air and interior share a temperature; lumped interior capacity = 1,000,000 J/K.
- Passenger sensible heat = 80 W/equivalent person; default other load = 3 kW.
- Compressor/turbine isentropic efficiencies = 0.80 / 0.85; useful turbine work recovery = 0.90.
- Nominal exchanger cooling flow = 5 kg/s; effectiveness defaults to 0.80.
- Default sunlight = 600 W/m² and shade closure = 50%; free-play doors initially closed.
- Fully open door exchange = 0.4 kg/s in **each direction**, multiplied by fractional opening.
- Equivalent solar area = 12 m²; net glazing gain factor = 0.35; shade closure reduces this modeled gain linearly to zero.

Door-flow coefficient, equivalent glazing area/gain and efficiencies are project assumptions, not aircraft specifications. Solar heat is added directly to the lumped cabin; solar wall-storage lag is not modeled.

Workshop choices override the stated default component efficiencies, outside flow, recovery fraction and flow/power limits.

### Component and cabin equations

All temperatures inside the equations are kelvin. Heat and work quantities with a rate interpretation are watts.

```text
T2 = T1 [1 + (rp^(R/cp) - 1)/eta_c]
Qhx = eps_effective min(mdot, mdot_outside) cp (T2 - Toutside)
T3 = T2 - Qhx/(mdot cp)
T4 = T3 [1 - eta_t (1 - rp^(-R/cp))]
Wc = mdot cp (T2 - T1)
Wt = mdot cp (T3 - T4)
Wexternal = Wc - eta_recovery Wt
Qcool = mdot cp (Tcabin - T4)
Qdoor = 0.4 door_open cp (Toutside - Tcabin)
Qsun = solar_wm2 × 12 × 0.35 × (1 - shade)
Qload = passengers × 80 + Qother + Qdoor + Qsun
(m cv + Cinterior) dTcabin/dt = Qload - Qcool
```

The door contribution is signed: colder outside air removes heat; warmer air adds heat. Equal inlet/outlet exchange and recirculation preserve cabin mass. No pressure equalization is inferred from the imposed door flow.

RK4 integrates temperature and cumulative load, cooling, external work, exchanger rejection, recovery loss, turbine work, door enthalpy and solar gain. Internal steps default to at most 1 s, splitting at schedule/service boundaries. The history contains every internal step; display graphs are sampled every fifth stored row plus the final row. Event markers use recorded simulation times.

Cabin residual: `Ceff (T - Tinitial) - (Eload - Ecooling)`.
Overall residual: `Ceff (T - Tinitial) - (Eload + Eexternal - Ehx - Erecovery_loss)`.
The load integral **already includes** door and solar terms; do not add their separate integrals again.

### COP and state properties

With the installed equipment values, current cooling COP is `Qcool / Wexternal` only when both cooling and external shaft input are positive. Run COP is the ratio of integrated cooling to integrated external shaft work, not an arithmetic average of instantaneous COP. COP is dimensionless and can exceed one. The gauge rescales its range while displaying the actual value. These values exclude fan/motor electrical losses and are not whole-aircraft fuel efficiency.

Relative state properties use a common reference Tref = 273.15 K and pref = 100 kPa:

```text
h - href = cp (T - Tref)
s - sref = cp ln(T/Tref) - R ln(p/pref)
```

The T–s diagram connects the calculated four states schematically. It is not a resolved irreversible process path, and its enclosed area is not used to infer heat/work. The hollow 2s and 4s markers are ideal isentropic outlets from the same actual states 1 and 3, respectively. They do not constitute a separately solved ideal cycle. With no pack flow, all displayed pack states collapse to the cabin return state.

The compressor and turbine entropy-generation rates are `mdot (sout - sin)` for their adiabatic control volumes. Exchanger generation includes **both constant-pressure air streams**: `mdot cp ln(T3/T2) + mdot_outside cp ln(Toutside_exit/Toutside_inlet)`. Cabin/door mixing entropy and whole-system exergy are not calculated.

### AUTO and missions

AUTO uses a healthy-pack estimate of cooling per kg/s, feedforward for total heat load (including doors and sunlight), and cabin-temperature feedback with a 240 s response time. Flow is clamped between zero and the selected ceiling. The controller does not know the hidden fault. MANUAL applies the requested flow directly.

| Scenario | Schedule |
|---|---|
| Free play | Initial 28 °C; all environment inputs editable; fault injection available |
| Boarding | Initial 24 °C; equivalent passengers 0→180 linearly over 600 s, then hold; doors open until 600 s; sunlight 750 W/m² |
| Deplaning | Initial 24 °C; passengers 180→0 over 600 s, then hold; doors open until 600 s; sunlight 750 W/m² |
| Hot day | Initial 24 °C; outside air 30→40 °C over 300–600 s; sunlight 900 W/m² |
| Compressor recovery | Compressor trip at 240 s |
| Blocked exchanger | Exchanger blockage at 240 s |
| Airflow recovery | Airflow restriction at 240 s |
| Mystery fault | One repeatable seeded fault at 240 s, name concealed by default |
| Energy saver | Maintain comfort using ≤7.5 kWh in 1200 s |
| Cabin cooldown | Initial 32 °C; reach ≤25 °C by 600 s, then maintain comfort |

Unless specified otherwise, missions use 100 passengers, 30 °C outside air, 600 W/m² sunlight and closed doors. Shades remain user-controlled; default closure is 50%. All runs last up to 1200 s. Occupancy changes prescribe heat generation, not cabin air inventory.

Comfort score is 100 from 22–25 °C, falling 20 percentage points per degree outside the band and clamped to zero. It is a temperature-only teaching score, not PMV. Time comfortable uses interpolated band crossings and is separate from average comfort score. Mission grace is 120 s except cooldown (600 s).

Pass requires completion, ≥90% evaluated comfort time, zero recorded equipment/cabin-limit violations, and normalized energy residual <1e-6. Fault missions require correct diagnosis and completed service; Energy saver and cooldown add their stated targets. Free play is not scored. Debrief remains provisional until completion.

Illustrative limits: compressor outlet 550 K, external shaft power at the installed rating (default 150 kW), cabin 15–32 °C. Subfreezing supply produces a dry-air advisory but no icing calculation. A 200–360 K model-domain limit stops a run.

### Faults, warnings and guidance

Compressor trip isolates the pack and sets flow/work to zero. Exchanger blockage scales both effectiveness and outside cooling flow to 35% of nominal. Airflow restriction scales actual circulating flow to 35% of command. These imposed factors do not predict mechanical failure progression.

Warning acknowledgement preserves the active cause and records awareness. Cleared warnings rearm if they recur. Advisory messages do not sound. Sound is generated locally through Web Audio after explicit user activation; no external audio is downloaded. A generic PACK FAULT annunciation does not reveal a hidden fault's identity. Guided inspection does not itself diagnose or repair equipment. A correct diagnosis, pack isolation and 60 simulated seconds of ground service are required to clear a fault.

## Verification

```sh
python3 validation.py
node tests/frontend_unit_test.js
node tests/animation_test.js
```

The Python suite additionally checks the optimizer against an independent analytical solution, stale/apply behavior, infeasibility, all 27 hardware combinations, transactional installation, capacities, fair competition clocks/controls, zero-energy disqualification, signed energy flows and HTTP feature workflows. It also checks component/cabin analytical solutions, balances, time-step convergence, passenger ramps, all missions, faults, diagnosis/service rules, exports, actual local HTTP API, signed door exchange, solar/shade response, exact door-closing boundaries, state entropy/isentropic references, both-stream exchanger entropy generation, COP definitions, warning acknowledgement/rearming and strict JSON serialization.

The JavaScript suite executes the real frontend with DOM and Web Audio doubles. It checks controls, component inspection, T–s selection, COP/undefined display, thermal colors, mission locks/briefing, debrief event markers, comparison, optional audio/repeat suppression, optimizer search/apply/stale states, competition controls, equipment preview/budget/install and clickable energy-flow entries.

**Verification limitation:** this environment lacks Streamlit and a working Chromium executable. The Streamlit smoke test is explicitly skipped. DOM/audio tests do not establish browser layout, audible sound, SVG timing, real downloads or the actual Streamlit bridge. Full Streamlit/browser acceptance remains pending on a computer with those capabilities. Static SVG inspection is not a browser screenshot. See `evidence` for actual results.

Before presentation, launch through Streamlit and check the V4.2 badge, all menu pages, Start/Pause, COP gauge, sliders, component/state clicks, thermal colors, doors closing at 600 s, fault inspection/diagnosis/service, optional sound/acknowledge, mission completion/debrief, two saved runs and CSV/JSON downloads at your presentation window size.

## Scope and report consistency

No humidity, latent heat, condensation, icing protection, aircraft ventilation/pressure regulation, decompression, separate cabin zones, detailed wall conduction, duct pressure losses, or fan/motor electric losses are modeled. Animations are schematic, not CFD or rotor-speed predictions.

**V3 hardware choices change numerical results; V2 already introduced door/solar loads.** The earlier report and studies predate door/solar heat loads. Rerun investigations with explicitly stated door, sunlight and shade settings before claiming those numbers describe the current model. V4 preserves V3 numerical results for identical conditions. Set sunlight and door opening to zero to reproduce the earlier no-solar/no-door physical assumptions. Use standard hardware as well as zero sunlight/door opening when reproducing the earliest assumptions. The report itself is not edited in this app package.

References:
- NASA ideal-gas entropy and isentropic compression: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/isentrophic-compression/
- NASA compressor relations: https://www.grc.nasa.gov/www/k-12/airplane/compth.html
- NASA turbine relations: https://www.grc.nasa.gov/www/k-12/airplane/powtrbth.html
- ASHRAE thermodynamics and refrigeration cycles: https://handbook.ashrae.org/Handbooks/F25/SI/f25_Ch02/f25_Ch02_si.aspx
- Streamlit fragments: https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment
