# Giới hạn của hệ thống

- Zeek không inline, không tự chặn; chặn do nftables sau khi phát hiện, một phần lưu lượng tấn công vẫn lọt qua.
- Tường lửa chỉ chặn được luồng đi qua VM2; dò quét giữa hai máy trong cùng LAN không đi qua tường lửa (cô lập máy trạm VM6 thủ công).
- HTTPS: Zeek chỉ thấy `ssl.log` và số bytes trong `conn.log`, detection exfil dựa trên volume/thời gian.
- `weird.log` chủ yếu là bất thường giao thức không đặc thù, chỉ dùng bổ trợ.
- Feed IOC công khai (abuse.ch) chỉ minh họa nạp IOC tự động, không tính vào đánh giá.
- Độ trễ phát hiện tối thiểu = chu kỳ search + độ trễ ingest.
- Splunk trial 60 ngày / 500 MB/ngày; bản Free không chạy alert/scheduled search.
- Lab cô lập, không có traffic Internet thật.

> Bổ sung các giới hạn phát hiện từng use case sau khi tuning (S8).

## Giới hạn của prevention & response (S5)

- Cô lập (`isolate_host`) chỉ cắt luồng đi qua VM2; dò quét giữa hai máy cùng LAN (VM6 ↔ VM4) không qua tường lửa nên phải cô lập thủ công (ngắt NIC/VM trên hypervisor).
- Chặn xảy ra sau phát hiện: trễ tối thiểu = chu kỳ scheduled search + ingest + (với UC1–UC5) thời gian analyst duyệt; một phần lưu lượng tấn công đã lọt.
- Chỉ Basic rule được chặn tự động (`block_src`, 30 phút); UC1–UC5 luôn qua analyst duyệt.
- `block_dst` áp dụng cho toàn mạng; duyệt nhầm IP dùng chung (ví dụ resolver VM4, update server) gây gián đoạn. Allowlist mặc định chỉ gồm VM2, VM5, gateway, mgmt-net và IP admin bổ sung.
- Block Agent chỉ thao tác trên 4 nftables set có timeout, không có hành động gỡ chặn: lệnh tự hết hạn hoặc gỡ thủ công bằng `nft delete element`.
- Cert/token Block Agent là tự ký/sinh cục bộ cho lab, copy thủ công sang VM5.
