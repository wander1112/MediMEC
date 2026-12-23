# MediMEC v2 — two-host private-LAN and optional LED tabletop increment

**Scope and safety.** Synthetic simulation only. No medical decisions, patient inputs, live traffic control, or roadside interfaces. The ZeroMQ protocol has **no encryption or authentication** for normal requests: use an isolated, trusted private laboratory LAN with host firewalls. Do not port-forward or expose services to the internet, production networks or physical controllers. A shutdown token guards the administrative stop command only; it does **not** secure the rest of the protocol. For hostile networks, add authenticated/encrypted transport before use.

## Dependencies and supported environments

- Python 3.13 (source project reports Windows Python 3.13.14); `pyzmq==27.1.0`, `psutil==7.2.2` from `requirements.txt`.
- SUMO 1.29.0 and its Python TraCI tools are required for **live** `lab.py` and original full review tests. Offline `web/index.html`, worker health tests, and LED mock do not need SUMO.
- No Docker, extra Python packages, ESP32 firmware libraries, or internet services required. ESP32 physical demo is **optional** and requires MicroPython already installed on the board; this ZIP does not install firmware.
- Use `python -m pip install -r requirements.txt` only if dependencies are missing; installations may require network access. On Windows set `SUMO_HOME` to your installed SUMO folder before running `lab.py`.

## Network diagram / explicit endpoint plan

```
Windows main laptop (SUMO + lab.py)
   | isolated router/switch, no public forwarding
   +---- Host A 192.168.50.11 : 5551  zone 1 worker
   |                         : 5550  zone 0 hospital worker
   +---- Host B 192.168.50.12 : 5552  zone 2 worker
   +---- OPTIONAL ESP32 on private Wi-Fi -> HTTP LED bridge (host A :8765)
```

Replace example IPs with **actual** static/private interface addresses. Both edge workers and hospital are separate processes, with zone 0 on Host A. Host firewalls should permit TCP 5550/5551/5552 **only from the main laptop**. Host A LED port 8765, when enabled, should be reachable only by main laptop and optional ESP32. The client uses explicit `MEDIMEC_ZONE{0,1,2}_ENDPOINT`; any unset zone falls back to a local subprocess. A local process is not proof of a two-host run.

### Start (PowerShell, each host)

Copy the whole folder to both hosts, or at minimum `edge/` and `requirements.txt`. Run from the project root using the same Python version and dependencies.

Host A, in **two separate PowerShell terminals**:

```powershell
$env:MEDIMEC_SHUTDOWN_TOKEN = 'replace-with-long-random-lab-token'
python -m edge.services --zone 0 --bind 192.168.50.11 --port 5550
```

```powershell
$env:MEDIMEC_SHUTDOWN_TOKEN = 'replace-with-long-random-lab-token'
python -m edge.services --zone 1 --bind 192.168.50.11 --port 5551
```

Host B:

```powershell
$env:MEDIMEC_SHUTDOWN_TOKEN = 'replace-with-long-random-lab-token'
python -m edge.services --zone 2 --bind 192.168.50.12 --port 5552
```

On the **main laptop**, from the project root:

```powershell
$env:MEDIMEC_ZONE0_ENDPOINT = 'tcp://192.168.50.11:5550'
$env:MEDIMEC_ZONE1_ENDPOINT = 'tcp://192.168.50.11:5551'
$env:MEDIMEC_ZONE2_ENDPOINT = 'tcp://192.168.50.12:5552'
python -m edge.health --require-remote
python -B lab.py --seeds 42
```

Run `python -B -m unittest discover -s tests -v` on a machine with SUMO and the original bundled result artifacts. The remote worker state persists across experiments; **restart all three workers between suites or runs** because the original zone 1 `start` operation requires an empty session. The `lab.py --seeds 42` five-scenario suite cannot yet reuse the same remote workers without explicit reset/restart. For a single remote scenario, call `run_case('Assisted',42)` from a Python interpreter with SUMO configured, then restart the workers. This is an explicit current limitation, not a claim of successful end-to-end LAN experiments.

### Health and shutdown

`python -m edge.health --require-remote` checks each configured endpoint and verifies returned zone identity. The command returns nonzero on a failed check. Worker `health` is read-only and reports PID and stage. Health is **not** proof of an entire functioning SUMO run or correct network latency.

Stop a worker by Ctrl+C in its terminal, or from the operator machine:

```powershell
$env:MEDIMEC_SHUTDOWN_TOKEN = 'replace-with-long-random-lab-token'
python -m edge.admin --endpoint tcp://192.168.50.11:5550
```

Repeat for each endpoint. `Node.close()` deliberately **does not stop** remotely managed workers. The original local-child behavior remains unchanged. After abrupt termination, state is lost; durable crash recovery is not implemented.

## Optional LED tabletop demonstrator (disabled by default)

**Purpose:** two *isolated* miniature red/yellow/green LED groups showing the first lamp of each SUMO junction's recorded simulated light state. This is a visual prop only, not a traffic-signal control device. The ESP32 reads the bridge state; it never receives direct commands to operate actual signals. The bridge starts only with `MEDIMEC_LED_ENABLED=1`; otherwise publishing is a no-op. LED output fails to **both red** when stale, unreachable, invalid, or Wi-Fi disconnected. Note that this is a conservative **display fallback**, not a certified road-safe traffic policy.

### Hardware wiring

ESP32 3.3 V GPIO outputs only; **never** attach to traffic control hardware or mains. For each LED: ESP32 GPIO -> **220 Ω resistor** -> LED anode (+, long leg); LED cathode (-, short leg) -> ESP32 GND. Six LEDs total, six resistors, one ESP32, breadboard, jumper wires, USB power. Junction 1: red GPIO16, yellow GPIO17, green GPIO18. Junction 2: red GPIO19, yellow GPIO21, green GPIO22. Verify GPIO availability on your exact board and avoid driving LEDs beyond board pin current ratings. **Do not** connect LEDs directly without current limiting.

### Mock/bridge first (no hardware)

On an isolated private host (example Host A), start bridge:

```powershell
$env:MEDIMEC_LED_ENABLED = '1'
$env:MEDIMEC_LED_TOKEN = 'replace-with-16-plus-random-characters'
python -m led.bridge --bind 192.168.50.11 --port 8765
```

On the laptop, enable **only for this test**:

```powershell
$env:MEDIMEC_LED_ENABLED = '1'
$env:MEDIMEC_LED_TOKEN = 'replace-with-16-plus-random-characters'
$env:MEDIMEC_LED_URL = 'http://192.168.50.11:8765'
python -B lab.py --seeds 42
```

From a browser on the private LAN open `http://192.168.50.11:8765/state` to inspect JSON `colors` and `fresh`. Without updates for 2 seconds, `fresh=false` and both colors become red. The main simulation sends states opportunistically with a 350 ms timeout; bridge failures do not stop the SUMO run. This interface is not suitable for security-sensitive or real-world traffic use. The bridge has a write token, but the read endpoint is not authenticated; isolate it on the LAN.

### ESP32 (optional, unverified physical setup)

If a compatible ESP32 already has MicroPython, copy `led/esp32_micropython.py` to its `main.py` after editing `WIFI_SSID`, `WIFI_PASSWORD`, and `BRIDGE_IP`. Ensure ESP32 and bridge share the private Wi-Fi. The script defaults to both red, polls `/state` every ~0.2 seconds and reverts to both red after a communication error. On unplugging the USB power the LEDs go dark; do not treat this as a certified fail-safe system. **No actual ESP32 board or real LAN was tested in this environment.**

## Known limitations and next work

- No cross-process authentication for ZeroMQ updates; private LAN only.
- No remote worker reset/session lifecycle for repeated scenarios; restart workers before each run. No remote hospital UI.
- Reactive snapshot/prepare/retire/commit handover exists, but not predictive handover, persistent state, lease/fencing across crashes, or durable retry queues.
- No tested two-host measurements, hardware LED validation, time synchronization or LAN failure benchmarks.
- Existing 2-D replay is not a realistic synchronized vehicle visualization; full traffic diversity/experiments, uncertainty estimates and complete nine-section review materials remain outstanding.
