import argparse
import json
import math
import socket

import serial


class SerialTelemetry:
    def __init__(self):
        self._accel_baseline = None

    def parse_line(self, line):
        #skip the coordinator startup banner and blank lines
        line = line.decode("utf-8").strip()
        if not line or line == "Coordinator listening for sensor nodes...":
            return None

        parts = line.split(",")
        if len(parts) < 3:
            raise ValueError("Incomplete sensor reading")

        node, sensor, *measurements = parts

        values = [float(value) for value in measurements]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Non-finite sensor measurement")

        #map hardware IDs to the gateway's sensor roles
        if (node, sensor) == ("NODE1", "TEMP") and len(values) == 1:
            return {"node_id": "Node_1", "temp_c": values[0]}

        if (node, sensor) == ("NODE3", "POWER") and len(values) == 2:
            return {
                "node_id": "Node_2",
                "voltage_v": values[0],
                "current_ma": values[1]
            }

        if (node, sensor) == ("NODE2", "ACCEL") and len(values) == 3:
            #capture the first valid reading while the board is still
            if self._accel_baseline is None:
                self._accel_baseline = values
                print("Stationary acceleration baseline captured.")

            vibration = math.dist(values, self._accel_baseline)
            if not math.isfinite(vibration):
                raise ValueError("Non-finite vibration measurement")

            return {"node_id": "Node_3", "vibration_g": vibration}

        raise ValueError("Unexpected sensor ID, type or field count")


def forward_readings(source, connection):
    telemetry = SerialTelemetry()

    for line in source:
        try:
            reading = telemetry.parse_line(line)
        except ValueError as error:
            print("DATA ERROR:", error)
            continue

        if reading is not None:
            #send one JSON object per TCP line
            message = json.dumps(reading) + "\n"
            connection.sendall(message.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(
        description="Forward XBee USB serial readings to the live gateway"
    )
    parser.add_argument("serial_port", help="Coordinator USB serial port")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    options = parser.parse_args()

    if not 1 <= options.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    try:
        with socket.create_connection(
            (options.host, options.port), timeout=5
        ) as connection:
            with serial.Serial(options.serial_port, baudrate=115200) as source:
                print("Keep the accelerometer still until the baseline is captured.")
                forward_readings(source, connection)
    except KeyboardInterrupt:
        print("\nSerial bridge stopped.")
    except OSError as error:
        parser.exit(1, f"BRIDGE ERROR: {error}\n")


if __name__ == "__main__":
    main()
