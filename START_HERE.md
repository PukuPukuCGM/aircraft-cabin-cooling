# Start V4.2

Extract the ZIP and open the extracted `aircraft_cabin_cooling_v4_2` folder. Run in a terminal inside it:

```sh
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

Look for **V4.2** beside the title. Keep every Python file (including `features.py`), requirements and the complete `frontend` folder together, including **animation.js**.

## Check the six cabin outlets

Press Start and look at the six dashed ceiling branches. Each has a moving particle and a downward arrow. The phases are staggered. The line below the cabin legend shows total kg/s and kg/s per outlet under an explicit equal-split assumption. Isolate the pack: all six stop. Pause holds all six; resume continues.

The numerical cabin model is unchanged: total mass flow and cooling are counted once, with one uniform cabin temperature.

## Check the retained alignment correction

Watch particles spiral around the rotor centers and follow all three exchanger passes. In the lower outside-air view, particles warm within the fins; the orange heat marks stay attached to the bank. Continuous motion, missions and all engineering tools are retained.

## Check the visual update

1. On the Flight deck, press Start. Particles and impellers move continuously between instrument updates. Pause freezes them; resume continues. In step mode, a static snapshot is intentional.
2. Select Boarding, then Deplaning. The bridge label, people direction, seat occupancy, phase and progress change. At 10:00, doors close and the people stop.
3. Try Hot day (advance to 10:00), Energy saver, Cabin cooldown and a recovery mission. Watch their different scenery and measured progress. A tripped pack has stopped impellers; the mystery scene does not reveal its fault.
4. Inspect the four state cards. None covers a component. The lower outside-air lane is a second view of the same exchanger; its dashed connector transfers heat, not cabin air.
5. If motion stays static while the clock runs, check whether the browser/OS has **Reduce motion** enabled. A delayed-model status holds the animation until readings resume.

## Try the four retained functions

1. **Best settings:** pause the Flight deck → Find best settings → review results → Apply recommendation. It applies MANUAL settings for the current conditions.
2. **Competition:** select Boarding → Create new competition → Run both aircraft. Adjust your airflow and pressure ratio. Compare comfort and energy against AUTO, then download results. The main flight-deck run stays paused.
3. **Workshop:** reset the Flight deck to time zero → choose components → check budget/mass → Install. Try the same mission with different hardware. Previewing does not install.
4. **Energy flows:** start the Flight deck → open Energy flows → click a ribbon/node/internal bar. Pause to explain the rate and governing equation.

## GitHub update

Upload the **contents** of this folder to the existing repository folder containing `app.py`, replacing old files. Include **features.py** and the complete `frontend`, `tests` and `evidence` folders. Skip caches, `.pyc` files and the ZIP itself. Avoid an extra nested project folder.

Keep the Streamlit entrypoint `app.py`. Reload after deployment and check for V4.2. This downloaded package does not itself update GitHub or the deployed app.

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
