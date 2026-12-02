# UC5 – Multi-stage attack chain

| Mục | Nội dung |
|---|---|
| Tín hiệu kích hoạt | Cảnh báo chuỗi (≥ 3 giai đoạn trên các host liên quan). |
| Hành động chặn (nftables trên VM2) | Kết hợp: `block_src` IP kẻ tấn công, `isolate_host` web server DMZ, `block_dst` IP C2. |
| Chế độ | Analyst duyệt |
| Tiêu chí thành công | Chuỗi bị cắt ở giai đoạn đang diễn ra; ghi lại các giai đoạn đã hoàn thành trước khi chặn. |

## Triển khai
- `detections/uc5-multistage/uc5_multistage_chain.spl` (`response: queue`, `response_action: block_dst,isolate_host,block_src`, 3600 s): một kết quả tạo 3 yêu cầu trong hàng chờ, cùng `uc=uc5`; analyst duyệt cả ba.
- Tham số lấy từ `c2_ip` (UC4), `victim_ip` (web server), `attacker_ip` (nguồn exploit); thiếu giá trị nào thì bỏ riêng yêu cầu đó.
- Dashboard `IDPS Overview` có bảng chuỗi UC5; `evidence` chứa `timeline=` các giai đoạn đã xảy ra.

## Kiểm chứng
- Thứ tự duyệt: `block_dst` (cắt C2) → `isolate_host` (web server) → `block_src` (kẻ tấn công).
- Trước khi duyệt, chụp danh sách giai đoạn đã xảy ra từ index `detections` để đưa vào báo cáo.

## An toàn
- Cô lập web server làm gián đoạn dịch vụ: chỉ làm khi chuỗi đã qua giai đoạn pivot.
- Các thao tác phụ thuộc vào 3 yêu cầu được duyệt đủ.
