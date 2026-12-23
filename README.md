**Review 1 release** — Start with Review.html and START_HERE.txt. The older instructions below describe the original five-case suite.

# MediMEC • Two-zone review lab

**Start here** — Extract the entire archive. Open **Open_Demo.bat** or open **web/index.html** directly in Edge or Chrome. It plays the bundled SUMO evidence offline. No installation, network, web server, Docker, admin rights or CDN is required for playback. Keep the folder together. The earlier MediMEC project is untouched.

## Demonstrate in three minutes

1. Start **Assisted**. The white ambulance drives east. The horizontal light panel above the approach is for the corridor, the vertical panel for cross traffic. Pause near 18 s and 48 s to see the edge requests, then scrub through the transition. Use Wide view to see both roads. Follow ambulance returns to the tracking view. The lower strip shows the full 750 m route.
2. At 40 s the session moves from MEC 1 to MEC 2. Pause there to see the ownership transfer and stale command rejection. The event pane scrolls. The ECG flag is synthetic input. It has no diagnostic meaning.
3. Select **Hospital outage**. Seek to 42 s. The unacknowledged alert is still pending after handover. At 45.5 s the hospital receives it and the acknowledgement is deliberately lost. At 48.5 s the retry is acknowledged. The unique receipt count stays at one.
4. Select **Cloud outage**. The analytics path has three simulated seconds of delay and is unavailable during [15,55) s. Check the growing backlog at 50 s. Local signals and the independent hospital path still work. At 55 s eligible analytics records drain.
5. Compare **Baseline** with **FCFS load** for signal priority alone. Then compare **FCFS load** with **Assisted** for queue discipline alone. All cases include the same periodic background workload. Click Experiment plots for the six measured comparisons.

The replay uses the first seed of the latest successful suite. It never invents a journey. The selected case, speed, seek, pause, replay and view controls only change how the trace is displayed. The summary below the scene describes the completed run. The sidebar displays samples at the selected time, retaining the final worker reading at arrival.

## Run the software

The existing Windows machine has Python 3.13.14, pyzmq 27.1.0, psutil 7.2.2 and Eclipse SUMO 1.29.0. Python imports TraCI from SUMO_HOME/tools. If SUMO_HOME is absent, lab.py checks C:/Program Files/SUMO. Use the Python environment with these installed packages. No downloads are performed. The CSV and chart writer uses Python's standard library.

- **Run_Experiments.bat** performs 15 headless trips, writes a new timestamped results folder, updates offline replay data and plots, then opens the replay. Allow a few minutes. If a window was already open reload it. Run one suite at a time.
- **Run_Tests.bat** verifies the latest suite and runs a fresh end-to-end hospital outage trip.
- To run from PowerShell in this folder use the commands below. The first command is a shorter five-case suite. The second recreates the full design. Each completed run replaces only the viewer's current data and chart. Earlier timestamped evidence remains available.

```powershell
python -B lab.py --seeds 42
python -B lab.py --seeds 42 43 44
python -B -m unittest discover -s tests -v
```

For the browser smoke test append #check to the local index.html URL and reload. The heading changes to “Replay checks passed” when the checks complete. Reload without the fragment to resume normal playback.

## Folder guide

| Location | Purpose |
|---|---|
| lab.py | SUMO integration, experiment runner, deterministic fault windows, controller guards and handover |
| mobility/sumo | Road network, traffic flows, six-phase program, source files and compiled network |
| edge | Two independent ZeroMQ worker processes, hospital receiver, monitoring and queue policies |
| web | Standalone illustrated replay and latest results plot |
| plots.py | Produces SVG comparisons from summary rows |
| tests | Python checks and offline browser control test |
| results | Manifest, summary, plots, telemetry, vehicle traces and event records |
| docs/REVIEW.md | Nine rubric sections, methods, evidence and references |
| docs/STATUS.md | Bundled results, interpretation and limitations |

Use only the synthetic lab. No real patient data, roadside devices, remote commands or clinical decisions are supported.


## v2 private-LAN / optional LED increment

See **docs/DEPLOYMENT_V2.md** for two-host endpoint configuration, health checks, startup/shutdown, isolated ESP32 wiring and mock testing. See **docs/CHANGELOG_V2.md** for changed files, observed tests and remaining limitations. LED mode is disabled by default. The original ZIP remains untouched.
