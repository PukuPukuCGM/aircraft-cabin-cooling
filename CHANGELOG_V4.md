# V4.0 visual update (history)

- Replaced main diagram SMIL particles and CSS rotor retiming with one continuous requestAnimationFrame clock, easing positive speed changes without resetting phase.
- Held motion on pause, reduced-motion preference, hidden tab or delayed running-model updates. Zero pack flow stops the pack; open-door air exchange remains independent.
- Suppressed repeated Streamlit frame-height messages when the height is unchanged.
- Added compressor/turbine scroll cutaways, blades, fixed vanes, bolts, inlet bells and flanges; added plate-fin exchanger detail and particles through the cutaways.
- Moved all four state cards into a dedicated row with leaders; enlarged the schematic and preserved narrow-screen horizontal scrolling.
- Separated the exchanger's outside-air face into a labeled intake/core/exhaust lane. Its connector transfers heat only; negative heat transfer reverses the arrow.
- Added distinct mission accents, boarding/exit bridge and travelers, live occupancy progress, temperature-driven heat/cooling cues, ground-support/service scene, measured-flow gauge and energy-budget indicator.
- Preserved the thermodynamics dashboard, COP, inspector, troubleshooting, missions/debrief, optimizer, competition, hardware workshop and energy-flow features.
- Added animation/layout/mission regression checks and local HTTP serving for the new frontend/animation.js file.

## Install

Replace the old project files with the extracted folder's contents. Upload the **whole frontend folder**, including the new **animation.js**; keep app.py as the Streamlit entrypoint. Restart/reload and confirm **V4.0** beside the title. Existing session state starts a new V4 run; download any unsaved old runs first.

The package does not update GitHub or the hosted deployment itself. Numerical equations and mission schedules match V3. Refresh report screenshots if they show the previous interface.

See CHANGELOG_V4_1.md for the current alignment correction.

## Verification

65 Python tests: 64 passed, 1 Streamlit test skipped. Frontend interaction tests and 10 deterministic animation/layout regression groups pass. Static diagrams of all ten missions were inspected. Full live Streamlit/browser motion acceptance remains pending; see evidence/README.md and START_HERE.md.
