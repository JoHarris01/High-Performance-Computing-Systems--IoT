# Hardware Layer (Edge Sensing & Zigbee Nodes)
**Lead:** Johanna Harris

## Hardware & Grove Pin Mapping (Digi XBee 3 SMT Grove Dev Board)

| **Node 1 (Router)** | **BMP280 (temperature) Sensor** | `I2C(1)` (`DIO1` SCL / `DIO11` SDA) | `0x76` | Samples ambient/surface temperature (`°C`) | 
| **Node 2 (Router)** | **ADXL345 Accelerometer Sensor** | `I2C(1)` (`DIO1` SCL / `DIO11` SDA) | `0x53` | Measures 3-axis tilt and vibration (`g`) | 
| **Node 3 (Router)** | **INA219 Power/Current Sensor** | `I2C(1)` (`DIO1` SCL / `DIO11` SDA) | `0x40` | Measures bus voltage (`V`) and shunt current (`mA`) | 
| **Gateway (Coordinator)** | **XBee 3 Coordinator** | USB Serial (`115200` baud) | N/A | Receives wireless Zigbee CSV packets and streams to host PC |

## Files
* `temp_sensor.py` — Node 1 MicroPython firmware (`main.py`) polling BMP280 (`NODE1,TEMP,<val>`)
* `accel_sensor.py` — Node 2 MicroPython firmware (`main.py`) polling ADXL345 (`NODE2,ACCEL,<x>,<y>,<z>`)
* `current_sensor.py` — Node 3 MicroPython firmware (`main.py`) polling INA219 (`NODE3,POWER,<v>,<ma>`)
* `coordinator.py` — Coordinator MicroPython firmware (`main.py`) forwarding received Zigbee frames over USB serial
