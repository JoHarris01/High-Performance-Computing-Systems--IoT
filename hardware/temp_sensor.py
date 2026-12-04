from machine import I2C
import time
import xbee

# Initialize I2C bus 1 (DIO1 = SCL, DIO11 = SDA) and wake up BMP280
i2c = I2C(1)
i2c.writeto_mem(0x76, 0xF4, b'\x27')

while True:
    # Read 3 raw temperature bytes starting at register 0xFA
    data = i2c.readfrom_mem(0x76, 0xFA, 3)

    # Combine into 20-bit unsigned integer and convert to Celsius
    adc_T = (data[0] << 12) | (data[1] << 4) | (data[2] >> 4)
    temp_c = round(25.0 + (adc_T - 524288) / 5120.0, 2)

    # Format payload and print locally
    payload = "NODE1,TEMP," + str(temp_c)
    print(payload)

    # Transmit wirelessly to Coordinator (safe fallback if Coordinator is off)
    try:
        xbee.transmit(xbee.ADDR_COORDINATOR, payload)
    except Exception as e:
        print("TX waiting for coordinator:", e)

    time.sleep(2)