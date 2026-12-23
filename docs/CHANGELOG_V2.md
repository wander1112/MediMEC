# v2 incremental change and verification status

Original ZIP `MediMEC_Review(1).zip` is unchanged. This archive is a separately named copy `MediMEC_Review_v2` containing the original source, results and replay assets plus the following modifications.

## Changed existing files

- `edge/transport.py`: configurable `MEDIMEC_ZONE{n}_ENDPOINT` remote ZeroMQ connection, local-child fallback, bounded send/receive timeouts, REQ socket reset after errors, health method, remote-safe close.
- `edge/services.py`: read-only health operation, explicit private-IP bind/port CLI, shutdown token for standalone workers; original local-process startup remains supported.
- `lab.py`: opt-in synthetic SUMO signal-state publication to isolated LED bridge.

## Added files

- `edge/health.py`, `edge/admin.py`: CLI health and token-gated explicit worker shutdown.
- `led/__init__.py`, `led/bridge.py`, `led/publisher.py`, `led/esp32_micropython.py`: opt-in mock/bridge and optional board firmware.
- `tests/test_increment.py`: endpoint, auth, stale-owner, mock LED, invalid payload, fail-safe, timeout tests.
- `docs/DEPLOYMENT_V2.md`: architecture, endpoints, instructions, dependency versions, wiring, boundaries and limitations.
- `docs/CHANGELOG_V2.md`: this report.

## Verification

Executed in this container with Python 3.13, pyzmq 27.1.0, psutil 7.2.2:

`python -m unittest discover -s tests -p test_increment.py -v`: **7 tests passed**. Tests use loopback processes and a loopback HTTP server, not a physical ESP32 or separate LAN hosts.

Original `python -m unittest discover -s tests -p 'test_*.py' -q`: **could not complete** because `lab.py` imports SUMO TraCI and this container does not have `traci`. Original project reports prior local SUMO test success, but this is **not** a new verification result. No original result files or generated experiment figures were changed.

## Source audit / behavior

Original code already rejects stale epoch/session in worker updates, checks `seq` monotonicity, transfers `pending` and retry state through snapshot, deduplicates hospital alerts by ID, and models dropped acknowledgements. These paths are covered by existing tests, but real LAN crash/reconnect behavior remains untested. The new increment preserves those paths. Discovered limitation: remote workers retain session state after a run and cannot execute a full multi-case suite without restart/reset. This is documented rather than silently altering experimental semantics.
