# MediMEC • Review evidence map

23CSE362 Edge Computing, Team 3, Amrita Vishwa Vidyapeetham, Coimbatore. Mentor Dr. Govindarajan J.

Mouliiswar S (CB.SC.U4CSE24028), Shiva Shanmugan S S (CB.SC.U4CSE24049), Santhosh V (CB.SC.U4CSE24047) and Sathan R K (CB.SC.U4CSE24545).

## 1. Problem and objectives

An ambulance may wait at traffic lights while the receiving hospital lacks advance information. A change in network attachment alone does not convey outstanding application requests. Edge services also share processors with background work. We ask whether the two-zone design can handle signal requests locally, preserve an unacknowledged event across a host change and reduce queue delays during contention. We measure the cost of transfer and the limits of the demonstration.

## 2. Literature survey and gap

The table connects the project references to concrete choices. The contribution for this review is an integrated test of traffic, alert delivery and worker load in one small corridor. Originality and field benefit remain open.

| Source | Design implication and remaining question |
|---|---|
| [ETSI GS MEC 003](https://www.etsi.org/deliver/etsi_gs/MEC/001_099/003/04.01.01_60/gs_mec003v040101p.pdf) and [MEC 021](https://www.etsi.org/deliver/etsi_gs/MEC/001_099/021/) | Host and mobility roles inform deployment. Application state and authority still require explicit transfer. |
| [Nezami et al., SMOTEC](https://arxiv.org/abs/2307.11181) | Adopts SUMO, agents and ZeroMQ. Their workload concerns placement and traffic monitoring. We add priority requests and pending pre-alert handover on a smaller local setup. |
| [Avan et al., 2023](https://doi.org/10.3390/electronics12122599) and [Patsias et al., 2023](https://doi.org/10.3390/fi15080254) | Scheduling and host selection are distinct. We measure two dispatch policies and constrain ownership by zone. |
| [Bhaskaran and Muthuraman, 2025](https://doi.org/10.32604/cmc.2025.062657) and Etemadi et al., Computer Communications 161 (2020), pp. 109–131, section 4.3 | Provisioning needs monitoring and feedback. This prototype instruments per-host execution and deliberately holds capacity fixed. |
| [Rasouli, Klein and Elmroth](https://doi.org/10.1145/3762181) | Reliability under mobility matters alongside latency. We check failed delivery and stale commands explicitly. |
| Khaleel, Simulation Modelling Practice and Theory 154, article 103385, section 5 | Queue state and task urgency motivate measuring wait separately from compute. Blockchain is outside scope. |
| [Zhang et al., EaaS](https://arxiv.org/abs/2209.06613) | Cross-host collaboration motivates checkpoint exchange. Distributed resource elasticity remains future work. |
| [Gaebel et al.](https://doi.org/10.1515/cdbme-2020-3003) and USDOT FHWA-JPO-05-010 | Prehospital transfer and preemption motivate the two application services. Measure receipt and vehicle delay without inferring clinical outcomes. |

## 3. Services and metrics

| Level | Definition | Saved evidence |
|---|---|---|
| Application | Arrival clock at hospital and stopped time below 0.1 m/s, accumulated at 0.5 s per tick | summary.csv trip_s and stopped_s |
| Signal | ETA to junction centre in metres divided by current speed. Undefined after passing or at near-zero speed. Count accepted distinct requests. | telemetry.csv eta, j1, j2 and decision |
| Hospital | Number of distinct accepted IDs and simulation time of confirmed acknowledgement | trace.json events and summary.csv ack_s |
| Mobility | Wall time for snapshot, prepare, retirement and commit. Separate from observed service outage duration. | transfer_ms, ownership events |
| Compute | Queue time from start of batch until telemetry starts, service duration, late completions over the 5 ms budget | queue_ms, service_ms, late and depth |
| System | Loopback request to reply wall time, process CPU percentage, resident memory in MiB and pending analytics count | rtt_ms, cpu, ram, cloud_pending |

The trip clock starts at zero. ACK time is absolute simulation time. Subtract 0.5 s for elapsed delay from initial alert generation. A signal approval does not itself establish a successful green arrival. Use the recorded position and signal phase to inspect crossings.

## 4. Architecture analysis and selection

Cloud-only processing puts backhaul in the control path. A fixed edge simplifies state handling but cannot demonstrate service mobility. A fog hierarchy supports additional tiers but adds deployment complexity. We chose ETSI-inspired zone hosts with a small application-level coordinator, preserving the option of direct cooperation later. SMOTEC is the testbed reference. The coordinator samples SUMO and mediates peer transfers. Host deployment is static. The application owner changes. No ETSI API conformance is claimed.

## 5. Development, deployment and maintenance

Run with the included launchers. The runner starts headless SUMO through TraCI, two Python edge workers and one hospital receiver. No listeners are intended for external clients. Preserve logs with each seed and check the manifest before comparing versions. Run tests after changing a route, phase or policy. Keep free disk space for traces and archive earlier results before deleting local data. A failed run should be repeated after the dependency or process error is resolved. Only completed runs generate summaries.

Later deployment would package the Python services as separate Docker images with health checks, restart policies, state volumes and resource limits. K3s could label workers by zone and place replicas. Physical LAN deployment requires explicit authentication, durable checkpointing, bounded retry, monitoring and clock synchronization. No container or physical deployment is needed for this build.

## 6. Resource management

Each worker polls its own CPU and resident memory. Every tenth tick it receives six synthetic background jobs followed by one telemetry job. Each background job sums squares of 30,000 integers. FCFS preserves submission order. Priority sorts ready jobs by criticality then deadline. The emergency job has a 5 ms test budget, versus 500 ms for background. The latter is a sorting parameter. No clinical deadlines are implied. There is one critical job per batch, so the benefit of ordering multiple equal-class deadlines is covered by a unit test only.

The worker completes the entire batch before replying. Critical processing can finish earlier while the caller still waits for background work. Inspect RTT separately. No OS-level preemption is claimed. A running job completes before the next job starts. CPU samples at short intervals can be zero or noisy.

| Resource | Implemented or measured | Proposed expansion |
|---|---|---|
| Compute and memory | Local workers, bounded batch size, RSS and CPU samples | Reserve worker capacity and cap background load after profiling |
| Storage | In-memory checkpoint, dedup IDs and per-run disk logs | Durable bounded outbox, rotated logs and restart recovery |
| Network | Loopback TCP, separate simulated delay and fault gates | Measure actual link utilization and reserve bandwidth for essential messages |
| Placement | MEC 1 below 400 m, MEC 2 after commit, zone-restricted decisions | Rank eligible hosts by queue, network and execution estimates. Exclude wrong owners. |

A MAPE-K extension would monitor host capacity and network health, analyze slack, plan permitted offload or admission changes, execute and retain recent estimates. Current dispatch uses configured priorities. Full adaptive provisioning remains a design proposal.

For sizing, a hypothetical 100-byte sample at the current two updates/s is 200 B/s before framing. Actual JSON has variable length. A future raw ECG stream with 12 leads, 500 samples/s and 16 bits/sample would need 96 kbps before overhead. This build sends a synthetic flag only.

## 7. Experimental testbed

```mermaid
flowchart TD
    S["SUMO vehicles and signal program"] <-->|TraCI| R["Python runner and signal guard"]
    R <-->|ZeroMQ TCP| A["MEC 1 process"]
    R <-->|ZeroMQ TCP| B["MEC 2 process"]
    R <-->|Alert and ACK via ZeroMQ| H["Hospital receiver"]
    R --> C["Delayed analytics queue"]
    R --> L["CSV and JSON traces"]
    L --> W["Offline browser replay and charts"]
```

The single Windows laptop is the physical testbed. All processes run on that machine. One SUMO route extends from 0 to 750 m with junctions at 300 and 600 m. Cross traffic enters from the north and eastbound civilians follow the ambulance. The zone boundary at 400 m is a model assumption. Amber lasts 3 s and all-red lasts 1 s in the programmed transitions. Controller validation includes owner, zone, session, ID and expiry. Only green duration can change. The crossing green cannot be shortened below eight simulated seconds. A finite extension ends through SUMO's normal phase program. Rejected requests do not override transitions.

## 8. Prototype and experimentation

Use the README demonstration and STATUS results. Show the frame trace, timestamps and the two worker PIDs. Show a pending alert in the snapshot, the retirement of the old worker, commit of epoch 2, an induced stale command and its rejection. Review the paired metric plots alongside raw CSVs. Tests check actual SUMO traces, signal transitions, checkpoint state and repeat delivery. Repeat using Run_Experiments.bat.

## 9. Failure analysis

| Failure | Impact and behavior | Verification |
|---|---|---|
| Lost hospital link or ACK | Retain same ID, retry every three simulated seconds, transfer pending state and deduplicate at receiver | Hospital outage trace |
| Disconnected analytics | Delay and buffer records separately. Local decisions continue. | Cloud outage analytics.csv and trace |
| Stale owner or duplicate ID | Retire old worker and fence at simulated controller. No repeated priority action. | Ownership and duplicate events |
| Expired or invalid request | Reject, retain normal program | Guard tests |
| CPU contention | Compare local processing deadlines and queue delays | FCFS load vs Assisted |
| Worker crash, inter-host partition or interrupted commit | Run can abort. No automatic failover. Future work needs persistent authority, timeout and recovery. | Analysis only |
| Stale GPS, conflicting emergency vehicles or invalid sensor | ETA can be wrong. Future work needs freshness limits, conflict arbitration and validation. | Analysis only |

Raw event records and receipts are synthetic. The prototype has no physical signal output or clinical inference.

