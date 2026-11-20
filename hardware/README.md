# Hardware Layer (Edge Sensing & Actuation)
**Lead:** Johanna Harris

## Grove Pin Mapping (Digi XBee SMT Grove Dev Board)

| Component | Interface / Pin | Function |
| :--- | :--- | :--- |
| **INA219 Power Sensor** | `I2C` (`DIO1` / `DIO19`) | Measures bus voltage, shunt current, and power (`0x40`) |
| **Temperature / Potentiometer** | Analog (`AD3`) | Samples thermal profile / manual stress simulation |
| **Throttle Warning LED** | Digital Out (`DIO4`) | Visual alert indicator triggered on threshold breach |

## Files
* Upload XBee MicroPython polling scripts and sensor calibration files here.


  -- Alter as needed
