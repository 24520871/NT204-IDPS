#!/usr/bin/env python3
import argparse
import datetime
import json
import os
import random
import socket
import time
import uuid


def utc_now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.0.0.1", 80))
        return s.getsockname()[0]
    except OSError:
        return "unknown"
    finally:
        s.close()


def append_ground_truth(gt_path: str, record: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(gt_path)), exist_ok=True)
    with open(gt_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def send_beacon_once(dest_ip: str, port: int, payload_bytes: int, seq: int) -> None:
    msg = (f"GET /beacon?seq={seq} HTTP/1.1\r\nHost: {dest_ip}\r\n\r\n").encode("ascii")
    if payload_bytes > len(msg):
        msg += b"B" * (payload_bytes - len(msg))
    with socket.create_connection((dest_ip, port), timeout=5) as sock:
        sock.sendall(msg[:payload_bytes])
        try:
            sock.settimeout(0.5)
            sock.recv(1024)
        except OSError:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="UC4 C2 Beaconing simulator with ground_truth logging")
    parser.add_argument("--dest-ip", default="10.0.0.12", help="C2 destination IP (default: 10.0.0.12)")
    parser.add_argument("--port", type=int, default=80, help="C2 destination port (default: 80; firewall only allows LAN->ext TCP 80/443)")
    parser.add_argument("--count", type=int, default=12, help="Number of beacon pulses (default: 12)")
    parser.add_argument("--interval", type=float, default=10.0, help="Base interval in seconds (default: 10.0)")
    parser.add_argument("--jitter", type=float, default=0.05, help="Jitter ratio e.g. 0.05 = +-5%% (default: 0.05)")
    parser.add_argument("--payload-bytes", type=int, default=128, help="Beacon payload size in bytes (default: 128)")
    parser.add_argument("--src-host", default="", help="Source IP/host override")
    parser.add_argument("--gt-file", default=os.environ.get("GROUND_TRUTH_LOG", "/tmp/idps_ground_truth.jsonl"), help="Ground truth output file")
    parser.add_argument("--dry-run", action="store_true", help="Only write ground_truth without sending network traffic")
    args = parser.parse_args()

    episode_id = f"uc4-{uuid.uuid4().hex[:8]}"
    src_host = args.src_host or local_ip()
    start_time = utc_now_iso()
    ok_count = 0
    err_count = 0

    for i in range(args.count):
        if not args.dry_run:
            try:
                send_beacon_once(args.dest_ip, args.port, args.payload_bytes, i + 1)
                ok_count += 1
            except OSError:
                err_count += 1
        if i < args.count - 1:
            factor = 1.0 + random.uniform(-args.jitter, args.jitter)
            sleep_s = max(0.5, args.interval * factor)
            time.sleep(sleep_s)

    end_time = utc_now_iso()
    status = "dry_run" if args.dry_run else f"ok={ok_count},err={err_count}"
    record = {
        "episode_id": episode_id,
        "uc": "uc4",
        "start_time": start_time,
        "end_time": end_time,
        "src_host": src_host,
        "dest_host": args.dest_ip,
        "action": f"c2_beacon port={args.port} interval={args.interval}s jitter={args.jitter} status={status}",
    }
    append_ground_truth(args.gt_file, record)
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()