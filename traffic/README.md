# Benign traffic generators & Baseline

Script sinh traffic lành tính cho LAN, EXT, DMZ kèm 3 kịch bản kiểm soát False Positive (FP control) và truy vấn SPL xuất bảng baseline `p95`/`p99`.

## Thành phần

| File | Chạy trên | Mô tả |
|---|---|---|
| [`run_lan_benign.sh`](run_lan_benign.sh) | VM6 (`10.0.2.21`) | Duyệt web tới INetSim (`10.0.0.10`), DNS qua `VM4` (`10.0.2.10`), kèm FP1, FP2, FP3 |
| [`run_ext_benign.sh`](run_ext_benign.sh) | VM1 (`10.0.0.10`) | Truy cập HTTP bình thường tới Web DMZ (`10.0.1.10`) |
| [`run_dmz_update_benign.sh`](run_dmz_update_benign.sh) | VM3 (`10.0.1.10`) | Cron update check định kỳ tới `10.0.0.11` (FP3 từ DMZ) |
| [`domains_benign.txt`](domains_benign.txt) | — | Danh sách domain chuẩn + domain dài hợp lệ (FP1) |
| [`baseline_export.spl`](baseline_export.spl) | VM5 (Splunk) | Tính `p95`/`p99` theo `src_ip` (`baseline_hosts.csv`) và cặp nội bộ (`baseline_pairs.csv`) |

## 3 kịch bản False Positive (FP) Control

1. **FP1 – DNS dài hợp lệ (kiểm soát FP cho UC2):**
   Truy vấn subdomain dài kiểu CDN/cloud/SPF/DKIM (`d1a2-edge-cache-ap-southeast-1.cdn-provider.lab.test`, `_dmarc...`, `TXT`/`A`) qua resolver `10.0.2.10`. Độ dài lớn nhưng entropy ở mức trung bình thấp và số lượng unique subdomain thấp.
2. **FP2 – Truyền file backup dung lượng lớn định kỳ (kiểm soát FP cho UC3):**
   VM6 đẩy file backup 8 MB lên Samba share nội bộ `//10.0.2.10/public` (VM4, port 445), nằm trong `baseline_pairs.csv`.
3. **FP3 – Cron job kiểm tra cập nhật chu kỳ cố định (kiểm soát FP cho UC4):**
   VM6 và VM3 gửi HTTP GET kiểm tra gói cập nhật đều đặn theo chu kỳ tới `VM1_UPDATE_IP` (`10.0.0.11`), là IP update server hợp lệ theo Ma trận 3.2 và không nằm trong `lab-iocs.intel`.

## Hướng dẫn chạy thu baseline & backtest

```bash
# 1. Trên VM1 (EXT)
bash traffic/run_ext_benign.sh --cycles 5 --interval 15

# 2. Trên VM3 (DMZ)
bash traffic/run_dmz_update_benign.sh --cycles 5 --interval 60

# 3. Trên VM6 (LAN)
bash traffic/run_lan_benign.sh --mode loop --cycles 5 --interval 60
```

Sau khi thu thập xong đoạn benign-only, mở `traffic/baseline_export.spl` trên Splunk Web để chạy và xuất ra `baseline_hosts.csv` và `baseline_pairs.csv` (mẫu khởi tạo đã có sẵn tại `splunk/apps/idps_lab/lookups/`).

## Checklist

- [x] `web-browse` (`run_lan_benign.sh`)
- [x] `dns-queries` + FP1 (`run_lan_benign.sh` + `domains_benign.txt`)
- [x] `cron-update` FP3 (`run_lan_benign.sh` + `run_dmz_update_benign.sh`)
- [x] `nightly-backup` FP2 (`run_lan_benign.sh`)
- [x] `external-benign-visitor` (`run_ext_benign.sh`)
- [x] `baseline_export.spl` + seed CSVs in `splunk/apps/idps_lab/lookups/`
