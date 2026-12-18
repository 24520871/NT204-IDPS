# Attack scripts – Basic

Kịch bản kiểm thử kích hoạt các rule trong `detections/basic-attack-rules/` và ghi `ground_truth` JSONL theo `docs/integration-contract.md`. **Dùng tool thật** (`nmap`, `hydra`, tùy chọn `nikto`); thiếu tool thì script báo lỗi, không có fallback mô phỏng.

## Danh sách script

| Script | Chạy trên | Tool thật | Rule kích hoạt |
|---|---|---|---|
| [`run_port_scan.sh`](run_port_scan.sh) | VM1 (`10.0.0.10`) | `nmap -sS` (không root: `-sT`) | `Basic - Port Scan` |
| [`run_http_bruteforce.sh`](run_http_bruteforce.sh) | VM1 (`10.0.0.10`) | `hydra` POST `/dvwa/login.php` (+`--with-sig`: `nikto`) | `Basic - HTTP Brute Force` |
| [`run_ssh_bruteforce.sh`](run_ssh_bruteforce.sh) | VM1 (`10.0.0.10`) hoặc VM6 (`10.0.2.21`) | `hydra ssh://` | `Basic - SSH Brute Force` |

Wordlist ở [`attacks/wordlists/`](../wordlists/) (cố ý yếu, chỉ cho lab). SSH brute cần máy đích bật đăng nhập mật khẩu (VM3/VM4 đã cài `openssh-server`).

> **HTTP brute:** DVWA dùng CSRF `user_token` xoay vòng nên `hydra` không xác nhận được mật khẩu đúng; mục đích là sinh lưu lượng brute force thật (POST `/login.php`) để IDS phát hiện, không phải đăng nhập thành công.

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
