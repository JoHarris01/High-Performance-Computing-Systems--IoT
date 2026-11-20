# Cloud & ML Layer (ThingSpeak Analytics & Alerts)
**Lead:** Kian

## Workflow Overview
* **Ingestion:** Log incoming JSON telemetry streams to ThingSpeak channels via HTTP/MQTT.
* **Anomaly Detection:** Monitor thermal, power, and vibration fields using threshold rules or lightweight ML scripts (Isolation Forest / Z-score).
* **Closed-Loop Actuation:** Trigger ThingSpeak TalkBack commands to light up `DIO4` on the XBee board when anomalies occur.

## Files
* Upload ThingSpeak API scripts, anomaly detection models, and dashboard setup notes here.


-- Alter as needed
