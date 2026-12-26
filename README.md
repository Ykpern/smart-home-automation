# Smart Home Automation Simulator

[![Tests](https://github.com/Ykpern/smart-home-automation/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/smart-home-automation/actions/workflows/tests.yml)

Smart-home rules often depend on how long a device was on, not just its last state. This local event-replay model records both transitions and runtime.

## How it works

The home controller updates simulated device states from motion and temperature events. The audit independently accumulates durations for the light and heater, records state transitions and applies assumed wattage values to estimate kWh.

### Device event runtime and energy

Motion and temperature events update separate device states; the simulated duration is accumulated for each active state.

```mermaid
flowchart TD
    A["Initial light and heater off"] --> B["Next named sensor event"]
    B --> C{"Event kind"}
    C -->|Motion| D["Set light from Boolean value"]
    C -->|Temperature| E{"Below heating threshold?"}
    E -->|Yes| F["Activate heater"]
    E -->|No| G{"Above clearance threshold?"}
    G -->|Yes| H["Deactivate heater"]
    G -->|No| I["Preserve heater state"]
    D --> J["Compare before and after states"]
    F --> J
    H --> J
    I --> J
    J --> K["Add duration for active devices"]
    K --> L{"Events remain?"}
    L -->|Yes| B
    L -->|No| M["Multiply runtime by illustrative device watts"]
    M --> N["Runtime, transitions and estimated energy"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/smart-home-automation.git
cd smart-home-automation
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`events` lists event name, value and duration in seconds for the synthetic replay.

| Field | Shape in the fixture |
| --- | --- |
| `events` | array (3 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "events": [
    {
      "name": "motion",
      "value": true,
      "duration": 10
    },
    {
      "name": "temperature",
      "value": 15,
      "duration": 5
    },
    {
      "name": "motion",
      "value": false,
      "duration": 5
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `active_seconds` | Core device activity durations | `{"light": 15, "heat": 10}` |
| `engineering_analysis.runtime_seconds` | Independent device runtime | `{"light": 15, "heater": 10}` |
| `engineering_analysis.estimated_energy_kwh` | Energy based on configured illustrative wattages | `{"light": 5e-05, "heater": 0.00277778}` |

The `engineering_analysis` section comes from `runtime_audit.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Extend a motion event or change a temperature from below to above its demo threshold and compare runtime.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`home_controller.py`](home_controller.py) | Apply automation state rules. |
| [`automation_replay.py`](automation_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`runtime_audit.py`](runtime_audit.py) | Accumulate runtime and energy. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `runtime_audit.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_runtime_audit.py`](test_runtime_audit.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['runtime_seconds']['light'], 15)
self.assertEqual(report['runtime_seconds']['heater'], 10)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_home_controller.py
python test_automation_replay.py
python test_server.py
python test_runtime_audit.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

No real IoT platform or power control is connected; heater and light wattage are illustrative assumptions.
