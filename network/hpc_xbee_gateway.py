"""HPC XBee coordinator gateway. Python 3.9+.

Usage:
  python hpc_xbee_gateway.py --mode mock --count 12
  python hpc_xbee_gateway.py --mode live --port COM4 --baud 9600

Optional:
  set HPC_BACKEND_URL=http://localhost:8000/api/telemetry
  set HPC_BACKEND_TOKEN=your-token
  (Use only after Kian confirms URL, auth, and expected JSON schema.)

The default JSON schema here is PROPOSED, not verified against Kian's backend.
"""
import argparse
import json
import math
import os
import random
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def mock_events():
    """Generate plausible test events, not measurements from physical hardware."""
    i = 0
    while True:
        node = (i % 3) + 1
        cycle = i // 3
        temperature = round(31 + node * 1.8 + 0.7 * math.sin(cycle / 3), 2)
        if node == 2 and cycle >= 3:
            temperature = round(temperature + (cycle - 2) * 2.7, 2)
        yield {
            "node_id": f"NODE_{node}",
            "timestamp": timestamp(),
            "temperature_c": temperature,
            "voltage_v": round(12.0 + random.uniform(-0.08, 0.08), 3),
            "current_ma": round(420 + random.uniform(-15, 15), 2),
            "vibration_g": round(0.04 + random.uniform(0, 0.025), 3),
            "source": "simulated",
        }
        i += 1


def parse_rf_message(data, remote_address):
    """Expect RF payload to be a UTF-8 JSON object; reject non-JSON payloads."""
    payload = json.loads(data.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("RF payload must be a JSON object")
    if "node_id" not in payload:
        payload["node_id"] = remote_address
    payload.setdefault("timestamp", timestamp())
    payload["source"] = "xbee"
    payload["xbee_address"] = remote_address
    return payload


def forward(event, url, token):
    if not url:
        return "local only (backend URL unset)"
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        url, data=json.dumps(event).encode("utf-8"),
        headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return f"HTTP {response.status}"
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
        return f"POST FAILED: {exc}"


def output(event, url, token):
    print(json.dumps(event, separators=(",", ":")), flush=True)
    print(f"  -> {forward(event, url, token)}", file=sys.stderr, flush=True)


def live(port, baud, url, token):
    try:
        from digi.xbee.devices import XBeeDevice
    except ImportError:
        sys.exit("Install the Digi library: py -m pip install digi-xbee")
    radio = XBeeDevice(port, baud)
    try:
        radio.open()
        print(f"Coordinator opened at {port} / {baud} baud", file=sys.stderr)
        print("Waiting for Zigbee RF JSON payloads. Ctrl+C to stop.", file=sys.stderr)
        while True:
            message = radio.read_data(timeout=1)
            if message is None:
                continue
            remote = message.remote_device
            addr = str(remote.get_64bit_addr()) if remote is not None else "UNKNOWN"
            try:
                event = parse_rf_message(message.data, addr)
                output(event, url, token)
            except (ValueError, UnicodeDecodeError) as exc:
                print(f"Ignored invalid RF payload from {addr}: {exc}", file=sys.stderr)
    finally:
        if radio.is_open():
            radio.close()


def main():
    p = argparse.ArgumentParser(description="HPC XBee coordinator gateway")
    p.add_argument("--mode", choices=("mock", "live"), default="mock")
    p.add_argument("--port", default="COM4")
    p.add_argument("--baud", type=int, default=9600)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--count", type=int, default=0, help="mock events; 0 means continuous")
    args = p.parse_args()
    url = os.environ.get("HPC_BACKEND_URL", "").strip()
    token = os.environ.get("HPC_BACKEND_TOKEN", "").strip()
    try:
        if args.mode == "live":
            live(args.port, args.baud, url, token)
        else:
            for i, event in enumerate(mock_events()):
                if args.count and i >= args.count:
                    break
                output(event, url, token)
                if not args.count or i + 1 < args.count:
                    time.sleep(max(args.interval, 0))
    except KeyboardInterrupt:
        print("Stopped.", file=sys.stderr)


if __name__ == "__main__":
    main()
