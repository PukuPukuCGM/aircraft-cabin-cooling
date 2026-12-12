# Start V3.0

Extract the ZIP and open the extracted `aircraft_cabin_cooling_v3` folder. Run in a terminal inside it:

```sh
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

Look for **V3.0** beside the title. Keep every Python file (including the new `features.py`), requirements and the complete `frontend` folder together.

## Try the four new features

1. **Best settings:** pause the Flight deck → Find best settings → review results → Apply recommendation. It applies MANUAL settings for the current conditions.
2. **Competition:** select Boarding → Create new competition → Run both aircraft. Adjust your airflow and pressure ratio. Compare comfort and energy against AUTO, then download results. The main flight-deck run stays paused.
3. **Workshop:** reset the Flight deck to time zero → choose components → check budget/mass → Install. Try the same mission with different hardware. Previewing does not install.
4. **Energy flows:** start the Flight deck → open Energy flows → click a ribbon/node/internal bar. Pause to explain the rate and governing equation.

## GitHub update

Upload the **contents** of this folder to the existing repository folder containing `app.py`, replacing old files. Include **features.py** and the complete `frontend`, `tests` and `evidence` folders. Skip caches, `.pyc` files and the ZIP itself. Avoid an extra nested project folder.

Keep the Streamlit entrypoint `app.py`. Reload after deployment and check for V3.0. This downloaded package does not itself update GitHub or the deployed app.

## Final check before presenting

- Launch through Streamlit; check all menus and responsive layout at your presentation window size.
- Verify Flight-deck Start/Pause/Step and header Pause active run.
- Search/apply an optimum; change a control and verify an unapplied result expires.
- Create/run/pause/step a competition; adjust player controls; complete it and download both histories.
- Preview/install hardware at time zero; verify the installed flow limit and performance change. Try a budget too small to install.
- Click energy ribbons, nodes and ledger entries; verify animation pauses and negative rates reverse direction.
- Check existing component/state inspection, COP, doors/shades, fault diagnosis/service, debrief, two saved runs and CSV/JSON downloads.
- Test optional warning sound with your actual browser/OS settings.

Automated numerical, HTTP and frontend logic tests pass. Live Streamlit/browser acceptance remains pending because Streamlit and a working browser are unavailable in the build environment. Static SVG inspection cannot establish animation or page layout.

The README explains the physics, optimizer scope, competition rules and teaching component specifications. Refresh report experiments and screenshots to match the version and installed hardware you submit.
