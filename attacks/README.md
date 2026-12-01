# Attack scripts (`attacks/`)

Các script mô phỏng tấn công phục vụ nghiệm thu phát hiện (S4), kiểm thử ngăn chặn (S5) và đánh giá (S7). Mọi script đều ghi log `ground_truth` JSONL (`/tmp/idps_ground_truth.jsonl` hoặc `$GROUND_TRUTH_LOG`) theo chuẩn trong [`docs/integration-contract.md`](../docs/integration-contract.md).

## Danh mục script đã triển khai (Basic, UC1, UC2)

| Thư mục | Script | Chạy trên VM | Rule kích hoạt |
|---|---|---|---|
| [`basic/`](basic/README.md) | `run_port_scan.sh` | VM1 (`10.0.0.10`) | `Basic - Port Scan` |
| [`basic/`](basic/README.md) | `run_http_bruteforce.sh` | VM1 (`10.0.0.10`) | `Basic - HTTP Brute Force` (+ `--with-sig` cho `.sig`) |
| [`basic/`](basic/README.md) | `run_ssh_bruteforce.sh` | VM1 / VM6 | `Basic - SSH Brute Force` |
| [`uc1/`](uc1/README.md) | `run_uc1_lateral.sh` | VM3 (`--mode dmz`) / VM6 (`--mode lan`) | `UC1 - DMZ Matrix 3.2 Violation`, `UC1 - Internal Recon and New Baseline Pair` |
| [`uc2/`](uc2/README.md) | `run_uc2_dnstunnel.sh` | VM6 (`10.0.2.21`) | `UC2 - DNS Tunneling Anomaly` (+ `--direct-dns` cho spec DNS) |

## Ví dụ chạy nhanh

```bash
# Trên VM1 (EXT)
bash attacks/basic/run_port_scan.sh
bash attacks/basic/run_http_bruteforce.sh --with-sig
bash attacks/basic/run_ssh_bruteforce.sh

# Trên VM3 (DMZ)
bash attacks/uc1/run_uc1_lateral.sh --mode dmz

# Trên VM6 (LAN)
bash attacks/uc2/run_uc2_dnstunnel.sh --mode sim --count 25
```
