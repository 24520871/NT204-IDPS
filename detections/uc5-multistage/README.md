# UC5 – Multi-Stage Correlation

Tương quan trên index `detections` (không đọc log Zeek trực tiếp): cảnh báo khi **một host tích lũy tín hiệu từ ≥ 3 giai đoạn khác nhau trong 2 giờ** (contract). Tổng `risk_score` ≥ 120 chỉ dùng để xếp hạng.

| File | Rule | `risk_score` | `severity` |
|---|---|---|---|
| [`uc5_multistage_chain.spl`](uc5_multistage_chain.spl) | `UC5 - Multi-Stage Attack Chain` | 100 | `critical` |

## Giai đoạn

Ánh xạ `detection_name` -> giai đoạn nằm ở `splunk/apps/idps_lab/lookups/uc5_stage_map.csv` (lookup `uc5_stage_map`):

| Giai đoạn | Detection |
|---|---|
| `exploit` | `Signature - Web Exploit Payload` |
| `egress` (egress trái spec) | `UC2 - Direct External DNS Specification Violation`; `UC1 - DMZ Matrix 3.2 Violation` khi evidence có `DMZ_TO_EXT_SPEC_VIOLATION` |
| `pivot` (dò quét/pivot) | `UC1 - DMZ Matrix 3.2 Violation` (các loại còn lại), `UC1 - Internal Recon and New Baseline Pair` |
| `c2` | `UC4 - C2 Beaconing Behavior`, `UC4 - C2 IOC Match`, `UC2 - DNS Tunneling Anomaly` |
| `exfil` | `UC3 - Data Exfiltration` |

Basic scan/brute force không thuộc giai đoạn nào theo contract nên không được tính.

## Logic

1. Lấy mọi detection (trừ chính UC5) trong 2 giờ, gán giai đoạn.
2. Thực thể (host) = `dest_ip` nếu là `exploit` (nạn nhân), ngược lại `src_ip`. Nhờ vậy exploit từ kẻ tấn công ngoài và các giai đoạn sau xuất phát từ web server gộp về cùng một host.
3. Mỗi (host, giai đoạn) lấy `risk_score` lớn nhất (nhiều lần cảnh báo chồng lấn của cùng giai đoạn không cộng dồn), `first_seen` nhỏ nhất.
4. Mỗi host: `n_stages = dc(stage)`, `total_risk = sum`, `timeline` sắp theo thời gian (`exploit@10:01:02 > pivot@...`). Báo khi `n_stages >= 3`.
5. Kết quả: `src_ip` = kẻ tấn công (nếu biết từ giai đoạn exploit), `dest_ip` = host nạn nhân; thêm `attacker_ip`, `victim_ip`, `c2_ip` (từ UC4), `total_risk`, `n_stages` để playbook dùng.

Giai đoạn đã hoàn thành trước khi chặn nằm trong `evidence` (`timeline=`), đúng tiêu chí thành công của Bảng 3.3.

## Hành động chặn

`# response: queue`, `# response_action: block_dst,isolate_host,block_src` (playbook [`uc5.md`](../../playbooks/uc5.md)): một kết quả UC5 tạo 3 yêu cầu chờ duyệt, theo thứ tự cắt C2, cô lập web server, chặn kẻ tấn công. Thiếu `c2_ip` thì bỏ riêng yêu cầu `block_dst` (không đoán).

## Giới hạn

- Tương quan theo host: chuỗi chuyển qua host thứ hai (web server pivot sang VM4/VM6 rồi C2 từ host đó) bị tách thành hai chuỗi nhỏ, mỗi chuỗi có thể không đủ 3 giai đoạn.
- `UC2 - DNS Tunneling Anomaly` được xếp vào `c2` (kênh điều khiển qua DNS); đổi trong lookup nếu nhóm chọn khác.
- Phụ thuộc UC1–UC4 và rule signature đã chạy đúng; UC5 không tốt hơn dữ liệu đầu vào.

## Test

- `tests/chain_*.spl`: 5 fixture dùng `makeresults` (chuỗi đầy đủ; 2 giai đoạn; cùng giai đoạn lặp lại; 3 giai đoạn ở 3 host khác nhau; chỉ có Basic). Dòng đầu mỗi file ghi kết quả kỳ vọng. Dán vào Splunk Search để chạy.
- `tests/test_uc5_sync.py`: kiểm fixture không lệch khỏi rule và lookup không trỏ tới rule không tồn tại (`python -m unittest discover -s detections/uc5-multistage/tests`).

## Checklist

- [x] Giả thuyết + dữ liệu đầu vào
- [x] SPL
- [x] Test case đáng ngờ + lành tính (fixture `makeresults`, chờ chạy trên Splunk)
- [x] Playbook chặn (`playbooks/uc5.md`)
- [ ] Chạy end-to-end chuỗi `attacks/uc5/run_uc5_chain.sh` trên lab
- [ ] Kết quả đánh giá (S7)
