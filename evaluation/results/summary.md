# Tổng kết đánh giá (UC3 & UC4)

> **Cần đo lại.** Các số liệu dưới đây và trong `result*.csv` đo trước khi sửa rule UC1, UC3, UC4 và quy tắc đối chiếu (xem `ground-truth/schema.md`). Không so trực tiếp với kết quả đo sau này: độ trễ cũ tính theo `first_seen`, và các lần chạy UC3, UC4, UC5 cách nhau ngắn hơn cửa sổ của rule.

## File kết quả theo từng UC
* `results-uc3.csv`: Kết quả đánh giá UC3 (`TP = 3`, `FN = 2`, `Recall = 0.6000`, độ trễ trung bình `~0.95s`).
* `results-uc4.csv`: Kết quả đánh giá UC4 (`TP = 0`, `FN = 5`, `Recall = 0.0000`).

## Trước / Sau tuning
* **Trước tuning (baseline):**
  * **UC3:** `TP = 3`, `FN = 2`, `Recall = 0.6000`, độ trễ trung bình `~0.95s`.
  * **UC4:** `TP = 0`, `FN = 5`, `Recall = 0.0000` (cần rà soát lại rule/ngưỡng phát hiện beaconing).
  * **FP & Negative windows (`15m`):** `11` lượt chạy FP (`fp_runs.jsonl`); `N_neg = 5`, `FP_neg = 0`, `FPR = 0.0` (`~/s7_runs/neg_windows_15m.jsonl`).
  * **`index=fw_audit`:** Tổng `3,542` sự kiện (`80` `apparmor`, `3,462` `kernel` khác; `16` sự kiện khớp từ khóa `fw_like_events`).
* **Sau tuning (post-tuning):** `Chưa có dữ liệu` (chưa thực thi lượt đánh giá sau tuning).

## Các chỉ số thực thi nâng cao
* **Latency đoạn 2:** `Chưa có dữ liệu`
* **Latency đoạn 3:** `Chưa có dữ liệu`
* **Lượng traffic/bytes lọt trước khi chặn:** `Chưa có dữ liệu`
* **Tỷ lệ chặn nhầm:** `Chưa có dữ liệu`