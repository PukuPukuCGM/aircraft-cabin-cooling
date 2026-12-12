# V4.2 — Animate all six cabin outlets

The V4.1 drawing contained six supply branches, but its route table animated only the middle branch.

- Replaced the single drop route with six routes generated from shared outlet coordinates.
- Added downward arrows and staggered phases so every drawn outlet visibly supplies the cabin.
- Assigned each outlet one-sixth of total actual pack flow. The UI displays the equal-split assumption, total mass flow and per-outlet mass flow in kg/s.
- Applied the calculated supply temperature to all six branches and stopped all branch motion at zero pack flow.
- Ended header particles at the final outlet, with no moving particles beyond the last branch.
- Added unit checks for six routes, equal split conservation, staggered particles, common supply temperature, real mounted SVG paths, low positive flow, and zero-flow stop.

The Python physical equations and mission schedules are unchanged. Equal split is a schematic assumption; no duct-network pressure balance, CFD or separate cabin zones are claimed. Cabin energy uses total pack flow once.

Run from this folder with `python3 -m streamlit run app.py` and confirm V4.2. Replace the complete frontend folder when updating an existing copy. The animation script includes a V4.2 cache marker.

Automated checks and static SVG review pass. Full live Streamlit/browser verification remains pending in the build environment.
