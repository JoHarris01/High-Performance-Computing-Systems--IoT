import math


#expected measurements from each sensor node
REQUIRED_FIELDS = {
    "Node_1": ["temp_c"],
    "Node_2": ["voltage_v", "current_ma"],
    "Node_3": ["vibration_g"]
}

def validate_reading(reading):
    #check that the reading is a JSON object
    if not isinstance(reading, dict):
        return False, "Invalid reading format"

    node_id = reading.get("node_id")

    #check that the node is recognized
    if not isinstance(node_id, str) or node_id not in REQUIRED_FIELDS:
        return False, "Unknown sensor node"

    #check all required measurements
    for field in REQUIRED_FIELDS[node_id]:
        if field not in reading:
            return False, f"{node_id}: Missing {field}"

        value = reading[field]

        #reject non-numeric values
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False, f"{node_id}: Invalid {field}"

        #reject NaN and infinity
        try:
            finite = math.isfinite(value)
        except OverflowError:
            finite = False

        if not finite:
            return False, f"{node_id}: Non-finite {field}"

    return True, "Valid reading"

def validate_sample(sample):
    #check sample structure
    if not isinstance(sample, dict):
        return False, "Invalid sample format"

    readings = sample.get("readings")

    if not isinstance(readings, list):
        return False, "Missing or invalid readings list"

    received_nodes = set()

    #validate every individual sensor reading
    for reading in readings:
        valid, message = validate_reading(reading)

        if not valid:
            return False, message

        node_id = reading["node_id"]

        #eeject duplicate node readings
        if node_id in received_nodes:
            return False, f"Duplicate reading from {node_id}"

        received_nodes.add(node_id)

    #identify missing sensor nodes
    missing_nodes = set(REQUIRED_FIELDS) - received_nodes

    if missing_nodes:
        return False, "Missing nodes: " + ", ".join(sorted(missing_nodes))

    return True, "Valid sample"