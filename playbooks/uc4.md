# UC4 – C2 beaconing

| Mục | Nội dung |
|---|---|
| Tín hiệu kích hoạt | Chu kỳ kết nối đều và/hoặc khớp IOC C2. |
| Hành động chặn (nftables trên VM2) | `block_dst` chặn IP C2 cho toàn mạng. |
| Chế độ | Analyst duyệt |
| Tiêu chí thành công | Các lần beacon sau khi chặn đều thất bại. |

## Triển khai
- `uc4_c2_beaconing.spl`, `uc4_c2_ioc_match.spl` (`response: queue`, `block_dst`, 3600 s).
- Khớp IOC (risk 70) nên được ưu tiên duyệt trước.

## Kiểm chứng
- `run_beacon.py` sau khi chặn: mọi lần gửi timeout/`S0`.
- IP update server `10.0.0.11:80/443` đã được loại khỏi rule beaconing (FP control).

## An toàn
- Không duyệt nếu `dest_ip` là update server hợp lệ (`10.0.0.11`) hoặc resolver VM4 (`10.0.2.10`, gặp khi IOC là domain).
- `block_dst` áp dụng toàn mạng.
