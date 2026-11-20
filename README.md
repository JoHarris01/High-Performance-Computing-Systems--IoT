
**IoT-Based Framework for Real-Time Thermal and Power Anomaly Detection in High Performance Computing Systems**

*Developed for EEL 5934: IoT Design (University of Florida) | UF Nelms Conference Showcase*

---

## Overview
**HPC-IoT** is a low-cost, Internet of Things (IoT) predictive maintenance framework designed to monitor the physical health of high-performance computing (HPC) systems in real time. Instead of relying on reactive shutdowns after critical hardware limits are breached, this framework continuously profiles localized temperature, electrical power draw, and mechanical cooling fan vibration across server nodes. 

Live telemetry is transmitted wirelessly over an **IEEE 802.15.4 Zigbee** network into a network simulation to evaluate multi-rack scalability, then streamed to a cloud analytics platform (**ThingSpeak**) where threshold rules and lightweight machine learning models detect impending anomalies and trigger a closed-loop hardware throttle alert.

---

## System Architecture (IoT Level 5)
1. **Edge Sensing & Actuation Layer (Hardware):** Independent **XBee SMT Grove Development Boards** run embedded **MicroPython** directly on their onboard microcontrollers, polling plug-and-play Grove sensors and controlling an onboard warning LED (`DIO4`).
2. **Wireless Mesh & Simulation Layer (Network):** Sensor nodes transmit JSON telemetry packets via Zigbee to a central XBee coordinator board. The coordinator bridges live traffic via USB serial into a **GNS3** virtual topology to evaluate routing overhead at data-center scale.
3. **Cloud Ingestion & Analytics Layer (Cloud/ML):** Combined physical and simulated telemetry logs to **ThingSpeak** for real-time visualization, anomaly detection (Isolation Forest / Z-score / threshold triggers), and closed-loop **TalkBack** alert signaling.

---

## Repository Structure
```text
HPC-IoT/
├── hardware/       # XBee MicroPython scripts, sensor calibration, & Grove pinouts
├── network/        # Digi XCTU Zigbee configs, serial bridge scripts, & GNS3 topologies
├── cloud_ml/       # ThingSpeak API integration, anomaly detection scripts, & TalkBack logic
├── LICENSE         # MIT License
└── README.md       # Project documentation and setup guide
```

---

## Team Roles & Responsibilities
* **Johanna Harris (Hardware):** Physical circuit design, Grove sensor interfacing (`I2C`/`AD`), MicroPython edge acquisition scripts, power stability, and LED actuation.
* **Quesnay (Network):** Zigbee mesh provisioning (PAN IDs/addressing via Digi XCTU), JSON payload formatting, UART serial bridging, and GNS3 (or another simulation software) network scaling/stress simulations.
* **Kian (Cloud & ML):** ThingSpeak channel setup, real-time cloud data ingestion, anomaly detection/forecasting scripts, and closed-loop TalkBack alert integration.

---

## References
*Z. Li, "Energy-Aware AI Infrastructure: Power and Thermal Prediction Based on PCA Workload Characterization," 2026 6th International Conference on Advanced Algorithms and Neural Networks (AANN), Qingdao, China, 2026, pp. 615-618, doi: 10.1109/AANN71145.2026.11709166.​​

*K. C. Sunkara and R. Konakanchi, "Smart IoT-Based Leak Forecasting and Detection for Energy-Efficient Liquid Cooling in AI Data Centers," International Journal of Emerging Trends in Computer Science and Information Technology, vol. 6, no. 4, pp. 128–134, Dec. 2025, doi: 10.63282/3050-9246.IJETCSIT-V6I4P128. [1, 2]​
