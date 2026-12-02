# UC3 – Data exfiltration

| Mục | Nội dung |
|---|---|
| Tín hiệu kích hoạt | Volume/tỷ lệ bytes ra vượt baseline tới đích lạ. |
| Hành động chặn (nftables trên VM2) | `block_egress` chặn lưu lượng đi ra của host nguồn tới IP đích (cặp src . dst). |
| Chế độ | Analyst duyệt |
| Tiêu chí thành công | Việc truyền dừng; đo lượng bytes đã lọt trước khi chặn. |

## Triển khai
- `uc3_data_exfiltration.spl` (`response: queue`, `block_egress`, 3600 s).
- Lượng đã lọt: đối chiếu `evidence` (out MB) với `conn.log` trước thời điểm chặn.

## Kiểm chứng
- Truyền tiếp từ host tới đích bị drop; host vẫn truy cập được đích khác.
- Ghi lại số bytes đã ra trước khi chặn vào báo cáo S7.

## An toàn
- Chỉ chặn đúng cặp src . dst, không ảnh hưởng host khác.
- Giới hạn: chặn xảy ra sau phát hiện (tối thiểu một chu kỳ search).
