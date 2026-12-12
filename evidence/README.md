# V3 verification evidence

- `python_tests.txt`: 64 tests discovered; **63 passed**, one real Streamlit smoke test explicitly skipped because Streamlit is not installed.
- `frontend_tests.txt`: the actual inline frontend JavaScript executed with DOM and Web Audio doubles. Covers original UI plus optimizer search/apply/stale states, race controls, hardware preview/budget/install, seven interactive energy flows, optional audio/repeat suppression.
- `javascript_syntax.txt`: Node syntax validation of the final inline script.
- `source_checks.txt`: Python source parsing and duplicate-HTML-ID check.
- `frontend_fixture.json`: real V3 default Free-play payload after 60 simulated seconds.
- `features_fixture.json`: real V3 optimizer and race payload, with a separate fresh-run workshop preview fixture for UI tests.
- `mission_feasibility.json`: all nine original scored missions pass with standard hardware/default AUTO. The file documents artificial immediate correct fault diagnosis at sampled checks; these are feasibility results, not human performance data.
- `feature_checks.json`: optimizer example, common-condition equipment reference calculations, and a completed competition demonstrating that a zero-energy player with cooling isolated does not win by energy alone.
- `file_hashes.json`: SHA-256 of packaged files, excluding itself and caches.

The suite checks the optimizer against an independent analytical solution in the linear-flow case, then checks applicability/staleness, infeasibility, installation constraints and transaction behavior, all 27 component combinations, installed ratings, actual HTTP feature routes, synchronized independent race histories, protected common conditions, winner qualification and signed pack energy balances.

Static SVG renders of the new energy-flow diagram, optimization plot and competition cabin map were inspected. They are not browser screenshots or evidence of page layout/animation. The cloud browser could not connect to the local preview; no alternate browser route was attempted after access was blocked. Local Chromium is not usable and Streamlit is absent, so full Streamlit/browser acceptance remains pending. No live browser or audible-sound acceptance pass is claimed.

Use the checklist in `START_HERE.md` on the presentation computer. Keep standard/custom hardware, door/sun/shade settings and control strategy explicit when reporting numerical results. Older report figures are not included as V3 measurements.
