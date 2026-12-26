# Smart Home Automation Simulator

Smart-home rules often depend on how long a device was on, not just its last state. This local event-replay model records both transitions and runtime.

[![Tests](https://github.com/Ykpern/smart-home-automation/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/smart-home-automation/actions/workflows/tests.yml)

## Update state before integrating an event interval

The home controller updates simulated device states from motion and temperature events. The audit independently accumulates durations for the light and heater, records state transitions and applies assumed wattage values to estimate kWh.

An event can change one virtual device while another remains active. Runtime accounting must accumulate each ongoing state over the duration; the demo does not connect to actuators.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`home_controller.py`](home_controller.py) | Apply automation state rules | `Home` |
| [`automation_replay.py`](automation_replay.py) | Device activity report (scenario orchestration) | `base_run`, `run` |
| [`runtime_audit.py`](runtime_audit.py) | Accumulate runtime and energy | `analyze` |

## Motion, temperature and elapsed time

Motion remains active during a temperature event, then switches off. The simulation records 15 seconds of light runtime and 10 seconds of heating runtime. Energy is estimated from assumed wattage rather than measured.

`events` lists event name, value and duration in seconds for the synthetic replay.

Input from [`examples/scenario.json`](examples/scenario.json):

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

| Measurement | Result | Report field |
| --- | --- | --- |
| Core device activity durations | `{"light": 15, "heat": 10}` | `active_seconds` |
| Independent device runtime | `{"light": 15, "heater": 10}` | `engineering_analysis.runtime_seconds` |
| Energy based on configured illustrative wattages | `{"light": 5e-05, "heater": 0.00277778}` | `engineering_analysis.estimated_energy_kwh` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/smart-home-automation.git
cd smart-home-automation
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Extend a motion event or change a temperature from below to above its demo threshold and compare runtime.

## Model assumptions and limits

No real IoT platform or power control is connected; heater and light wattage are illustrative assumptions.

## Algorithm verification

[`test_runtime_audit.py`](test_runtime_audit.py) checks the sample invariants, including:

```python
self.assertEqual(report['runtime_seconds']['light'], 15)
self.assertEqual(report['runtime_seconds']['heater'], 10)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_home_controller.py
python test_automation_replay.py
python test_server.py
python test_runtime_audit.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
