# UC4 – C2 Beaconing

Kỹ thuật chính: anomaly-based + signature-based (Intel). Block: `block_dst` (analyst duyệt). FP control: cron update.

## Giả thuyết & dữ liệu đầu vào

* **Giả thuyết:** Host trong vùng DMZ (`10.0.1.0/24`) hoặc LAN (`10.0.2.0/24`) bị cài mã độc và duy trì kênh Command & Control (C2) ra bên ngoài (`10.0.0.12`) thông qua các kết nối lặp lại theo chu kỳ đều đặn với kích thước gói tin ổn định, hoặc kết nối tới IP/domain nằm trong danh sách IOC của hệ thống.
* **Nguồn log đầu vào:**
  * Index `zeek_dmz`, `zeek_lan` với macro `` `zeek_conn` `` (`conn.log`) cho phát hiện hành vi: `id.orig_h`, `id.resp_h`, `id.resp_p`, `orig_bytes`, `ts`.
  * Index `zeek_all` với macro `` `zeek_intel` `` (`intel.log`; Zeek ghi log này ở node manager nên không được định tuyến sang `zeek_dmz`/`zeek_lan`) cho phát hiện chữ ký: `id.orig_h`, `id.resp_h`, `seen.indicator`, `seen.indicator_type`, `ts`.
* **Đầu ra & nhãn kiểm thử:**
  * Hai rule ghi vào index `detections` theo schema chuẩn trong `docs/integration-contract.md`:
    * `UC4 - C2 Beaconing Behavior` (`technique: anomaly`, `severity: high`, `risk_score: 50`, cron `*/5 * * * *`, cửa sổ `-30m` đến `now`, chuỗi `evidence` dạng `c2_beacon: count=<n>, port=<p>, avg_int=<s> (cv=<cv>), regular=<tỷ lệ>, avg_bytes=<b> (cv=<cv>)`).
    * `UC4 - C2 IOC Match` (`technique: signature`, `severity: critical`, `risk_score: 70`, cron `*/5 * * * *`, cửa sổ `-15m` đến `now`, chuỗi `evidence` dạng `c2_intel_match: hits=<n>, indicator=<ind>, type=<type>`).
  * Script tấn công `attacks/uc4/run_beacon.py` ghi nhãn episode dương tính vào index `ground_truth`.

## Logic phát hiện & ngưỡng ban đầu

* **Nguồn tham khảo:** Tham khảo phương pháp phân tích độ biến thiên chu kỳ kết nối (Coefficient of Variation – CV) từ RITA / Splunk Security Content (*Beacon Detection*) kết hợp đối khớp Zeek Intelligence Framework.
* **Điều kiện lọc & tổng hợp trong `.spl`:**
  * **Rule hành vi (`UC4 - C2 Beaconing Behavior`):**
    * Chỉ xét lưu lượng xuất phát từ `10.0.1.0/24` hoặc `10.0.2.0/24` đi ra ngoài các dải nội bộ (`10.0.1.0/24`, `10.0.2.0/24`, `10.0.9.0/24`).
    * Tính khoảng cách thời gian giữa các kết nối liên tiếp (`delta = ts_epoch - prev_ts`) theo nhóm `(orig_ip, resp_ip, resp_p)` với `delta <= 600s`, rồi lấy trung vị `med_interval` (phải `>= 2s`). Khoảng cách là đều nếu lệch không quá 35% so với trung vị.
    * Kích hoạt cảnh báo khi thỏa đồng thời: số khoảng cách đều `beacon_count >= 8`, tỷ lệ khoảng cách đều `regular_ratio >= 0.8` và hệ số biến thiên kích thước gửi `size_cv = stdev_bytes / avg_bytes <= 0.35`.
  * **Rule chữ ký (`UC4 - C2 IOC Match`):**
    * Lọc các kết nối xuất phát từ `10.0.1.0/24` hoặc `10.0.2.0/24` khớp trực tiếp với indicator trong `intel.log` và tổng hợp số lần khớp (`hit_count`), danh sách `indicators` và `indicator_types`.
    * Bỏ qua IOC của đích exfil (`10.0.0.13`, `exfil.evil-lab.test`): không phải C2, nếu tính sẽ khiến UC5 đếm một lần exfil thành hai giai đoạn.
    * IOC dạng domain có `dest_ip` là resolver VM4: **không duyệt** `block_dst` cho `10.0.2.10`.
* **Giới hạn kỹ thuật:** Mã độc sử dụng mức jitter ngẫu nhiên cao (trên khoảng 35%), chu kỳ ngủ dài hơn 600 giây hoặc xoay vòng liên tục nhiều hạ tầng C2 ngoài danh sách IOC sẽ làm giảm khả năng bắt bằng rule hiện tại.

## Kịch bản kiểm thử & kiểm soát False Positive

* **Kịch bản tấn công (`attacks/uc4/run_beacon.py`):**
  * Chạy từ máy nguồn nội bộ (như VM6 `10.0.2.21` hoặc VM3 `10.0.1.10`) gửi các gói beacon định kỳ tới máy chủ C2 giả lập `10.0.0.12` trên VM1, đồng thời ghi sự kiện vào `ground_truth`.
* **Kịch bản lành tính – FP Control:**
  * Backtest trên đoạn traffic lành tính của M3 có tác vụ **cron update** định kỳ để đảm bảo không sinh cảnh báo nhầm; nếu xuất hiện False Positive, tinh chỉnh lại `beacon_count`, `regular_ratio`, `size_cv` hoặc loại trừ đích cập nhật hợp lệ.

## Hành động chặn & kết quả đánh giá

* **Playbook chặn:** Thực thi hành động `block_dst` qua Block Agent trên VM2 sau khi **analyst duyệt** cảnh báo để chặn kết nối tới máy chủ C2.
* **Trạng thái hiện tại:** Đã hoàn thiện 2 truy vấn `.spl` của UC4, script `run_beacon.py` (kèm `ground_truth`) và tài liệu đặc tả; sẵn sàng chạy nghiệm thu trên VM5 và backtest trên log benign của M3 để chốt ngưỡng cuối cùng.

## Checklist

- [x] Giả thuyết + dữ liệu đầu vào
- [x] SPL
- [ ] Test case đáng ngờ + lành tính (FP control)
- [x] Playbook chặn
- [ ] Kết quả đánh giá