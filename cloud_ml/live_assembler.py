import time
import math

from data_validator import (
    validate_reading,
    REQUIRED_FIELDS
)

from alert_system import evaluate_reading_alert


class LiveAssembler:
    def __init__(self, stale_seconds=10.0):
        #validate the sensor freshness threshold
        if (
            isinstance(stale_seconds, bool)
            or not isinstance(stale_seconds, (int, float))
            or not math.isfinite(stale_seconds)
            or stale_seconds <= 0
        ):
            raise ValueError(
                "Invalid sensor freshness threshold"
            )

        self._readings = {}
        self._timestamps = {}
        self._sample_count = 0
        self._stale_seconds = stale_seconds

    def add_reading(self, reading):
        #validate the incoming sensor reading
        valid, message = validate_reading(reading)

        if not valid:
            raise ValueError(message)

        node_id = reading["node_id"]

        #evaluate warnings immediately
        alerts = evaluate_reading_alert(reading)

        #store the latest reading and arrival time
        self._readings[node_id] = reading.copy()
        self._timestamps[node_id] = time.monotonic()

        return alerts

    def get_missing_nodes(self):
        #identify nodes that have not transmitted
        return sorted(
            set(REQUIRED_FIELDS) - set(self._readings)
        )

    def get_stale_nodes(self):
        #identify nodes with outdated measurements
        now = time.monotonic()

        return sorted(
            node_id
            for node_id, timestamp in self._timestamps.items()
            if now - timestamp > self._stale_seconds
        )

    def get_expiration_times(self):
        #calculate when each sensor reading becomes stale
        return {
            node_id: timestamp + self._stale_seconds
            for node_id, timestamp in self._timestamps.items()
        }

    def is_ready(self):
        #require all nodes to have fresh readings
        return (
            not self.get_missing_nodes()
            and not self.get_stale_nodes()
        )

    def get_health(self):
        missing_nodes = self.get_missing_nodes()
        stale_nodes = self.get_stale_nodes()

        #determine sensor availability
        if stale_nodes:
            status = "DEGRADED"
        elif missing_nodes:
            status = "WAITING"
        else:
            status = "READY"

        return {
            "status": status,
            "missing_nodes": missing_nodes,
            "stale_nodes": stale_nodes,
            "ready": not missing_nodes and not stale_nodes
        }

    def build_sample(self):
        #don't assemble incomplete or stale samples
        if not self.is_ready():
            return None

        self._sample_count += 1

        return {
            "sample_id": self._sample_count,
            "scenario": "live",
            "readings": [
                self._readings[node_id].copy()
                for node_id in REQUIRED_FIELDS
            ]
        }