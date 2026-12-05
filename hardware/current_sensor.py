from machine import I2C
import time
import xbee

# Initialize I2C bus 1 (INA219 boots in continuous mode at 0x40)
i2c = I2C(1)

def to_signed(val):
    return val - 65536 if val > 32767 else val

while True:
    # Read 2 bytes from Bus Voltage (0x02) and Shunt Voltage (0x01)
    bus_raw = i2c.readfrom_mem(0x40, 0x02, 2)
    shunt_raw = i2c.readfrom_mem(0x40, 0x01, 2)

    # Bus voltage: upper 13 bits * 4mV; Shunt current: (shunt * 10uV) / 0.1 ohm
    bus_v = round(((int.from_bytes(bus_raw, 'big') >> 3) * 4) / 1000.0, 2)
    shunt_mv = to_signed(int.from_bytes(shunt_raw, 'big')) * 0.01
    current_ma = round(shunt_mv / 0.1, 2)

    payload = "NODE3,POWER," + str(bus_v) + "," + str(current_ma)
    print(payload)

    try:
        xbee.transmit(xbee.ADDR_COORDINATOR, payload)
    except Exception as e:
        print("TX waiting for coordinator:", e)

    time.sleep(2)  # Records real-time every 2 seconds