from machine import I2C
import time
import xbee

# Initialize I2C bus 1 and wake up ADXL345 (Measure bit = 0x08)
i2c = I2C(1)
i2c.writeto_mem(0x53, 0x2D, b'\x08')

def to_signed(val):
    return val - 65536 if val > 32767 else val

while True:
    # Read 6 bytes (X0, X1, Y0, Y1, Z0, Z1) starting at 0x32
    data = i2c.readfrom_mem(0x53, 0x32, 6)

    # Convert to signed g-forces
    xg = round(to_signed(int.from_bytes(data[0:2], 'little')) / 256.0, 2)
    yg = round(to_signed(int.from_bytes(data[2:4], 'little')) / 256.0, 2)
    zg = round(to_signed(int.from_bytes(data[4:6], 'little')) / 256.0, 2)

    payload = "NODE2,ACCEL," + str(xg) + "," + str(yg) + "," + str(zg)
    print(payload)

    try:
        xbee.transmit(xbee.ADDR_COORDINATOR, payload)
    except Exception as e:
        print("TX waiting for coordinator:", e)

    time.sleep(2) # Records real-time every 2 seconds 
