import os
from pathlib import Path
from dotenv import load_dotenv
import argparse
import math

from alert_system import evaluate_alerts
from data_validator import validate_sample
from threading import Thread, Event
from sensor_state import SensorState
from cloud_worker import run_cloud_worker
from sensor_input import load_simulation_data, simulation_input
from live_assembler import LiveAssembler
from live_input import LiveReceiver, parse_live_message

# Load configuration
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

UPDATE_INTERVAL = max(
    20, int(os.getenv("THINGSPEAK_UPDATE_INTERVAL", "20"))
)

SENSOR_SAMPLE_INTERVAL = max(
    0.1, float(os.getenv("SENSOR_SAMPLE_INTERVAL", "1.0"))
)

SENSOR_STALE_SECONDS = float(
    os.getenv("SENSOR_STALE_SECONDS", "10.0")
)

if (
    not math.isfinite(SENSOR_STALE_SECONDS)
    or SENSOR_STALE_SECONDS <= 0
):
    raise ValueError(
        "SENSOR_STALE_SECONDS must be a positive finite number"
    )

LIVE_HOST = os.getenv("LIVE_HOST", "127.0.0.1")
LIVE_PORT = int(os.getenv("LIVE_PORT", "5000"))

if not 1 <= LIVE_PORT <= 65535:
    raise ValueError("Invalid LIVE_PORT configuration")

def parse_arguments(args=None):
    #configure command-line arguments
    parser = argparse.ArgumentParser(
        description="HPC Server Monitoring Gateway"
    )

    #select the operating mode
    parser.add_argument(
        "--mode",
        choices=["simulation", "live"],
        default="simulation",
        help="Select the gateway operating mode"
    )

    return parser.parse_args(args)

def process_sample(sample, mode="simulation"):
    #validate sensor data before processing
    valid, message = validate_sample(sample)
    if not valid:
        raise ValueError(message)

    #organize readings by sensor node
    readings = {
        reading["node_id"]: reading
        for reading in sample["readings"]
    }

    #extract sensor measurements
    temperature = readings["Node_1"]["temp_c"]
    voltage = readings["Node_2"]["voltage_v"]
    current = readings["Node_2"]["current_ma"]
    vibration = readings["Node_3"]["vibration_g"]

    #calculate electrical power
    power = round(voltage * current, 2)

    #evaluate warning thresholds
    alerts = evaluate_alerts(
        temperature, voltage, vibration
    )

    #combine measurements and alerts
    fields = {
        "field1": temperature,
        "field2": voltage,
        "field3": current,
        "field4": power,
        "field5": vibration,
        **alerts
    }

    #identify the data source in the cloud
    source = "SIMULATED" if mode == "simulation" else "LIVE"
    fields["status"] = source + " | " + alerts["status"]

    return fields

def process_live_reading(reading, assembler, state):
    #validate and evaluate the individual reading
    alerts = assembler.add_reading(reading)

    #display individual sensor warnings
    for field, active in alerts.items():
        if active == 1:
            print("SENSOR WARNING:", field)

    #attempt to assemble a complete sample
    sample = assembler.build_sample()

    #determine current sensor health
    health = assembler.get_health()

    fields = None

    #process measurements only when sensors are ready
    if sample is not None and health["ready"]:
        fields = process_sample(sample, "live")

    #atomically publish health, measurements and warnings
    state.update_live_state(
        health,
        fields=fields,
        alerts=alerts,
        expiration_times=assembler.get_expiration_times()
    )

    return fields

def report_sensor_health(assembler, previous_health=None):
    health = assembler.get_health()

    #only report changes to avoid repetitive output
    if health != previous_health:
        print("SENSOR HEALTH:", health["status"])

        if health["missing_nodes"]:
            print(
                "Missing sensors:",
                ", ".join(health["missing_nodes"])
            )

        if health["stale_nodes"]:
            print(
                "Stale sensors:",
                ", ".join(health["stale_nodes"])
            )

        if health["ready"]:
            print("All sensors available and fresh.")

    return health

def run_live_mode():
    assembler = LiveAssembler(
        stale_seconds=SENSOR_STALE_SECONDS
    )

    state = SensorState()
    stop_event = Event()

    receiver = LiveReceiver(
        host=LIVE_HOST,
        port=LIVE_PORT
    )

    rejected_readings = 0
    received_readings = 0
    previous_health = None

    print("=" * 50)
    print("HPC Server Monitoring Gateway")
    print("Mode: LIVE")
    print("Sensor freshness:", SENSOR_STALE_SECONDS, "seconds")
    print("Cloud interval:", UPDATE_INTERVAL, "seconds")
    print("=" * 50)

    try:
        receiver.start()
    except OSError as error:
        print("NETWORK ERROR:", error)
        return

    #initialize sensor health before starting cloud uploads
    previous_health = report_sensor_health(assembler)
    state.update_health(previous_health)

    cloud_thread = Thread(
        target=run_cloud_worker,
        args=(state, stop_event, UPDATE_INTERVAL),
        name="CloudWorker"
    )

    cloud_thread.start()

    try:
        while not stop_event.is_set():
            messages = receiver.poll(timeout=0.5)

            for message in messages:
                received_readings += 1

                try:
                    reading = parse_live_message(message)

                    fields = process_live_reading(
                        reading, assembler, state
                    )

                except ValueError as error:
                    rejected_readings += 1
                    print("DATA ERROR:", error)
                    continue

                print("Reading received:", reading["node_id"])

                if fields is not None:
                    print("-" * 50)
                    print("Temperature:", fields["field1"], "C")
                    print("Voltage:", fields["field2"], "V")
                    print("Current:", fields["field3"], "mA")
                    print("Power:", fields["field4"], "mW")
                    print("Vibration:", fields["field5"], "g")
                    print("Status:", fields["status"])

            #check health even when no messages arrive
            previous_health = report_sensor_health(
                assembler, previous_health
            )

            #share sensor health changes with the cloud worker
            state.update_health(previous_health)

    except KeyboardInterrupt:
        print("\nLive monitoring stopped by user.")

    finally:
        receiver.close()
        stop_event.set()

        print("Waiting for cloud worker to finish...")
        cloud_thread.join()

    print("\n" + "=" * 50)
    print("Live monitoring complete")
    print("Received readings:", received_readings)
    print("Rejected readings:", rejected_readings)
    print("Complete samples:", state.get_sample_count())
    print("Pending warnings:", state.get_pending_alerts())
    print("=" * 50)

def main(args=None):
    #determine the operating mode
    options = parse_arguments(args)
    mode = options.mode

    #start live monitoring when selected
    if mode == "live":
        run_live_mode()
        return

    #load simulation data through the input module
    try:
        samples = load_simulation_data()

    except ValueError as error:
        print(error)
        return

    #create the simulation input generator
    sensor_samples = simulation_input(
        samples, SENSOR_SAMPLE_INTERVAL
    )

    #initialize shared sensor state
    state = SensorState()
    stop_event = Event()

    rejected_samples = 0

    print("=" * 50)
    print("HPC Server Monitoring Gateway")
    print("Mode:", mode.upper())
    print("Total samples:", len(samples))
    print("Sensor interval:", SENSOR_SAMPLE_INTERVAL, "seconds")
    print("Cloud interval:", UPDATE_INTERVAL, "seconds")
    print("=" * 50)

    #start independent cloud worker
    cloud_thread = Thread(
        target=run_cloud_worker,
        args=(state, stop_event, UPDATE_INTERVAL),
        name="CloudWorker"
    )

    cloud_thread.start()

    try:
        for index, sample in enumerate(sensor_samples):
            print("\n" + "-" * 50)

            #validate and process sensor measurements
            try:
                fields = process_sample(sample, mode)

            except ValueError as error:
                rejected_samples += 1
                print(f"DATA ERROR: {error}")
                print("Sample rejected.")

            else:
                print("Sample:", sample.get("sample_id", index + 1))
                print("Scenario:", sample.get("scenario", "unknown"))

                print("Temperature:", fields["field1"], "C")
                print("Voltage:", fields["field2"], "V")
                print("Current:", fields["field3"], "mA")
                print("Power:", fields["field4"], "mW")
                print("Vibration:", fields["field5"], "g")

                print("Temperature alert:", fields["field6"])
                print("Power alert:", fields["field7"])
                print("Vibration alert:", fields["field8"])
                print("Status:", fields["status"])

                #share measurements with the cloud worker
                state.update(fields)

    except KeyboardInterrupt:
        print("\nSensor processing stopped by user.")

    finally:
        #signal completion and wait for the final cloud upload
        print("\nSensor processing finished.")
        print("Waiting for cloud worker to finish...")

        stop_event.set()
        cloud_thread.join()

    #display final simulation results
    print("\n" + "=" * 50)
    print("Simulation complete")
    print("Total samples:", len(samples))
    print("Processed samples:", state.get_sample_count())
    print("Rejected samples:", rejected_samples)
    print("Pending warnings:", state.get_pending_alerts())
    print("=" * 50)



if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGateway stopped by user.")