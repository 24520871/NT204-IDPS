# Giới hạn của hệ thống

- Zeek không inline, không tự chặn; chặn do nftables sau khi phát hiện, một phần lưu lượng tấn công vẫn lọt qua.
- Tường lửa chỉ chặn được luồng đi qua VM2; dò quét giữa hai máy trong cùng LAN không đi qua tường lửa (cô lập máy trạm VM6 thủ công).
- HTTPS: Zeek chỉ thấy `ssl.log` và số bytes trong `conn.log`, detection exfil dựa trên volume/thời gian.
- `weird.log` chủ yếu là bất thường giao thức không đặc thù, chỉ dùng bổ trợ.
- Feed IOC công khai (abuse.ch) chỉ minh họa nạp IOC tự động, không tính vào đánh giá.
- Độ trễ phát hiện tối thiểu = chu kỳ search + độ trễ ingest.
- Splunk trial 60 ngày / 500 MB/ngày; bản Free không chạy alert/scheduled search.
- Lab cô lập, không có traffic Internet thật.

## Giới hạn phát hiện theo từng use case

Suy ra từ logic và ngưỡng của rule; số liệu thực tế lấy từ các dòng `evasion_*` sau khi chạy S8.

| Nhóm | Bị né khi | Dễ báo nhầm khi |
|---|---|---|
| Basic | Quét dưới 15 cổng trong 5 phút; đổi nhiều IP nguồn. IP vừa bị chặn được bỏ qua 30 phút | Người dùng gõ sai mật khẩu nhiều lần |
| Signature web | Viết biến đổi payload (xuống dòng, `w\hoami`, `UNION/**/SELECT`, `....//`); HTTPS | Tham số hợp lệ như `;id=` |
| UC1 | Chỉ dùng cặp máy/cổng có sẵn trong `baseline_pairs.csv` | Dịch vụ nội bộ mới chưa thêm vào baseline (chỉ 1 kết nối là báo) |
| UC2 | Dưới 10 subdomain trong 15 phút; nhãn ngắn, entropy thấp | CDN/cloud sinh nhiều tên dài ngẫu nhiên |
| UC3 | Dưới 10 MB trong 15 phút cho mỗi đích; chia ra nhiều đích | Upload lớn hợp lệ ra ngoài: hiện mọi đích ngoài đều bị coi là mới |
| UC4 | Chu kỳ lệch trên khoảng 35%, dài hơn 10 phút, hoặc C2 ngoài danh sách IOC | Phần mềm tự kiểm tra cập nhật đều đặn tới máy khác `10.0.0.11` |
| UC5 | Chuỗi kéo dài quá 2 giờ hoặc chuyển qua host khác; một giai đoạn bị rule con bỏ sót | Báo lặp mỗi 5 phút khi chuỗi còn trong cửa sổ |

## Giới hạn của phần đánh giá

- Tấn công do script sinh trong lab, nhóm vừa viết rule vừa viết tấn công: recall trên lab không đại diện cho thực tế.
- Kịch bản backup lành tính (FP2) là 8 MB nội bộ, bị rule UC3 loại sẵn, nên chưa kiểm tra được báo nhầm với upload lớn ra ngoài.
- Chưa đo lượng traffic lọt trước khi chặn, và thời gian từ lúc duyệt tới lúc rule có hiệu lực của UC1–UC5.

## Giới hạn của prevention & response (S5)

- Cô lập (`isolate_host`) chỉ cắt luồng đi qua VM2; dò quét giữa hai máy cùng LAN (VM6 ↔ VM4) không qua tường lửa nên phải cô lập thủ công (ngắt NIC/VM trên hypervisor).
- Chặn xảy ra sau phát hiện: trễ tối thiểu = chu kỳ scheduled search + ingest + (với UC1–UC5) thời gian analyst duyệt; một phần lưu lượng tấn công đã lọt.
- Chỉ Basic rule được chặn tự động (`block_src`, 30 phút); UC1–UC5 luôn qua analyst duyệt.
- `block_dst` áp dụng cho toàn mạng; duyệt nhầm IP dùng chung (ví dụ resolver VM4, update server) gây gián đoạn. Allowlist mặc định chỉ gồm VM2, VM5, gateway, mgmt-net và IP admin bổ sung.
- Block Agent chỉ thao tác trên 4 nftables set có timeout, không có hành động gỡ chặn: lệnh tự hết hạn hoặc gỡ thủ công bằng `nft delete element`.
- Cert/token Block Agent là tự ký/sinh cục bộ cho lab, copy thủ công sang VM5.
