# UC1 – Lateral movement & internal recon

| Mục | Nội dung |
|---|---|
| Tín hiệu kích hoạt | Kết nối DMZ → LAN ngoài ma trận; host nội bộ dò quét. |
| Hành động chặn (nftables trên VM2) | `isolate_host` chặn mọi luồng liên vùng của host nguồn (trừ mgmt-net). Dò quét giữa hai máy cùng LAN không đi qua tường lửa: cô lập máy bằng thao tác thủ công và nêu rõ đây là giới hạn. |
| Chế độ | Analyst duyệt |
| Tiêu chí thành công | Host nguồn không còn kết nối được tới vùng khác. |

## Triển khai
- `dmz-matrix-violation.spl`, `internal-recon-new-pair.spl` (`response: queue`, `isolate_host`, 3600 s).
- Analyst xem hàng chờ ở dashboard `Response Queue`, duyệt bằng `response_queue.py approve <id>`.

## Kiểm chứng
- Từ host bị cô lập: `curl`/`nc` tới vùng khác đều thất bại (set `isolated_hosts` drop cả hai chiều).
- Dò quét còn lại trong cùng LAN vẫn diễn ra: xử lý thủ công (ngắt NIC/VM6 trên hypervisor).

## An toàn
- Cô lập web server (VM3) cắt dịch vụ web: analyst cân nhắc trước khi duyệt.
- VM5/VM2/gateway không bao giờ bị cô lập (allowlist).
