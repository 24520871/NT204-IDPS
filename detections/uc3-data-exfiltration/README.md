# UC3 – Data Exfiltration

Kỹ thuật chính: anomaly-based + specification-based. Block: `block_egress` (analyst duyệt). FP control: backup đêm.

## Giả thuyết & dữ liệu đầu vào

* **Giả thuyết:** Máy thuộc vùng DMZ (`10.0.1.0/24`) hoặc LAN (`10.0.2.0/24`) bị xâm nhập và thực hiện tuồn dữ liệu ra ngoài biên mạng (`ext-net`) với tổng dung lượng gửi đi lớn, tỷ lệ dữ liệu gửi đi vượt trội so với dữ liệu nhận về (`out_in_ratio`), hoặc duy trì phiên kết nối bất đối xứng kéo dài.
* **Nguồn log đầu vào:**
  * Index `zeek_dmz`, `zeek_lan` với macro `` `zeek_conn` `` (`conn.log`).
  * Các trường trích xuất chính: `id.orig_h` (`src_ip`), `id.resp_h` (`dest_ip`), `orig_bytes` (`bytes_out`), `resp_bytes` (`bytes_in`), `duration`, `service`, `ts`.
* **Đầu ra & nhãn kiểm thử:**
  * Rule `UC3 - Data Exfiltration` (`technique: anomaly`, `severity: high`, `risk_score: 60`, chạy mỗi 5 phút `*/5 * * * *` trên cửa sổ `-15m` đến `now`) ghi vào index `detections` theo schema chuẩn trong `docs/integration-contract.md` với chuỗi `evidence` dạng `exfil_anomaly: out=<MB>, in=<B>, ratio=<ratio>, max_dur=<s>, conns=<n>, svc=<services>`.
  * Script tấn công `attacks/uc3/run_exfil.py` ghi nhãn episode dương tính vào index `ground_truth`.

## Logic phát hiện & ngưỡng ban đầu

* **Nguồn tham khảo:** Tham khảo mô hình phát hiện truyền dữ liệu bất thường ra ngoài từ Splunk Security Content (*Excessive Outbound Data Transfer*) và chuẩn hóa theo phân vùng mạng nội bộ/quản trị của lab NT204.
* **Điều kiện lọc & tổng hợp trong `.spl`:**
  * Chỉ xét lưu lượng xuất phát từ `10.0.1.0/24` (DMZ) hoặc `10.0.2.0/24` (LAN) và loại trừ lưu lượng nội bộ tới `10.0.1.0/24`, `10.0.2.0/24`, `10.0.9.0/24` (`mgmt-net`).
  * Tổng hợp theo cặp `(orig_ip, resp_ip)` để tính `total_out`, `total_in`, `out_in_ratio = total_out / max(total_in, 1)`, `max_duration` và `conn_count`.
  * Kích hoạt cảnh báo khi thỏa mãn một trong 3 điều kiện ngưỡng ban đầu:
    1. `total_out >= floor` **và** `out_in_ratio >= 5` **và** đích mới
    2. `total_out >= max(2 × floor, 50 MB)` **và** `out_in_ratio >= 3`
    3. `max_duration > 300s` **và** `total_out > 10 MB` **và** `out_in_ratio >= 3`
  * `floor = max(10 MB, p99_bytes_out của host)`, lấy từ `baseline_hosts.csv` theo `src_ip`.
  * Đích mới = cặp `(src_ip, dest_ip)` không có trong `baseline_pairs.csv`. File này hiện chỉ chứa cặp nội bộ nên mọi đích ngoài đều là mới; muốn miễn một đích backup hợp lệ khỏi điều kiện 1 thì thêm dòng cho cặp đó.
* **Giới hạn kỹ thuật:** Khi kẻ tấn công sử dụng HTTPS/TLS để exfiltrate, Zeek chỉ quan sát được metadata tầng kết nối (`conn.log`/`ssl.log`) mà không kiểm tra được nội dung payload; kỹ thuật chia nhỏ dữ liệu (low-and-slow) dưới 10 MB trong mỗi cửa sổ 15 phút có thể lọt ngưỡng ban đầu và sẽ được đánh giá thêm ở giai đoạn tuning.

## Kịch bản kiểm thử & kiểm soát False Positive

* **Kịch bản tấn công (`attacks/uc3/run_exfil.py`):**
  * Chạy từ máy nguồn nội bộ (như VM6 `10.0.2.21` hoặc VM3 `10.0.1.10`) đẩy dữ liệu mô phỏng tới máy đích exfiltration `10.0.0.13` trên VM1, đồng thời ghi sự kiện vào `ground_truth`.
* **Kịch bản lành tính – FP Control:**
  * Backtest trên đoạn traffic lành tính của M3 có tác vụ **backup đêm** (truyền file sao lưu dung lượng lớn) để xác minh không phát sinh cảnh báo nhầm; điều chỉnh lại ngưỡng hoặc thêm ngoại lệ đích backup hợp lệ nếu xuất hiện False Positive.

## Hành động chặn & kết quả đánh giá

* **Playbook chặn:** Thực thi hành động `block_egress` qua Block Agent trên VM2 sau khi **analyst duyệt** cảnh báo trên Splunk.
* **Trạng thái hiện tại:** Đã hoàn thiện `UC3 - Data Exfiltration` (`.spl`), script `run_exfil.py` (kèm `ground_truth`) và tài liệu đặc tả; sẵn sàng chạy nghiệm thu trên VM5 và backtest trên log benign của M3 để chốt ngưỡng cuối cùng.

## Checklist

- [x] Giả thuyết + dữ liệu đầu vào
- [x] SPL
- [ ] Test case đáng ngờ + lành tính (FP control)
- [x] Playbook chặn
- [ ] Kết quả đánh giá