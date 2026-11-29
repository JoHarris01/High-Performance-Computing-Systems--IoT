import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timezone

#load local API credentials
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

WRITE_API_KEY = os.getenv("THINGSPEAK_WRITE_API_KEY")
UPDATE_URL = "https://api.thingspeak.com/update.json"
CHANNEL_ID = os.getenv("THINGSPEAK_CHANNEL_ID")
READ_API_KEY = os.getenv("THINGSPEAK_READ_API_KEY")

READ_URL = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json"

DATA_STALE_SECONDS = int(os.getenv("DATA_STALE_SECONDS", "60"))

def upload_data(fields):
    #check that the API key is available
    if not WRITE_API_KEY:
        print("Error: Write API key is missing.")
        return False

    payload = {
        "api_key": WRITE_API_KEY,
        **fields
    }

    try:
        #send data to ThingSpeak
        response = requests.post(
            UPDATE_URL,
            data=payload,
            timeout=10
        )

        response.raise_for_status()

        result = response.json()

        #verify that ThingSpeak accepted the data
        if isinstance(result, dict) and result.get("entry_id", 0) > 0:
            print("Upload successful!")
            print("Entry ID:", result["entry_id"])
            return True

        print("Upload rejected by ThingSpeak.")
        return False

    except (requests.RequestException, ValueError) as error:
        print("Upload failed:", type(error).__name__)
        return False

def read_data(results=10):
    #verify API configuration
    if not CHANNEL_ID or not READ_API_KEY:
        print("Missing ThingSpeak Read API configuration.")
        return None

    #validate the requested number of entries
    if type(results) is not int or not 1 <= results <= 8000:
        print("Invalid results count.")
        return None

    try:
        response = requests.get(
            READ_URL,
            params={
                "api_key": READ_API_KEY,
                "results": results,
                "status": "true"
            },
            timeout=10
        )

        response.raise_for_status()
        data = response.json()

        #validate the response structure
        if not isinstance(data, dict):
            print("Invalid ThingSpeak response.")
            return None

        feeds = data.get("feeds")

        if not isinstance(feeds, list):
            print("Invalid ThingSpeak feed.")
            return None

        print(f"Retrieved {len(feeds)} entries from ThingSpeak.")
        return feeds

    except (requests.RequestException, ValueError) as error:
        print(f"Read failed: {type(error).__name__}")
        return None

def evaluate_freshness(entry):
    #no stored measurements
    if entry is None:
        return {
            "state": "NO_DATA",
            "age_seconds": None
        }

    try:
        #convert ThingSpeak timestamp to UTC
        timestamp = datetime.fromisoformat(
            entry["created_at"].replace("Z", "+00:00")
        )

        #calculate the age of the latest reading
        age_seconds = (
            datetime.now(timezone.utc) - timestamp
        ).total_seconds()

        if age_seconds < 0:
            raise ValueError("Future timestamp")

        state = (
            "STALE"
            if age_seconds > DATA_STALE_SECONDS
            else "FRESH"
        )

        return {
            "state": state,
            "age_seconds": round(age_seconds, 2)
        }

    except (KeyError, ValueError, TypeError, AttributeError):
        return {
            "state": "ERROR",
            "age_seconds": None
        }

def get_latest_reading():
    feeds = read_data(1)

    #cloud communication failure
    if feeds is None:
        return {
            "state": "ERROR",
            "age_seconds": None,
            "entry": None
        }

    #no measurements available
    if not feeds:
        return {
            "state": "NO_DATA",
            "age_seconds": None,
            "entry": None
        }

    entry = feeds[-1]

    return {
        **evaluate_freshness(entry),
        "entry": entry
    }

def main():
    #load simulated sensor data
    with open(BASE_DIR / "test_data.json", "r") as file:
        samples = json.load(file)

    #select the first sample
    sample = samples[0]

    #identify readings by node ID
    readings = {
        reading["node_id"]: reading
        for reading in sample["readings"]
    }

    temperature = readings["Node_1"]["temp_c"]
    voltage = readings["Node_2"]["voltage_v"]
    current = readings["Node_2"]["current_ma"]
    vibration = readings["Node_3"]["vibration_g"]

    #calculate electrical power in milliwatts
    power = round(voltage * current, 2)

    #map sensor readings to ThingSpeak fields
    fields = {
        "field1": temperature,
        "field2": voltage,
        "field3": current,
        "field4": power,
        "field5": vibration,
        "status": "SIMULATED DATA - Initial connection test"
    }

    print("Uploading sample:", sample["sample_id"])
    print("Temperature:", temperature, "C")
    print("Voltage:", voltage, "V")
    print("Current:", current, "mA")
    print("Power:", power, "mW")
    print("Vibration:", vibration, "g")

    upload_data(fields)

if __name__ == "__main__":
    main()