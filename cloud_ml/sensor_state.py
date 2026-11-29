import time
from threading import Lock

class SensorState:
    ALERT_FIELDS = ("field6", "field7", "field8")

    def __init__(self):
        self._lock = Lock()
        self._latest_fields = None
        self._sample_count = 0
        self._revision = 0
        self._sensor_health = None
        self._expiration_times = {}

        #track warning events using counters
        self._warning_counts = {
            field: 0 for field in self.ALERT_FIELDS
        }

        self._reported_counts = {
            field: 0 for field in self.ALERT_FIELDS
        }

    def update(self, fields, record_warnings=True):
        with self._lock:
            self._latest_fields = fields.copy()
            self._sample_count += 1
            self._revision += 1

            #record warnings unless already handled individually
            if record_warnings:
                for field in self.ALERT_FIELDS:
                    if fields.get(field) == 1:
                        self._warning_counts[field] += 1

    def record_alerts(self, alerts):
        #preserve warnings independently of complete samples
        with self._lock:
            for field in self.ALERT_FIELDS:
                if alerts.get(field) == 1:
                    self._warning_counts[field] += 1

    def get_snapshot(self):
        with self._lock:
            if self._latest_fields is None:
                return None

            return self._latest_fields.copy()

    def get_sample_count(self):
        with self._lock:
            return self._sample_count

    def get_revision(self):
        with self._lock:
            return self._revision

    def update_health(self, health):
        with self._lock:
            new_health = {
                "status": health["status"],
                "missing_nodes": list(health["missing_nodes"]),
                "stale_nodes": list(health["stale_nodes"]),
                "ready": health["ready"]
            }

            #only record actual health changes
            if new_health == self._sensor_health:
                return False

            self._sensor_health = new_health
            self._revision += 1

            return True

    def update_live_state(self, health, fields=None, alerts=None, expiration_times=None):
        with self._lock:
            changed = False

            #store the current sensor health
            new_health = {
                "status": health["status"],
                "missing_nodes": list(health["missing_nodes"]),
                "stale_nodes": list(health["stale_nodes"]),
                "ready": health["ready"]
            }

            if new_health != self._sensor_health:
                self._sensor_health = new_health
                changed = True

            #store individual sensor expiration times
            if expiration_times is not None:
                self._expiration_times = expiration_times.copy()

            #preserve individual sensor warnings
            if alerts is not None:
                for field in self.ALERT_FIELDS:
                    if alerts.get(field) == 1:
                        self._warning_counts[field] += 1
                        changed = True

            #store complete measurements
            if fields is not None and new_health["ready"]:
                self._latest_fields = fields.copy()
                self._sample_count += 1
                changed = True

            #record one revision for the entire state update
            if changed:
                self._revision += 1

            return changed

    def get_health(self):
        with self._lock:
            if self._sensor_health is None:
                return None

            return {
                "status": self._sensor_health["status"],
                "missing_nodes": list(
                    self._sensor_health["missing_nodes"]
                ),
                "stale_nodes": list(
                    self._sensor_health["stale_nodes"]
                ),
                "ready": self._sensor_health["ready"]
            }

    def get_expiration_times(self):
        with self._lock:
            return self._expiration_times.copy()

    def get_pending_alerts(self):
        with self._lock:
            return {
                field: int(
                    self._warning_counts[field]
                    > self._reported_counts[field]
                )
                for field in self.ALERT_FIELDS
            }

    def _refresh_sensor_health(self):
        #simulation mode does not track sensor freshness
        if self._sensor_health is None:
            return False

        if not self._expiration_times:
            return False

        now = time.monotonic()

        #identify sensors whose readings have expired
        stale_nodes = sorted(
            node_id
            for node_id, expiration
            in self._expiration_times.items()
            if now > expiration
        )

        missing_nodes = list(
            self._sensor_health["missing_nodes"]
        )

        #determine the current health status
        if stale_nodes:
            status = "DEGRADED"
        elif missing_nodes:
            status = "WAITING"
        else:
            status = "READY"

        new_health = {
            "status": status,
            "missing_nodes": missing_nodes,
            "stale_nodes": stale_nodes,
            "ready": not missing_nodes and not stale_nodes
        }

        #only record actual health transitions
        if new_health == self._sensor_health:
            return False

        self._sensor_health = new_health
        self._revision += 1

        return True

    def get_upload_snapshot(self):
        with self._lock:
            #reevaluate freshness before preparing an upload
            self._refresh_sensor_health()

            if (
                self._latest_fields is None
                and self._sensor_health is None
            ):
                return None

            health = self._sensor_health

            #report unavailable sensors without old measurements
            if health is not None and not health["ready"]:
                details = []

                if health["missing_nodes"]:
                    details.append(
                        "Missing: "
                        + ", ".join(health["missing_nodes"])
                    )

                if health["stale_nodes"]:
                    details.append(
                        "Stale: "
                        + ", ".join(health["stale_nodes"])
                    )

                status = "LIVE | " + health["status"]

                if details:
                    status += " | " + " | ".join(details)

                fields = {"status": status}

            elif self._latest_fields is not None:
                fields = self._latest_fields.copy()

            else:
                return None

            return {
                "fields": fields,
                "sample_count": self._sample_count,
                "revision": self._revision,
                "expiration_times": self._expiration_times.copy(),
                "sensor_health": {
                    "status": health["status"],
                    "missing_nodes": list(health["missing_nodes"]),
                    "stale_nodes": list(health["stale_nodes"]),
                    "ready": health["ready"]
                } if health is not None else None,
                "pending_alerts": {
                    field: int(
                        self._warning_counts[field]
                        > self._reported_counts[field]
                    )
                    for field in self.ALERT_FIELDS
                },
                "warning_counts": self._warning_counts.copy()
            }

    def acknowledge_upload(self, warning_counts):
        #mark only successfully reported warnings
        with self._lock:
            for field in self.ALERT_FIELDS:
                self._reported_counts[field] = max(
                    self._reported_counts[field],
                    warning_counts[field]
                )
