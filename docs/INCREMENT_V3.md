# MediMEC V3 — opt-in predictive handover and durable worker recovery

## Scope and assumptions

**Laboratory-only.** All telemetry, coordinates, and events are synthetic. No real traffic controllers, GPIO actuation, clinical decisions, or medical devices. The existing V2 experiment path, historical results, manifests, web/ files, LAN safeguards, and LED code are untouched. This is a **separate opt-in protocol**, not an automatic replacement of the V2 SUMO handover. The separate visual patch can remain integrated.

A **single trusted coordinator** calls `transfer()`; zone 1 and zone 2 each have their own durable SQLite file on persistent local disk. There is no distributed consensus, quorum, clock synchronization, failover election, or guarantee of progress during permanent network partition. To prevent split-brain, an unacknowledged source retirement stops promotion. Operator reconciliation is needed after an ambiguous commit or uncertain remote process state. No automatic promotion after source crash without confirmed fencing. This design prioritizes safety over availability.

Prediction uses constant synthetic speed and a fixed boundary, not an ML predictor or measured vehicle ETA. `predict_crossing(x,speed,boundary,horizon)` returns an ETA only within the configured horizon. A predicted crossing triggers *preparation/transfer* in the optional demo, not signal changes. Duplicate, out-of-order and skipped sequence numbers are rejected. Worker SQLite writes commit synchronously before ACK; process restart reloads state from the same file. Recovery is bounded by the coordinator's `max_attempts` (default 3), **not** by a verified wall-clock SLA: existing Node socket timeout is 4 seconds per attempt, and there is no exponential backoff. Multiple concurrent coordinators, storage loss, corruption, host failover, and Byzantine faults are unsupported.

## Changed files (complete replacement files)

- `edge/services.py`: optional V3 protocol dispatch and durable journal initialization; legacy operations unchanged.
- `edge/recovery.py`: deterministic crossing predictor, SQLite journal, versioned session protocol, strict sequence validation, durable retirement and bounded transfer retries.
- `edge/recovery_demo.py`: optional synthetic end-to-end handover exercise against V2 `Node` endpoints.
- `tests/test_recovery_v3.py`: deterministic tests for prediction, fencing, duplicate/out-of-order/gaps, restart, bounded retry and ambiguous retirement.
- `docs/INCREMENT_V3.md`: these instructions, limitations, test evidence.
- `PATCH_FILE_SHA256.txt`: integrity hashes for patch files.

**No files under `web/`, `results/`, `led/`, or historical manifest files are included or modified.** Apply the patch to your CURRENT working V2 tree, including any separate visual changes. Never replace the entire tree with the older V2 archive.

## Integration steps (Windows PowerShell)

1. Back up the current working project. Extract this patch to a separate temporary directory.
2. Copy `edge/services.py`, `edge/recovery.py`, `edge/recovery_demo.py`, `tests/test_recovery_v3.py`, and `docs/INCREMENT_V3.md` into the corresponding locations in the **current** project. Do not copy any `web` or `results` files.
3. From the project root, run `py -3.13 -m pip install -r requirements.txt` (V2 pins `pyzmq==27.1.0`, `psutil==7.2.2`). Python stdlib SQLite is used; no new dependency.
4. Run `py -3.13 -m unittest tests.test_recovery_v3 -v` and then `py -3.13 -m unittest discover -s tests -p "test_*.py" -v` with SUMO/TraCI installed for full regression.
5. To opt in, create separate **persistent** folders on each worker host and configure **different** journal paths on each host. Do not use a shared journal file. Set `MEDIMEC_RECOVERY_DB` only on the worker processes, **before startup**. With no variable set, the V3 operations are disabled and V2 behavior remains unchanged.

### Two private hosts (PowerShell; replace example private IPs)

Host A (zone 1):

```powershell
$env:MEDIMEC_SHUTDOWN_TOKEN='choose-a-private-lab-token'
$env:MEDIMEC_RECOVERY_DB='C:\medimec-state\zone1.sqlite3'
py -3.13 -m edge.services --zone 1 --bind 192.168.10.11 --port 5601
```

Host B (zone 2):

```powershell
$env:MEDIMEC_SHUTDOWN_TOKEN='choose-a-private-lab-token'
$env:MEDIMEC_RECOVERY_DB='C:\medimec-state\zone2.sqlite3'
py -3.13 -m edge.services --zone 2 --bind 192.168.10.12 --port 5602
```

**Create the `C:\medimec-state` directory first on each host.** Both host addresses must be assigned private interface addresses; wildcard/public binding is rejected by existing V2 safeguards. Use a private isolated LAN and host firewall rules restricting peers. The V2 ZeroMQ transport is not encrypted or authenticated for ordinary requests; use only an isolated trusted lab LAN, not the internet. Each worker is a foreground process; restart the same command after an intentional crash, with the same journal path.

Coordinator (third process, or a trusted host on the private LAN):

```powershell
$env:MEDIMEC_ZONE1_ENDPOINT='tcp://192.168.10.11:5601'
$env:MEDIMEC_ZONE2_ENDPOINT='tcp://192.168.10.12:5602'
py -3.13 -m edge.health --zones 1 2 --require-remote
py -3.13 -m edge.recovery_demo --session lab-demo-001 --x 320 --speed 10 --boundary 400 --horizon 12
```

Use a **new session ID** for every fresh demo. Reusing an existing journal/session is intentionally rejected or idempotent and cannot reset old state. To inspect the durable state without mutation, use `Node(1).ask('v3_status',session='lab-demo-001')` and the equivalent zone 2 call. To stop a worker gracefully, on its host use Ctrl+C, or from the authorized operator process use `py -3.13 -m edge.admin --endpoint tcp://192.168.10.11:5601` with `MEDIMEC_SHUTDOWN_TOKEN` set; repeat for zone 2. An intentional crash can be simulated by terminating the worker process, then restarting it with the **same journal path**. The journal file must not be deleted. Never use this workflow to command physical signals.

### Recovery / failure demonstration

- Normal: start both hosts, run the demo, inspect both `v3_status` responses: zone 1 `retired`, zone 2 `active`.
- Restart: after completion, stop and restart zone 2 with the same DB, inspect `v3_status` and confirm checkpoint retained. Send `v3_update` with next sequence and epoch 2; an epoch 1 update must be rejected.
- Failure: stop zone 1 **before** running a new session; `transfer` cannot confirm source retirement and must not activate zone 2. Restart zone 1, inspect state, then retry the explicit operation with appropriate session/sequence after checking status. The example demo is not an automated reconciliation engine.
- Network timeout: use a private-lab firewall interruption; verify that the target remains `ready` rather than `active` if retirement was not acknowledged. A lost **commit** ACK may leave target active; inspect both journals before retrying or continuing. Do not infer success from a timeout.

## Tests run in this environment

- `python -m unittest tests/test_recovery_v3.py -v`: **11 tests passed**, 0.114 s (local deterministic SQLite/mocks).
- `python -m unittest discover -s tests -p 'test_*.py' -v`: **19 discovered; 18 passed, 1 import error**, 0.786 s. The error was `ModuleNotFoundError: No module named 'traci'` importing the existing `test_review.py`; the original SUMO-dependent regression was **not** executed here.
- User-reported Windows V2 baseline: **17 local tests passed** after adjusting process target/environment; this is user-provided context, not independently remeasured here.
- Actual private two-host LAN performance, host crash timing, physical ESP32, and LED behavior were **not tested** in this environment. No measured LAN latency or recovery SLA is claimed.

## Remaining work

Coordinator-side persistent recovery/reconciliation after a crash, secure authenticated transport, lease/consensus fencing under network partitions, automatic predictive integration with the live SUMO tick loop, end-to-end failure-injection experiments, synchronized visual replay validation, and complete nine-section review evidence. The V3 module is an independently reviewable proof of the state-transfer/restart mechanism, **not** a production HA or safe road-control system.
