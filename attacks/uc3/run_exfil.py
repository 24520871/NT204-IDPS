#!/usr/bin/env python3
import argparse
import datetime
import json
import os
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


def send_exfil_tcp(dest_ip: str, port: int, total_bytes: int, chunk_size: int = 65536, delay: float = 0.0) -> int:
    sent = 0
    payload = b"A" * chunk_size
    with socket.create_connection((dest_ip, port), timeout=10) as sock:
        header = f"POST /upload HTTP/1.1\r\nHost: {dest_ip}\r\nContent-Length: {total_bytes}\r\n\r\n".encode("ascii")
        sock.sendall(header)
        while sent < total_bytes:
            to_send = min(chunk_size, total_bytes - sent)
            sock.sendall(payload[:to_send])
            sent += to_send
            if delay > 0:
                time.sleep(delay)
    return sent


def main() -> None:
    parser = argparse.ArgumentParser(description="UC3 Data Exfiltration simulator with ground_truth logging")
    parser.add_argument("--dest-ip", default="10.0.0.13", help="Destination IP (default: 10.0.0.13)")
    parser.add_argument("--port", type=int, default=80, help="Destination port (default: 80; firewall only allows LAN->ext TCP 80/443)")
    parser.add_argument("--size-mb", type=float, default=15.0, help="Payload size in MB (default: 15.0)")
    parser.add_argument("--duration-sec", type=float, default=0.0, help="Optional spread duration in seconds")
    parser.add_argument("--src-host", default="", help="Source IP/host override")
    parser.add_argument("--gt-file", default=os.environ.get("GROUND_TRUTH_LOG", "/tmp/idps_ground_truth.jsonl"), help="Ground truth output file")
    parser.add_argument("--dry-run", action="store_true", help="Only write ground_truth without sending network traffic")
    args = parser.parse_args()

    episode_id = f"uc3-{uuid.uuid4().hex[:8]}"
    src_host = args.src_host or local_ip()
    total_bytes = int(args.size_mb * 1024 * 1024)
    chunk_size = 65536
    chunks = max(1, (total_bytes + chunk_size - 1) // chunk_size)
    delay = (args.duration_sec / chunks) if args.duration_sec > 0 else 0.0

    start_time = utc_now_iso()
    status = "dry_run"
    sent_bytes = 0

    if not args.dry_run:
        try:
            sent_bytes = send_exfil_tcp(args.dest_ip, args.port, total_bytes, chunk_size=chunk_size, delay=delay)
            status = f"ok:{sent_bytes}B"
        except OSError as exc:
            status = f"error:{exc}"

    end_time = utc_now_iso()
    record = {
        "episode_id": episode_id,
        "uc": "uc3",
        "start_time": start_time,
        "end_time": end_time,
        "src_host": src_host,
        "dest_host": args.dest_ip,
        "action": f"tcp_exfil port={args.port} target_mb={args.size_mb} status={status}",
    }
    append_ground_truth(args.gt_file, record)
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()