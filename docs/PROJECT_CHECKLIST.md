# MediMEC project checklist
Updated 21 December 2026. Reference: MediMEC Final Project Specification and Implementation Plan, especially sections 7 and 8. This is a working inventory, not a claim of clinical or road readiness.

Status: [x] observed locally; [~] partial or needs further verification; [ ] not yet demonstrated.

## Current prototype and evidence
- [x] Two-junction SUMO corridor with ambulance and civilian traffic; recorded TraCI movement and offline replay.
- [~] Replay uses recorded positions but is illustrated 2-D; realistic cars and ambulance remain outstanding.
- [x] Two distinct local edge processes, ZeroMQ messages, synthetic telemetry and a hospital receiver.
- [~] Signal priority, simulated phase transitions and recovery are tested; no connection to real traffic signals.
- [~] Synthetic alert, acknowledgment, retry and deduplication are tested locally; remote hospital operation and live dashboard freshness need verification.
- [~] Reactive handover, checkpoint and stale-owner rejection are tested locally; predictive handover and crash recovery are not established.
- [x] FCFS and priority queues, background workload and local resource measurements are included.
- [x] Five preliminary scenarios across seeds 42, 43 and 44 ran locally. Evidence: MediMEC_Review/MediMEC_Review/results/20261221_194529_666736.
- [x] After that suite, 10 Python tests passed on this laptop in 2.283 s, including a live SUMO hospital-outage case.
- [~] Preliminary trip times were 87.5 s baseline vs 75.0 s assisted, in simulated time for this corridor and all three seeds. These are not city-wide or clinical results.

## Remaining software and evidence
- [ ] Audit the plan and nine rubric sections against code, logs, citations and presentation; correct gaps.

## Physical setup (user assembles later; plan sections 7.1-7.2)
- [ ] Main laptop; two Raspberry Pi 4/5 boards or Linux laptops with at least 2-4 GB RAM each; Pi power supplies and microSD cards if using Pis.
- [ ] Private router or switch and 2-3 network cables. Set up a private lab LAN; do not connect the prototype to real traffic controllers.
- [ ] Optional LED junction model: two ESP32 boards, two each red/yellow/green LEDs, six 220-ohm resistors, two breadboards, jumpers and USB cables.
- [ ] Install, configure and test on two separate edge hosts; measure LAN behavior and synchronize clocks before reporting one-way latency.
- [~] If hardware is unavailable, the plan permits two local containers initially. Existing tests use local processes, not two hosts or a measured LAN.
- [ ] ECG sensor is not required for Review 1; the current waveform is synthetic, not a medical device.

## Remaining implementation and verification
- [ ] Containerization, endpoints and health checks; reproducible two-host deployment instructions.
- [ ] Hardware prototype code and safe isolated LED interface; bench-test after assembly.
- [ ] Predictive handover, crash recovery and remaining full-course features; test separately from this reactive prototype.
- [ ] Repeat experiments under varied traffic, load and impairments; report distributions, uncertainty, simulation vs wall time, and provenance.
- [ ] Validate the hospital alert and dashboard on a separate host, including acknowledgement, retry, deduplication and freshness.
- [ ] Improve visual fidelity and synchronized motion; the current replay is illustrated 2-D, not the realistic presentation requested.
- [ ] Complete slides, demo script, literature mapping, failure analysis and nine-section evidence; distinguish proposed from observed features.
- [ ] Run end-to-end tests on the assembled private testbed. This simulation is not clinical or real-road validation.

## Result assessment
The local suite and tests support preliminary prototype results on this laptop. They do not establish statistical significance, correctness under all failures, real-world benefit, clinical safety, full specification coverage or two-host performance. Identical trip outcomes across three seeds warrant investigation of traffic variation and a larger controlled study.
## v2 addendum (new version; 21 December 2026)
- [x] Explicit private-IP standalone workers, remote endpoints, health CLI, admin stop, mock LED bridge and automated loopback tests implemented; see `DEPLOYMENT_V2.md`.
- [~] Two-host *configuration* implemented; real two-host deployment, repeated remote experiment lifecycle and LAN measurements **not yet verified**.
- [~] Optional ESP32 LED MicroPython sketch provided; simulated bridge tests passed, physical hardware **not tested**. Disabled by default; stale/unreachable display goes both red.
- [ ] Predictive handover, durable crash recovery, improved visuals, full experimental study and review deliverables remain outstanding.
