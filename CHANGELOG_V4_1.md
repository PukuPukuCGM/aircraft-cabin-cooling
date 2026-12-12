# V4.1 — Component airflow alignment (history)

This patch addresses the V4 screenshots showing particles crossing component faces, ignoring exchanger tubing and bunching at outside-air ports.

1. Added shared rotor-center geometry and outward/inward spiral guides, winding in the same direction as the corresponding rotor. The axial inlet/exhaust are projected into the cutaway view; internal flow is illustrative, not CFD.
2. Replaced the exchanger decoration/straight particle route with a single rounded three-pass tube connected to its actual drawn ports. The tube, inner passage and particles share the same route definition.
3. Applied common particle spacing and cumulative distance offsets at connected ports.
4. Interpolated particle temperature through each component and the outside fin bank. Outside inlet particles retain inlet color until the fin bank.
5. Replaced floating orange heat marks with fixed fin-mounted arrows whose opacity pulses. Pause/zero-flow behavior is retained.
6. Added geometry, winding, port continuity, spacing, temperature-transition and actual SVG pivot/guide regressions; added an animation script cache marker.

The Python numerical model, hardware, mission schedules, optimizer and competition rules are unchanged. Only version metadata changes in engine.py; local_server.py serves the versioned asset URL.

Replace the old project contents, including the whole frontend folder, then restart Streamlit and confirm **V4.1**. Run `python3 -m streamlit run app.py` from this extracted folder. This package does not update your GitHub repository or hosted app automatically.

Automated checks and static SVG inspection pass. A live Streamlit/browser acceptance pass remains pending in this build environment.
