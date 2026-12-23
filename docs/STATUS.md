# Tested status and limitations

## Included evidence

The supplied evidence is in results/20261221_193713_145808. It covers seeds 42, 43 and 44 with five scenarios each on a single Windows machine. The 15 headless simulations used SUMO 1.29.0, Python 3.13.14, pyzmq 27.1.0 and psutil 7.2.2. Each case has a telemetry.csv, analytics.csv and trace.json. The root summary.csv and measurements.svg summarize the full set. The manifest records software versions, file hashes, scenario parameters and seeds. The replay is seed 42.

## Observations

The following are direct outputs or arithmetic means over the three runs per case. The first four numeric columns describe simulation time or event counts. The final two columns measure the local computer's wall clock.

| Case | Journey s | Stopped s | Accepted priority requests | ACK clock s | Burst queue wait ms | Mean worker RTT ms |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 87.5 | 9.5 | 0 | 0.5 | 9.514 | 1.617 |
| Assisted | 75.0 | 0 | 2 | 0.5 | 0.0093 | 1.164 |
| FCFS load | 75.0 | 0 | 2 | 0.5 | 6.387 | 1.206 |
| Cloud outage | 75.0 | 0 | 2 | 0.5 | 0.0094 | 1.168 |
| Hospital outage | 75.0 | 0 | 2 | 48.5 | 0.0094 | 1.130 |

**Travel comparison.** Baseline and FCFS load keep the worker scheduling rule constant and change only the signal priority policy. The difference was 12.5 simulated seconds (14.3% of the baseline trip). The 9.5-second difference in stationary time excludes deceleration and acceleration. All three seeds gave identical journey times. This is a property of this corridor and traffic setup, with no evidence for a citywide effect.

**Scheduling comparison.** FCFS load and Assisted share the same signal policy and burst schedule. Each included 149 telemetry updates and 15 loaded batches per trip. Across three trips, FCFS missed 45 of 447 telemetry processing budgets. Priority missed 0 of 447. These are measured against a chosen 5 ms worker budget. Queue wait is computed on burst ticks only. The ZeroMQ round trip includes the rest of the batch. It should not be described as pure network delay.

**Handover.** In the assisted runs the mean wall-clock snapshot, prepare, retirement and commit exchange took 1.416 ms. The old worker refused a probe, and an old-epoch signal command was rejected at the controller. These checks demonstrate fencing in one coordinator with a warm target. The result does not establish interruption-free service, crash recovery or exactly-once delivery under partitions.

**Failure experiments.** The cloud experiment applies 3 simulated seconds of analytics delay and interrupts delivery from 15 s until 55 s. The peak backlog reached 22 messages. Records eligible at recovery drained. Two later messages were still awaiting their normal delay when the trip ended. Analytics CSV includes delivered records only. The hospital experiment blocked outbound attempts until 45 s. The first accepted alert arrived at 45.5 s. Its ACK was deliberately lost. The next retry at 48.5 s was deduplicated and acknowledged. One unique alert was recorded in every run.

## What was actually tested

- Fifteen SUMO trips and ten Python checks including a further live SUMO hospital-fault run. The suite verifies phase transitions, minimum durations for complete phases, real distinct edge PIDs, trace provenance, workload pairing, queue ordering, expiry, duplicate rejection, inactive and stale ownership, cloud delivery gaps, pending transfer and hospital deduplication.
- Browser playback tested in headless Microsoft Edge. The #check script exercised all five recorded scenarios, seeking, pause/restart, wide view and outage status. The follow view and overview were visually inspected. The replay is local and uses no CDN.
- The runner records actual TraCI position, heading and speed at 0.5 s intervals. Between samples the viewer interpolates the same vehicle ID. Vehicles appear and disappear according to logged membership. Signals use the last observed state without interpolation. Art, flashing emergency lights, building geometry and vehicle scale are illustrative. The lower route strip is a schematic overview.

## Boundaries and untested work

- A single ambulance and fixed corridor with civilian flows. No real sensors, patient records, real roads, dispatch, 5G, network slicing, real medical interpretation or traffic hardware. The ECG indicator is a synthetic label only. Alert ETA is the initial estimate at capture time, not a continuously refreshed patient record.
- The cloud sink is an in-memory simulated path for analytics. Hospital delivery uses a local process with software fault gates. There is no actual cloud provider, carrier outage or remote hospital. No cloud-only comparator or static edge ablation yet.
- Handover is reactive at the boundary, coordinated by the runner. No predictive copying, container migration, restart-safe idempotency, automatic crash failover, consensus, authentication or production security. The program is for isolated local simulation.
- The CPU workload is a repeatable microbenchmark. Workers make real scheduling decisions over discrete batches. No adaptive offload, hardware quotas, energy measurement, thermal tests, Kubernetes, multi-machine or Raspberry Pi benchmarking. No 30-seed statistical campaign or generalized reliability claim.
- Wall-clock timings depend on the PC and change between runs. SUMO advances by simulation steps independently of measured worker elapsed time. These trials cannot show that a faster worker reduces travel time. Recomputing the suite creates new results without changing this dated report.
- The browser replays completed runs. Live control, physical network visualization, photorealism, other browser compatibility and all display sizes have not been validated. The Windows batch launchers are convenience wrappers. The underlying Python commands and local HTML were tested separately.

