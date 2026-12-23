# MediMEC V4: opt-in live SUMO predictive handover and local worker restart

**Scope:** synthetic laboratory simulation only. No medical decisions, physical traffic equipment, or public-signal interfaces. The optional V2 LED bridge remains disabled by default and unchanged.

## Source and installation

Apply this **overlay patch** to a clean copy of **MediMEC_Review_v2** with the V3 patch already installed. Apply the separate visual renderer patch before or after this overlay; V4 contains **no files under `web/`**. V4 replaces the listed Python files in the project root and `edge/`, adds `edge/live_v4.py`, `v4_experiments.py` and `tests/test_live_v4.py`. Do not copy V4 into `results/`; never edit historical manifests. Make a backup of your integrated project first. Verify `edge/recovery.py` and `edge/services.py` match V3 before applying, or review conflicts manually.

On Windows PowerShell, from your integrated project directory:

```powershell
# Extract V4 ZIP elsewhere, then copy its files at matching relative paths.
py -3.13 -m pip install -r requirements.txt
$env:SUMO_HOME = 'C:\Program Files\SUMO'  # change to installed SUMO location
py -3.13 -m unittest discover -s tests -p 'test_live_v4.py' -v
py -3.13 -m unittest discover -s tests -p 'test_recovery_v3.py' -v
# Only if SUMO/TraCI are available and historical files are accessible:
py -3.13 -m unittest discover -s tests -v
```

Versions pinned by V2 `requirements.txt`: `pyzmq==27.1.0`, `psutil==7.2.2`. SUMO with matching TraCI is supplied by the installed SUMO distribution, not by this patch. Python 3.13 is the intended Windows runtime. V4 introduces no new Python dependencies.

## Live opt-in run (local workers only)

Run a **fresh journal directory** for each command. Journals use a `{zone}` placeholder and must be different for zones 1 and 2. These commands **never update `web/data.js`**, `web/`, or old `results/`/manifests.

```powershell
$env:MEDIMEC_RECOVERY_DB = "$PWD\v4_journals_001\zone{zone}.db"
py -3.13 v4_experiments.py --seeds 42 --cases Assisted
# Restart demonstration, using ANOTHER empty journal directory:
$env:MEDIMEC_RECOVERY_DB = "$PWD\v4_journals_002\zone{zone}.db"
py -3.13 v4_experiments.py --seeds 42 --cases Assisted --restart-tick 40
```

To compare two seeds/cases, use **a new journal template for each invocation**; the runner deletes per-case journals after successful completion. If a run fails, journals are deliberately retained for diagnosis and must not be reused as a new session. Output is written to a unique `v4_results/<UTC timestamp>/` directory (or a new `--output` path), including `manifest.json` with SHA-256 hashes of the current source and SUMO network files, `summary.csv`, `telemetry.csv`, `trace.json`, and optional `analytics.csv`. The failure marker `FAILED.txt` is written if an exception occurs. Avoid claiming bit-identical runtime latency: operating-system scheduling and wall-clock metrics vary.

**Default V2 path remains unchanged:** `py -3.13 lab.py --seeds 42` uses the original reactive handover and original replay publishing behavior. Run this only when intentionally generating/updating the existing replay; V4 opt-in runner never calls `suite()` and never overwrites the visual renderer.

## Integration details

* The V3 predictor uses constant-speed ETA to the synthetic x=400 m boundary with a 12 s horizon. V4 invokes prediction on actual TraCI ambulance position and speed; no invented animation positions.
* Every accepted legacy telemetry update is preceded by a durable V3 epoch/sequence update and followed by a V3 checkpoint containing the complete synthetic legacy worker state (pending hospital alert, retry state, issued priority IDs, etc.). This enables restoration after a **local worker process** restart at the next simulation tick.
* Predictive transfer calls the existing V3 `transfer()` (snapshot -> prepare -> durable old-owner retirement acknowledgement -> commit), then restores the legacy state on zone 2. The V3 journal fences subsequent old-owner **and legacy update** messages. The old owner is not promoted again.
* V3 recovery is active only if `MEDIMEC_RECOVERY_DB` is configured and the opt-in runner is used. Existing V2 API operations, LAN endpoint options, LED files and default behavior remain available.
* `Node.zone` is explicitly initialized. The process target remains the top-level `serve` function for Windows `spawn`. `Node.close()` avoids requesting shutdown from a process already dead.
* `--restart-tick` terminates the locally managed active worker, recreates it using its stable SQLite journal, restores legacy state, and continues. Use a tick after the first telemetry checkpoint and before ambulance arrival. Remote endpoint restart is **not** automated.

## Faults, assumptions and limitations

1. **Single trusted coordinator.** No leader election, distributed lease, or quorum fencing. A second coordinator or a network partition can violate assumptions; do not deploy to a public network. A lost retirement ACK causes bounded retries then fail-closed, but manual reconciliation may be required.
2. **Crash window:** V3 update is journaled before legacy update, and the complete legacy checkpoint follows it. A crash between these writes can leave an unmatched sequence; the run stops rather than guessing/replaying. This is **not** atomic exactly-once processing.
3. **Ambiguous commit:** if V3 commit succeeds but its ACK is lost, the run stops; no automatic coordinator replay or takeover is claimed.
4. **Journal lifecycle:** zone journals are unique, single-writer, persistent SQLite files; no automatic recovery of a killed coordinator, no crash-safe cross-host distributed storage, and no authenticated multi-tenant protocol.
5. **Hospital worker:** its deduplication memory is not durable across hospital process restarts. Only active edge-worker restarts are demonstrated.
6. **Real-LAN and ESP32:** neither two-host latency, real-LAN failures, nor physical LEDs are validated by local tests. The LED fail-safe remains the unchanged V2 feature.
7. **Live SUMO verification:** requires a working SUMO binary and TraCI. Local tests exercise actual ZeroMQ worker processes and SQLite but cannot substitute for an end-to-end SUMO execution.
8. **Replay and history:** historical `results/` and `manifest.json` are untouched. New V4 experiment traces are independent and are not automatically displayed by the existing renderer.
9. **Synthetic traffic priority:** V4 retains the original SUMO traffic-light commands; no hardware output. Do not infer clinical outcomes or road safety from simulated trip time.

## Changed-file list

* `lab.py` — optional V3 live execution branch; legacy default path preserved.
* `edge/transport.py` — initialize `Node.zone`, avoid dead-worker stop timeout.
* `edge/services.py` — V3 legacy-state restore and durable fencing for legacy updates, per-zone journal path template.
* `edge/recovery.py` — validated, durable `v3_checkpoint` operation.
* `edge/live_v4.py` — predictive orchestration, transfer, local crash/restart restoration.
* `v4_experiments.py` — independent experiment CLI, outputs and source-hash provenance.
* `tests/test_live_v4.py` — real Node/ZeroMQ/SQLite deterministic tests.
* `docs/INCREMENT_V4.md` — this integration and limitation report.
* `PATCH_FILE_SHA256.txt` — integrity hashes for the above files.

## Tests actually run in build environment

Python 3.13; pyzmq 27.1.0; psutil 7.2.2. `python -m unittest discover -s tests -p test_live_v4.py -v`: **6 passed**. `python -m unittest discover -s tests -p test_recovery_v3.py -v`: **11 passed**. SUMO and TraCI are **not installed here**, so live SUMO experiments, the SUMO-dependent V2 suite, Windows-specific behavior, physical hardware and two-host network measurements were **not executed here**. The user's previously reported Windows V2 17/17 result is user-provided, not reproduced in this build.
