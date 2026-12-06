import json
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

def load_simulation_data(file_path=None):
    #use the default simulation dataset
    if file_path is None:
        file_path = BASE_DIR / "test_data.json"

    #load sensor samples
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            samples = json.load(file)

    except OSError as error:
        raise ValueError(f"FILE ERROR: {error}") from error

    except json.JSONDecodeError as error:
        raise ValueError(
            "DATA ERROR: Invalid JSON format."
        ) from error

    #verify the dataset structure
    if not isinstance(samples, list) or not samples:
        raise ValueError(
            "DATA ERROR: No valid sample list found."
        )

    return samples

def simulation_input(samples, sample_interval=1.0):
    #generate sensor samples at the configured interval
    for index, sample in enumerate(samples):
        yield sample

        #wait before generating the next sample
        if index < len(samples) - 1:
            time.sleep(sample_interval)