import time
from thingspeak_client import upload_data


ALERT_NAMES = {
    "field6": "High temperature",
    "field7": "Voltage instability",
    "field8": "Excessive vibration"
}

def prepare_upload(snapshot):
    #copy the latest sensor measurements
    fields = snapshot["fields"].copy()

    #perform a final freshness check before transmission
    health = snapshot.get("sensor_health")
    expiration_times = snapshot.get("expiration_times", {})

    if health is not None and expiration_times:
        now = time.monotonic()

        stale_nodes = sorted(
            node_id
            for node_id, expiration in expiration_times.items()
            if now > expiration
        )

        if stale_nodes:
            details = []

            if health["missing_nodes"]:
                details.append(
                    "Missing: "
                    + ", ".join(health["missing_nodes"])
                )

            details.append(
                "Stale: " + ", ".join(stale_nodes)
            )

            #replace expired measurements with health status
            fields = {
                "status": (
                    "LIVE | DEGRADED | "
                    + " | ".join(details)
                )
            }

    #identify warnings since the last successful upload
    pending_warnings = [
        ALERT_NAMES[field]
        for field, active in snapshot["pending_alerts"].items()
        if active == 1
    ]

    #preserve intermediate warnings in the status message
    if pending_warnings:
        fields["status"] += (
            " | Unreported warnings: "
            + ", ".join(pending_warnings)
        )

    return fields


def upload_snapshot(state):
    snapshot = state.get_upload_snapshot()

    if snapshot is None:
        print("No sensor measurements available.")
        return None

    fields = prepare_upload(snapshot)

    #upload without holding the sensor state lock
    success = upload_data(fields)

    if success:
        state.acknowledge_upload(
            snapshot["warning_counts"]
        )

    return success


def run_cloud_worker(state, stop_event, update_interval):
    #enforce the min configured upload interval
    update_interval = max(20, update_interval)

    last_attempt = None
    last_uploaded_revision = 0

    successful = 0
    failed = 0

    print("Cloud worker started.")

    while True:
        #check whether sensor processing has finished
        stopping = stop_event.is_set()

        #retrieve a consistent snapshot
        snapshot = state.get_upload_snapshot()

        if (
            snapshot is None
            or snapshot["revision"] <= last_uploaded_revision
        ):
            if stopping:
                break

            time.sleep(0.1)
            continue

        #respect the cloud upload interval
        if last_attempt is not None:
            elapsed = time.monotonic() - last_attempt

            if elapsed < update_interval:
                time.sleep(0.1)
                continue

        fields = prepare_upload(snapshot)

        #upload without blocking sensor processing
        last_attempt = time.monotonic()
        result = upload_data(fields)

        if result is True:
            successful += 1

            state.acknowledge_upload(
                snapshot["warning_counts"]
            )

            last_uploaded_revision = snapshot["revision"]

        else:
            failed += 1

        #finish after the final shutdown upload attempt
        if stopping:
            break

    print("\nCloud worker stopped.")
    print("Successful uploads:", successful)
    print("Failed uploads:", failed)
    print(
        "Pending warnings:",
        state.get_pending_alerts()
    )