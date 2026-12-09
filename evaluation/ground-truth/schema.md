# Ground Truth Schema

Tài liệu mô tả cấu trúc dữ liệu ground truth phục vụ đối chiếu với `index=detections` trong đánh giá S7 (Testing & Evaluation).

## 1. Nguồn dữ liệu & Index Splunk

* **File nguồn:** JSON Lines (`.jsonl`), mỗi dòng là một bản ghi sự kiện (episode tấn công hoặc cửa sổ mẫu âm).
* **Đường dẫn nạp trên VM5:** `/opt/idps/ground_truth` (nạp qua `ingest_ground_truth.sh`).
* **Splunk Index / Sourcetype:** `index=ground_truth`, `sourcetype=idps:groundtruth`[cite: 13].
* **Timestamp sự kiện:** lấy theo trường `start_time` (định dạng ISO-8601 UTC, ví dụ `2026-12-08T15:59:19Z`)[cite: 10, 13].

## 2. Các trường bắt buộc (Episode tấn công)

| Trường | Kiểu | Mô tả | Ví dụ |
| :--- | :--- | :--- | :--- |
| `episode_id` | string | Mã định danh duy nhất của episode (tránh trùng lặp khi `dedup`) | `"ep-uc3-001"` |
| `uc` | string | Use case tương ứng (`"uc1"`, `"uc2"`, `"uc3"`, `"uc4"`, ...) | `"uc3"` |
| `src_host` | string | Host/IP nguồn phát sinh lưu lượng (`10.0.2.21` hoặc hostname)[cite: 10] | `"10.0.2.21"` |
| `dest_host` | string | Host/IP đích (`10.0.0.13`, `10.0.0.12`, ...) | `"10.0.0.13"` |
| `start_time` | string | Thời điểm bắt đầu episode (UTC, `YYYY-MM-DDTHH:MM:SSZ`)[cite: 10] | `"2026-12-08T15:50:00Z"` |
| `end_time` | string | Thời điểm kết thúc episode (UTC, `YYYY-MM-DDTHH:MM:SSZ`)[cite: 10] | `"2026-12-08T15:51:30Z"` |
| `action` | string | Hành động/kịch bản thực thi | `"exfil_ssh"` |

## 3. Quy ước đối chiếu TP / FN / FP / FPR

* **True Positive (`TP`):** Episode trong `ground_truth` có ít nhất 1 alert khớp trên `index=detections` theo `uc`, `src_host` (`src_ip`), và thời gian nằm trong khoảng `[gt_start - 15s, gt_end + 120s]`.
* **False Negative (`FN`):** Episode trong `ground_truth` không có alert nào khớp trong cửa sổ thời gian hợp lệ (`TP = 0, FN = 1`).
* **False Positive (`FP`):** Alert xuất hiện ngoài episode tấn công hợp lệ, bao gồm các khung chạy kịch bản lành tính (`large_backup`, `periodic_cron`, `long_dns`, `parallel_cron_backup_dns`)[cite: 10].
* **Cửa sổ mẫu âm (`N_neg`, `FP_neg`):** Các khung lành tính 15 phút/host không giao nhau với episode tấn công hoặc khung chạy test FP; đếm số cửa sổ có alert nhầm (`FP_neg`) để tính $\text{FPR} = \text{FP}_{\text{neg}} / N_{\text{neg}}$.