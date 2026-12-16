# Kịch bản demo (~12 phút)

## Trước giờ demo (làm trước 2 giờ 30)

- Chạy `scripts/verify-s1.sh` trên từng VM; `zeekctl status`, `systemctl status block-agent` trên VM2.
- Không chạy tấn công nào từ VM3 trong 2 giờ trước demo, để chuỗi UC5 sạch. Xóa các set chặn trong nftables, từ chối yêu cầu cũ trong hàng chờ.
- Trước demo 15 phút: chạy chuỗi UC5 (VM1 rồi VM3), vì chuỗi và chu kỳ rule mất khoảng 10 phút.
- Mở sẵn: IDPS Overview, Response Queue, terminal VM1, VM2, VM5, VM6.

## Trình diễn

| Phút | Nội dung | Thao tác | Điều cần chỉ ra |
|---|---|---|---|
| 0–2 | Kiến trúc | Sơ đồ topology | Zeek thấy, Splunk quyết định, nftables chặn |
| 2–5 | Basic: chặn tự động | VM1: `bash attacks/basic/run_port_scan.sh`; chờ 1–2 phút; VM2: `sudo nft list set inet idps blocked_src` | Cảnh báo `Basic - Port Scan`, IP bị chặn 30 phút, chạy lại scan không qua |
| 5–9 | UC5: chuỗi nhiều giai đoạn | Dashboard: dòng UC5 với `timeline=`; VM5: `response_queue.py list` rồi `approve` | Nhiều cảnh báo rời ghép thành một chuỗi; analyst duyệt; VM3 bị cô lập |
| 9–11 | Đánh giá | Bảng recall, precision, FPR; so với dòng `evasion_*` | Điểm mạnh và chỗ bị né |
| 11–12 | Giới hạn | `docs/limitations.md` | Chặn sau phát hiện, HTTPS, low-and-slow |

## Phương án dự phòng

- Rule không báo kịp: dùng ảnh trong `evaluation/evidence/`, và chạy fixture `detections/uc5-multistage/tests/chain_positive.spl` để cho thấy logic UC5.
- Block Agent lỗi: chặn tay bằng `sudo nft add element inet idps blocked_src '{ 10.0.0.10 timeout 30m }'`.
- Quay video một lần chạy thành công trước ngày báo cáo.
