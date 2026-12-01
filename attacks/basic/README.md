# Attack scripts – Basic

Kịch bản kiểm thử kích hoạt các rule trong `detections/basic-attack-rules/` và ghi `ground_truth` JSONL theo `docs/integration-contract.md`.

## Danh sách script

| Script | Chạy trên | Rule kích hoạt |
|---|---|---|
| [`run_port_scan.sh`](run_port_scan.sh) | VM1 (`10.0.0.10`) | `Basic - Port Scan` |
| [`run_http_bruteforce.sh`](run_http_bruteforce.sh) | VM1 (`10.0.0.10`) | `Basic - HTTP Brute Force` (+ `--with-sig` cho `.sig`) |
| [`run_ssh_bruteforce.sh`](run_ssh_bruteforce.sh) | VM1 (`10.0.0.10`) hoặc VM6 (`10.0.2.21`) | `Basic - SSH Brute Force` |

## Ví dụ chạy

```bash
bash attacks/basic/run_port_scan.sh
bash attacks/basic/run_http_bruteforce.sh --with-sig
bash attacks/basic/run_ssh_bruteforce.sh
```

## Checklist

- [x] Script scan (`run_port_scan.sh`)
- [x] Script brute force (`run_http_bruteforce.sh`, `run_ssh_bruteforce.sh`)
- [x] Ghi `ground_truth` (`episode_id`, `uc`, `start_time`, `end_time`, `src_host`, `dest_host`, `action`)
