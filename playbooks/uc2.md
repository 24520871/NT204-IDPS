# UC2 – DNS tunneling

| Mục | Nội dung |
|---|---|
| Tín hiệu kích hoạt | Đặc trưng tunneling trên luồng máy trạm ↔ resolver. |
| Hành động chặn (nftables trên VM2) | `block_dst` chặn luồng DNS từ resolver tới IP authoritative của domain tunnel. Sinkhole domain tại resolver là bước thủ công bổ sung. |
| Chế độ | Analyst duyệt |
| Tiêu chí thành công | Phiên tunnel mất kết nối, DNS lành tính vẫn hoạt động. |

## Triển khai
- `dns-tunneling-anomaly.spl`, `dns-direct-egress-spec.spl` (`response: queue`, `block_dst`, 3600 s).
- Chọn dòng có `dest_ip` là IP authoritative ở ngoài (không phải resolver nội bộ) khi duyệt.

## Kiểm chứng
- `dig` tới domain tunnel không còn nhận phản hồi; `dig www.example.com` qua VM4 vẫn trả lời.
- Sinkhole thủ công: thêm `address=/<domain tunnel>/0.0.0.0` vào dnsmasq trên VM4.

## An toàn
- Không duyệt hàng có `dest_ip` là VM4 (resolver): sẽ cắt DNS của cả LAN (VM4 nằm ngoài allowlist mặc định).
- `block_dst` áp dụng toàn mạng cho IP đó.
