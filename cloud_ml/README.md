# HPC Server Monitoring — Cloud & Alert System

**Lead:** Kian Hidalgo

## 1. Overview

The cloud subsystem of the HPC Server Heat Monitoring and Warning System is responsible for receiving, validating, processing, and uploading sensor telemetry to ThingSpeak.

The system monitors three primary conditions:
- Server temperature
- Power supply stability and consumption
- Cooling fan vibration

Configurable threshold-based rules detect abnormal operating conditions and generate warnings. The system also monitors sensor availability and handles temporary cloud communication failures.

The backend supports both simulation mode and live sensor input through a TCP interface.

<br>

## 2. System Architecture

### Planned Physical Architecture

```mermaid
flowchart TD
    A[Node 1: Temperature] --> D[Zigbee Coordinator]
    B[Node 2: Power] --> D
    C[Node 3: Vibration] --> D
    D --> E[Network Interface]
    E --> F[Live TCP Receiver]
    G[Simulation Dataset] --> H[Python Gateway]
    F --> H
    H --> I[Validation and Warning Detection]
    I --> J[Thread-Safe Sensor State]
    J --> K[Cloud Upload Worker]
    K --> L[ThingSpeak Cloud]
    L --> M[Dashboard and Warning Indicators]
```

The Python gateway and ThingSpeak integration have been implemented and tested using synthetic sensor data.

Physical sensor and Zigbee network integration remain pending.

### Processing Workflow

1. Receive individual sensor readings.
2. Validate incoming telemetry.
3. Evaluate individual sensor warning conditions.
4. Assemble complete measurement snapshots when all sensors are available and fresh.
5. Calculate power consumption from voltage and current.
6. Update the shared sensor state.
7. Upload measurements, warnings, and sensor health information to ThingSpeak.
8. Display results through the ThingSpeak dashboard.

Sensor processing and cloud communication operate independently so that cloud requests do not block incoming sensor processing.

<br>

## 3. Features

| Monitoring | Warning Detection | Reliability |
| --- | --- | --- |
| Temperature monitoring | High temperature detection | Input validation |
| Voltage monitoring | Voltage instability detection | Missing sensor detection |
| Current monitoring | Excessive vibration detection | Sensor freshness tracking |
| Power consumption calculation | Simultaneous warning detection | Stale measurement prevention |
| Vibration monitoring | Configurable warning thresholds | Automatic sensor recovery |
| Remote dashboard visualization | Independent warnings during sensor failure | Warning preservation and cloud retries |
| Simulation and live input | Historical warning summaries | Independent processing and graceful shutdown |

<br>

## 4. Project Structure

| File | Description |
| --- | --- |
| `gateway.py` | Main application entry point and sensor processing. |
| `alert_system.py` | Configurable threshold-based warning detection. |
| `data_validator.py` | Validation of individual readings and complete samples. |
| `sensor_input.py` | Simulation dataset loading and timed input generation. |
| `live_input.py` | TCP receiver and JSON message parsing. |
| `live_assembler.py` | Live sensor aggregation and freshness tracking. |
| `sensor_state.py` | Thread-safe measurement, health, and warning state. |
| `cloud_worker.py` | Independent cloud upload processing and retries. |
| `thingspeak_client.py` | ThingSpeak REST API communication and data retrieval. |
| `test_data.json` | Synthetic monitoring and warning scenarios. |
| `requirements.txt` | Python dependencies. |
| `.env.example` | Environment configuration template. |
| `README.md` | Project documentation and setup instructions. |

<br>

## 5. Installation and Configuration

### Prerequisites

- Python 3
- Git
- Internet access
- ThingSpeak account and configured channel

The backend was developed and tested using Python 3.13.1 on macOS.

### Environment Setup

From the repository root:

```bash
cd cloud_ml
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

For Windows PowerShell, activate the virtual environment using:

```powershell
.venv\Scripts\Activate.ps1
```

### Environment Variables

Create a local `.env` file from the provided template:

```bash
cp .env.example .env
```

Open `.env` and enter the appropriate ThingSpeak channel ID and API keys.

| Variable | Default | Description |
| --- | --- | --- |
| `THINGSPEAK_CHANNEL_ID` | Required | ThingSpeak channel identifier. |
| `THINGSPEAK_WRITE_API_KEY` | Required | API key for uploading data. |
| `THINGSPEAK_READ_API_KEY` | Required | API key for retrieving data. |
| `THINGSPEAK_UPDATE_INTERVAL` | 20 | Cloud upload interval in seconds. |
| `TEMP_WARNING_C` | 40.0 | Temperature warning threshold. |
| `VOLTAGE_MIN_V` | 4.75 | Minimum acceptable voltage. |
| `VOLTAGE_MAX_V` | 5.25 | Maximum acceptable voltage. |
| `VIBRATION_WARNING_G` | 0.30 | Vibration warning threshold. |
| `DATA_STALE_SECONDS` | 60 | Cloud entry freshness threshold. |
| `SENSOR_SAMPLE_INTERVAL` | 1.0 | Simulation sampling interval in seconds. |
| `SENSOR_STALE_SECONDS` | 10.0 | Individual sensor expiration threshold. |
| `LIVE_HOST` | 127.0.0.1 | TCP receiver listening address. |
| `LIVE_PORT` | 5000 | TCP receiver listening port. |

**Important:** The `.env` file contains private credentials and must not be committed to Git.

The warning thresholds are prototype configuration values and are not validated HPC hardware safety limits.

<br>

## 6. Running the Gateway

### Simulation Mode

Simulation mode uses the synthetic dataset provided in `test_data.json`.

```bash
python gateway.py --mode simulation
```

Simulation mode is also the default:

```bash
python gateway.py
```

The dataset contains eight scenarios:

1. Normal operation.
2. Continued normal operation.
3. Rising temperature.
4. Overheating.
5. Voltage instability.
6. Excessive vibration.
7. Multiple simultaneous warnings.
8. Recovery to normal operation.

Simulation mode does not require physical sensors or a Zigbee network.

Actual ThingSpeak uploads still require valid credentials and internet access.

### Live Mode

Start the live gateway using:

```bash
python gateway.py --mode live
```

By default, the gateway listens for incoming TCP connections at:

```text
127.0.0.1:5000
```

The gateway waits for valid sensor readings and automatically begins assembling complete measurement snapshots when all three sensors are available and fresh.

Press `Ctrl+C` to stop monitoring gracefully.

<br>

## 7. Live Sensor Interface

The live gateway accepts individual JSON objects transmitted through a TCP connection.

Each JSON object must end with a newline character (`\n`).

### Node 1 — Temperature

```json
{
    "node_id": "Node_1",
    "temp_c": 28.5
}
```

### Node 2 — Power

```json
{
    "node_id": "Node_2",
    "voltage_v": 5.01,
    "current_ma": 320
}
```

Power is calculated by the gateway:

```text
Power (mW) = Voltage (V) × Current (mA)
```

### Node 3 — Vibration

```json
{
    "node_id": "Node_3",
    "vibration_g": 0.05
}
```

### XBee Coordinator USB Bridge

Plug the coordinator into the laptop over USB and run the live gateway.
In a second terminal, activate the same Python environment and run these
commands from `cloud_ml` after installing the requirements:

```sh
python -m serial.tools.list_ports
python serial_bridge.py /dev/cu.usbserial-XXXX
```

Replace the example port with the coordinator's port. The bridge reads at
115200 baud and forwards readings to `127.0.0.1:5000`. If the gateway uses
a different address or port, pass `--host` and `--port`.

Keep the accelerometer still until the bridge reports that it captured its
baseline. The bridge uses the first valid acceleration reading as the
reference and reports the magnitude of the change from it in g. Restart the
bridge with the sensor still if its resting orientation changes.

### Example TCP Sender

With the live gateway running in another terminal:

```python
import json
import socket

readings = [
    {"node_id": "Node_1", "temp_c": 28.5},
    {
        "node_id": "Node_2",
        "voltage_v": 5.01,
        "current_ma": 320
    },
    {"node_id": "Node_3", "vibration_g": 0.05}
]

with socket.create_connection(
    ("127.0.0.1", 5000)
) as connection:
    for reading in readings:
        message = json.dumps(reading) + "\n"
        connection.sendall(message.encode("utf-8"))
```

This example sends one reading from each sensor.

For continuous monitoring, the networking component must continue transmitting fresh readings from all available sensors.

The final physical network interface must be coordinated with the networking subsystem.

<br>

## 8. ThingSpeak Configuration

The ThingSpeak channel uses eight fields.

| Field | Name | Unit |
| --- | --- | --- |
| Field 1 | Temperature | °C |
| Field 2 | Voltage | V |
| Field 3 | Current | mA |
| Field 4 | Power | mW |
| Field 5 | Vibration | g |
| Field 6 | Temperature Alert | 0 or 1 |
| Field 7 | Power Alert | 0 or 1 |
| Field 8 | Vibration Alert | 0 or 1 |

Warning field values:

- `0`: No active warning.
- `1`: Active warning.

During degraded sensor operation, numerical fields are omitted rather than populated with outdated measurements or artificial zero values.

The ThingSpeak status field provides additional information about the data source, warning conditions, sensor health, and previously unreported warnings.

### Warning Thresholds

| Condition | Warning Rule |
| --- | --- |
| High temperature | Temperature ≥ 40.0 °C |
| Voltage instability | Voltage &lt; 4.75 V or voltage &gt; 5.25 V |
| Excessive vibration | Vibration ≥ 0.30 g |

Thresholds can be modified through the environment configuration.

The power warning currently evaluates voltage stability. Current and calculated power are monitored but do not have independent warning thresholds.

### Dashboard

The configured ThingSpeak dashboard includes:

- Temperature chart.
- Voltage chart.
- Current chart.
- Power consumption chart.
- Vibration chart.
- Three warning history charts.
- Three warning lamp indicators.
- Channel status messages.

The dashboard provides remote monitoring of measurements and warning conditions.

### Cloud Data Retrieval

Retrieve the latest ten channel entries:

```bash
python -c "from thingspeak_client import read_data; print(read_data(10))"
```

Retrieve the latest entry and its freshness status:

```bash
python -c "from thingspeak_client import get_latest_reading; print(get_latest_reading())"
```

<br>

## 9. Sensor Health and Reliability

### Sensor Health States

The gateway continuously monitors sensor availability and freshness. A sensor becomes stale when its latest accepted reading exceeds the configured freshness threshold of 10 seconds.

| State | Description |
| --- | --- |
| **WAITING** | One or more sensors have not provided an initial reading. |
| **READY** | All required sensors are available and fresh. |
| **DEGRADED** | One or more previously available sensors have expired. |

### Status Examples

| Condition | ThingSpeak Status |
| --- | --- |
| Normal operation | `LIVE \| NORMAL: All readings within limits` |
| Active warning | `LIVE \| WARNING: High temperature` |
| Missing sensor | `LIVE \| WAITING \| Missing: Node_2` |
| Partial sensor failure | `LIVE \| DEGRADED \| Stale: Node_2` |
| Warning during sensor failure | `LIVE \| DEGRADED \| Stale: Node_2 \| Unreported warnings: High temperature` |
| Recovery with historical warning | `LIVE \| NORMAL: All readings within limits \| Unreported warnings: High temperature` |

Simulation-generated records use the `SIMULATED` prefix, while records received through the TCP interface use the `LIVE` prefix. Live-mode records may originate from synthetic or physical sensors.

### Reliability Mechanisms

| Mechanism | Description |
| --- | --- |
| Independent processing | Sensor processing continues independently of cloud communication. |
| Rate limiting | Cloud upload attempts are separated by a minimum of 20 seconds. |
| Warning preservation | Warnings detected between uploads are retained until successfully communicated. |
| Cloud failure recovery | Failed uploads are retried while sensor processing continues. |
| Stale measurement protection | Missing or stale sensors result in status-only uploads rather than outdated numerical measurements. |
| Independent warning detection | Available sensors continue generating warnings even when other sensors are unavailable. |
| Automatic recovery | Complete measurement uploads resume when all required sensors become fresh again. |
| Graceful shutdown | The gateway closes network connections and allows a final pending upload attempt when necessary. |

<br>

## 10. Testing and Experimental Results

The backend was evaluated using synthetic sensor readings, actual ThingSpeak API communication, and controlled mocked cloud failures.

### End-to-End Integration

Final integration tests conducted on November 29, 2026.

| Metric | Simulation Mode | Live Mode |
| --- | ---: | ---: |
| Individual sensor readings processed | 24 | 720 |
| Complete measurement snapshots | 8 | 612 |
| Rejected inputs | 0 | 0 |
| Successful cloud uploads | 2 | 17 |
| Failed cloud uploads | 0 | 0 |
| Pending warnings at shutdown | 0 | 0 |
| Cloud upload success rate | 100% | 100% |

Live-mode testing used synthetic sensor readings transmitted through the actual TCP receiver. Complete measurement snapshots are assembled from the latest fresh reading available from each sensor.

### Verified Monitoring Scenarios

| Monitoring | Sensor Reliability | Cloud Reliability |
| --- | --- | --- |
| Normal operation | Missing sensors | Successful cloud uploads |
| Overheating | Partial sensor failure | Successful data retrieval |
| Voltage instability | Complete sensor expiration | Failed upload recovery |
| Excessive vibration | Stale measurement prevention | Warning preservation |
| Multiple simultaneous warnings | Independent warning detection | Upload rate limiting |
| Recovery to normal operation | Automatic sensor recovery | Graceful shutdown |

All listed scenarios passed under controlled test conditions.

### Failure and Recovery Testing

| Test | Result |
| --- | --- |
| Invalid sensor messages | 7/7 correctly rejected |
| Subsequent valid readings | 3/3 accepted |
| Consecutive simulated cloud failures | 2 |
| Successful recovery uploads | 1 |
| Cloud retry intervals | 20.08 s and 20.06 s |
| Warning retention during outage | Passed |
| Stale measurement prevention | Passed |
| Warning acknowledgment after recovery | Passed |

These results demonstrate successful operation under the controlled test conditions. They do not establish production-level reliability or physical hardware accuracy.

<br>

## 11. Limitations and Future Work

### Current Limitations

- The 20-second cloud upload interval limits remote warning responsiveness.
- Intermediate numerical measurements are not individually preserved in the cloud.
- Outstanding warnings are stored in memory and may be lost if the gateway terminates before successful delivery.
- Historical warning summaries preserve warning types but not exact event timestamps, durations, or peak values.
- Native ThingSpeak warning lamps may retain previous values during degraded sensor operation.
- Sensor freshness is based on gateway receipt time.
- The TCP interface is intended for trusted local communication and does not implement authentication or encryption.
- Warning thresholds have not been validated against physical HPC hardware.
- Physical sensor calibration and Zigbee integration remain unverified.

### Future Work

- Integrate the physical Zigbee sensor network.
- Confirm the final telemetry format with the networking subsystem.
- Validate measurements using physical sensors.
- Evaluate appropriate hardware-specific warning thresholds.
- Integrate physical LED warning indicators if feasible.
- Evaluate ThingSpeak TalkBack for closed-loop actuation.
- Improve dashboard freshness and sensor health visibility.
- Evaluate persistent offline warning storage.
- Evaluate a custom dashboard if additional visualization flexibility is required.
