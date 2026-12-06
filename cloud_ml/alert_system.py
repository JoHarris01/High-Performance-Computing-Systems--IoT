import os
from pathlib import Path
from dotenv import load_dotenv

#load configurable thresholds
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TEMP_WARNING = float(os.getenv("TEMP_WARNING_C", "40.0"))
VOLTAGE_MIN = float(os.getenv("VOLTAGE_MIN_V", "4.75"))
VOLTAGE_MAX = float(os.getenv("VOLTAGE_MAX_V", "5.25"))
VIBRATION_WARNING = float(os.getenv("VIBRATION_WARNING_G", "0.30"))

def evaluate_temperature(temperature):
    return int(temperature >= TEMP_WARNING)

def evaluate_voltage(voltage):
    return int(
        voltage < VOLTAGE_MIN or voltage > VOLTAGE_MAX
    )

def evaluate_vibration(vibration):
    return int(vibration >= VIBRATION_WARNING)

def evaluate_alerts(temperature, voltage, vibration):
    #evaluate individual sensor measurements
    temp_alert = evaluate_temperature(temperature)
    power_alert = evaluate_voltage(voltage)
    vibration_alert = evaluate_vibration(vibration)

    warnings = []

    #generate descriptive warning messages
    if temp_alert:
        warnings.append("High temperature")

    if power_alert:
        warnings.append("Voltage instability")

    if vibration_alert:
        warnings.append("Excessive vibration")

    #generate overall system status
    if warnings:
        status = "WARNING: " + " | ".join(warnings)
    else:
        status = "NORMAL: All readings within limits"

    return {
        "field6": temp_alert,
        "field7": power_alert,
        "field8": vibration_alert,
        "status": status
    }

def evaluate_reading_alert(reading):
    #evaluate an individual validated sensor reading
    node_id = reading["node_id"]

    if node_id == "Node_1":
        return {
            "field6": evaluate_temperature(
                reading["temp_c"]
            )
        }

    if node_id == "Node_2":
        return {
            "field7": evaluate_voltage(
                reading["voltage_v"]
            )
        }

    if node_id == "Node_3":
        return {
            "field8": evaluate_vibration(
                reading["vibration_g"]
            )
        }

    raise ValueError(f"Unknown sensor node: {node_id}")