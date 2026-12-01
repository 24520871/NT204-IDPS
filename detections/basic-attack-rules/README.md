# Basic Attack Rules

Các rule cơ bản (ngưỡng thống kê ngắn hạn, cron `*/1 * * * *`, cửa sổ `-5m` chồng lấn) phát hiện quét cổng và dò mật khẩu. Tự động chặn `block_src` với timeout 30 phút ở S5.

## Danh sách rule

| File | Rule | Nguồn log | `risk_score` | `severity` |
|---|---|---|---|---|
| [`port-scan.spl`](port-scan.spl) | `Basic - Port Scan` | `index=zeek_ext` (`zeek_conn`) | 20 | `low` |
| [`http-brute-force.spl`](http-brute-force.spl) | `Basic - HTTP Brute Force` | `index=zeek_ext` (`zeek_http`) | 20 | `low` |
| [`ssh-brute-force.spl`](ssh-brute-force.spl) | `Basic - SSH Brute Force` | `zeek_ssh` / `zeek_conn` (port 22) | 20 | `low` |

## Logic chính & Chống cảnh báo lặp

- **Port Scan:** Đếm `dc(dest_port) >= 15` hoặc `dc(dest_ip) >= 5` kết hợp tỷ lệ trạng thái lỗi (`S0`, `REJ`, `RSTO`, `SH`, `OTH`) `>= 0.6`.
- **HTTP Brute Force:** Bắt cả phản hồi `401`/`403` lẫn `POST` lặp lại (>= 10 lần trong 5 phút) vào endpoint đăng nhập (`/dvwa/login.php`, `auth`, `admin`).
- **SSH Brute Force:** Bắt phiên SSH thất bại từ `ssh.log` hoặc chuỗi kết nối TCP port 22 bị chặn/lỗi trong `conn.log` (`>= 8` lần).
- **Loại trừ IP đã chặn:** Cả 3 rule đều đối chiếu `index=fw_audit` (`action IN ("block_src","isolate_host") result="ok"`) trong 30 phút gần nhất để tránh cảnh báo lặp sau khi Block Agent đã chặn.

## Kịch bản kiểm thử lành tính & đáng ngờ

- **Lành tính (FP control):** Chạy `traffic/run_ext_benign.sh` từ VM1 truy cập bình thường tới `10.0.1.10` (`GET /dvwa/login.php`, User-Agent trình duyệt, không quét nhiều cổng, không gửi chuỗi POST đăng nhập sai liên tiếp).
- **Đáng ngờ (True Positive):** Chạy lần lượt `attacks/basic/run_port_scan.sh`, `attacks/basic/run_http_bruteforce.sh --with-sig` và `attacks/basic/run_ssh_bruteforce.sh` từ VM1.

## Checklist

- [x] `port-scan.spl`
- [x] `http-brute-force.spl`
- [x] `ssh-brute-force.spl`
- [x] Cấu hình alert 1 phút + overlap window (`*/1 * * * *`, `-5m..now`)
- [ ] Kiểm thử với `attacks/basic/` trên lab thật
