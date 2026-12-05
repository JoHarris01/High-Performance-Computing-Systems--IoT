import time
import xbee

print("Coordinator listening for sensor nodes...")

while True:
    # Check for incoming Zigbee packets
    packet = xbee.receive()

    if packet is not None:
        # Decode raw payload bytes into readable CSV string and print over USB
        msg = packet['payload'].decode('utf-8')
        print(msg)

    time.sleep(0.1)  