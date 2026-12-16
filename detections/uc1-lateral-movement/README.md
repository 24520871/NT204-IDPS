# UC1 – Lateral Movement & Internal Recon

Kỹ thuật chính: **Specification-based + Anomaly-based**. Hành động đề xuất: `isolate_host` (analyst duyệt).

## Giả thuyết tấn công

Sau khi khai thác lỗ hổng Web DMZ (`10.0.1.10`) hoặc chiếm quyền máy trạm LAN (`10.0.2.21`), kẻ tấn công thực hiện dò quét các dịch vụ nội bộ (SSH 22, SMB 445, MySQL 3306, RDP 3389...) hoặc kết nối sang vùng mạng không được phép trong Ma trận luồng Bảng 3.2 (`DMZ -> LAN` ngoài `3306`, `DMZ -> EXT` ngoài `10.0.0.11`, hoặc `LAN -> DMZ`).

## Dữ liệu đầu vào

- `index=zeek_dmz`, `index=zeek_lan` với macro `` `zeek_conn` ``.
- Khử trùng lặp theo `community_id` (fallback `uid`) vì luồng đi xuyên qua VM2 (`DMZ <-> LAN`) xuất hiện trên cả hai NIC `enp0s8` và `enp0s9`.
- Bảng cặp kết nối nội bộ hợp lệ `splunk/apps/idps_lab/lookups/baseline_pairs.csv`.

## Logic phát hiện

1. **[`dmz-matrix-violation.spl`](dmz-matrix-violation.spl)** (`specification`, `risk_score=60`, `severity=high`, cron `*/5 * * * *`):
   - `DMZ -> LAN` không phải `(10.0.1.10 -> 10.0.2.10:3306/tcp)`
   - `DMZ -> EXT` không phải `(10.0.1.10 -> 10.0.0.11:80|443/tcp)`
   - `LAN -> DMZ` (bị cấm hoàn toàn theo Bảng 3.2)
2. **[`internal-recon-new-pair.spl`](internal-recon-new-pair.spl)** (`anomaly`, `risk_score=40`, `severity=medium`, cron `*/5 * * * *`):
   - Đối chiếu `(src_ip, dest_ip, dest_port, proto)` nội bộ với `baseline_pairs.csv`.
   - Cảnh báo khi xuất hiện cặp mới (`new_pair_conns >= 1`) hoặc nhiều kết nối thất bại (`REJ`/`S0`, `failed_conns >= 5` hoặc `unique_ports >= 5`).
   - Bỏ qua gateway và địa chỉ broadcast (`10.0.1.255`, `10.0.2.255`): NetBIOS từ Samba trên VM4 từng gây 13 báo nhầm ở S7.

## Kịch bản kiểm thử lành tính & đáng ngờ

- **Lành tính (FP control):**
  - VM3 (`10.0.1.10`) truy vấn MySQL `10.0.2.10:3306/tcp` (DVWA) và kiểm tra update tới `10.0.0.11:80/443`.
  - VM6 (`10.0.2.21`) truy vấn DNS `10.0.2.10:53` và backup SMB `10.0.2.10:445` (có sẵn trong `baseline_pairs.csv`).
- **Đáng ngờ (True Positive):**
  - Chạy `attacks/uc1/run_uc1_lateral.sh` (từ VM3 quét/kết nối `10.0.2.10:22,445` hoặc `10.0.2.21`, hoặc từ VM6 quét intra-LAN sang `10.0.2.10` các cổng mới như `22, 80, 6379, 8080`).

## Checklist

- [x] Giả thuyết + dữ liệu đầu vào
- [x] SPL (`dmz-matrix-violation.spl`, `internal-recon-new-pair.spl`)
- [x] Kịch bản test đáng ngờ + lành tính
- [ ] Nghiệm thu trên lab thật & S5 playbook `isolate_host`
