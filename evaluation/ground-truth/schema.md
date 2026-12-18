# Ground Truth Schema

Tài liệu mô tả cấu trúc dữ liệu ground truth phục vụ đối chiếu với `index=detections` trong đánh giá S7 (Testing & Evaluation).

## 1. Nguồn dữ liệu & Index Splunk

* **File nguồn:** JSON Lines (`.jsonl`), mỗi dòng là một bản ghi sự kiện (episode tấn công hoặc cửa sổ mẫu âm).
* **Đường dẫn nạp trên VM5:** `/opt/idps/ground_truth` (nạp qua `ingest_ground_truth.sh`).
* **Splunk Index / Sourcetype:** `index=ground_truth`, `sourcetype=idps:groundtruth`.
* **Timestamp sự kiện:** lấy theo trường `start_time` (định dạng ISO-8601 UTC, ví dụ `2026-12-08T15:59:19Z`).

## 2. Các trường bắt buộc (Episode tấn công)

| Trường | Kiểu | Mô tả | Ví dụ |
| :--- | :--- | :--- | :--- |
| `episode_id` | string | Mã định danh duy nhất của episode (tránh trùng lặp khi `dedup`) | `"ep-uc3-001"` |
| `uc` | string | Use case tương ứng (`"uc1"`, `"uc2"`, `"uc3"`, `"uc4"`, ...) | `"uc3"` |
| `src_host` | string | Host/IP nguồn phát sinh lưu lượng (`10.0.2.21` hoặc hostname) | `"10.0.2.21"` |
| `dest_host` | string | Host/IP đích (`10.0.0.13`, `10.0.0.12`, ...) | `"10.0.0.13"` |
| `start_time` | string | Thời điểm bắt đầu episode (UTC, `YYYY-MM-DDTHH:MM:SSZ`) | `"2026-12-08T15:50:00Z"` |
| `end_time` | string | Thời điểm kết thúc episode (UTC, `YYYY-MM-DDTHH:MM:SSZ`) | `"2026-12-08T15:51:30Z"` |
| `action` | string | Hành động/kịch bản thực thi | `"exfil_ssh"` |

## 3. Quy ước đối chiếu TP / FN / FP / FPR

Cài đặt trong các macro `idps_*` (`splunk/apps/idps_lab/default/macros.conf`), dùng chung cho `match.spl`, `evaluation/spl/metrics.spl` và `latency.spl`.

Mỗi cảnh báo có khoảng luồng `[first_seen, last_seen]` và thời điểm phát hiện `detected_at`. Rule gộp nhiều phút dữ liệu nên `first_seen` có thể thuộc về lần chạy trước; vì vậy đối chiếu theo **khoảng giao nhau**, không theo riêng `first_seen`.

* **TP:** episode có ít nhất 1 cảnh báo cùng `uc`, `src_ip` là máy nguồn của episode, khoảng luồng giao với `[start - 30s, end + 30s]` và `detected_at` nằm trong `[start, end + 600s]` (chu kỳ rule 5 phút + trễ ingest). Episode Basic phải khớp đúng rule của nó (scan, HTTP, SSH). Với UC2, cảnh báo từ resolver VM4 cũng được tính vì VM4 chuyển tiếp truy vấn của VM6.
* **FN:** episode không có cảnh báo nào như trên.
* **FP:** cảnh báo không giao với episode nào (của bất kỳ UC nào) có cùng máy nguồn. Cảnh báo lặp của cùng (rule, nguồn, đích) trong 15 phút gộp thành 1 sự cố; precision = TP / (TP + số sự cố FP).
* **FPR:** `FP_neg / N_neg`, mẫu âm là cửa sổ 15 phút/host có traffic và không giao với episode nào của host đó, gồm cả lúc chạy kịch bản FP.
* **Độ trễ đoạn 1:** `detected_at - start_time`.

Episode `evasion_<uc>` được đối chiếu với rule của `<uc>` và thống kê thành dòng riêng.

Các dòng cùng `episode_id` (UC5 ghi mỗi giai đoạn một dòng) được gộp thành một episode.

## 4. Khoảng cách giữa các lần chạy

Hai lần chạy gần nhau hơn cửa sổ của rule sẽ nằm chung một cảnh báo, không phân biệt được rule bắt lần nào. Cùng một máy nguồn phải chạy cách nhau tối thiểu:

| UC | Cửa sổ rule | Khoảng cách tối thiểu |
|---|---|---|
| Basic | 5 phút | 10 phút, **và tắt Block Agent khi đo** (rule bỏ qua IP vừa bị chặn trong 30 phút, kể cả khi đã gỡ khỏi nftables) |
| UC1, UC2, UC3 | 15 phút | 20 phút |
| UC4 | 30 phút | 35 phút |
| UC5 | 2 giờ | 2 giờ 10 phút |

`scripts/run_campaign.sh` chạy sẵn theo các khoảng cách này.

UC5 phải dùng chung một `--episode` cho cả VM1 và VM3, nếu không một lần chạy bị tính thành hai episode.
