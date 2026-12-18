# Hướng dẫn chạy S7 + S8 trên lab

Lịch dưới đây bắt đầu 08:00 giờ Việt Nam. `--start` của script dùng **giờ UTC** (giờ Việt Nam trừ 7).

| Giờ VN | Việc | Cần người |
|---|---|---|
| 08:00 | Chuẩn bị, chạy `smoke` | Có |
| 08:30 | Kiểm tra từng rule có ra cảnh báo | Có |
| 09:30 → 17:40 | `main`: S7 + evasion + lành tính | Không |
| 18:00 → 03:00 | `uc5`: 5 chuỗi cách nhau 130 phút | Không |
| Hôm sau | Phần chặn, lấy số liệu | Có |

## 1. Chuẩn bị

1. Snapshot các VM. Trên cả 6 VM: lấy đúng nhánh/commit chứa bản sửa.
2. VM2: `sudo bash lab/vm2-firewall-zeek/apply.sh`. VM5: `sudo bash lab/vm5-splunk/deploy_app.sh`.
   - **Tool tấn công thật** (script không có fallback mô phỏng): VM1 cần `nmap`, `hydra`, `iodine` (tùy chọn `nikto`); VM3/VM6 cần `nmap`, `hydra`, `iodine`. Cài: `sudo apt install nmap hydra iodine nikto`.
   - **UC2 tunnel** cần server: `sudo bash lab/vm1-kali/install.sh configure` (iodined trên VM1) và `sudo bash lab/vm4-lan/install.sh configure` (dnsmasq forward zone). Chạy UC2 **bằng `sudo`** (iodine cần tạo tun interface).
3. VM2, sau `apply.sh`: **tắt Block Agent trong lúc đo phát hiện**.
   ```bash
   sudo systemctl stop block-agent
   for s in blocked_src blocked_dst blocked_egress isolated_hosts; do sudo nft flush set inet idps $s; done
   ```
   Lý do: Basic tự chặn VM1, và rule Basic bỏ qua IP vừa bị chặn trong 30 phút (kể cả khi đã gỡ khỏi nftables), nên các lần chạy sau sẽ bị tính là trượt.
4. Đồng hồ: `chronyc tracking` và `date -u` trên VM1, VM3, VM6 lệch nhau dưới 1–2 giây.
5. VM1: `ss -ltn | grep ':80 '` phải có listener (INetSim nghe mọi địa chỉ). Thiếu thì UC3 không gửi được dữ liệu.
6. Tắt chế độ ngủ của máy host.

## 2. Chạy thử (`smoke`, ~20 phút)

Chạy cùng lệnh trên VM1, VM3, VM6 (đổi `--role`), đặt giờ bắt đầu sau hiện tại vài phút:

```bash
bash scripts/run_campaign.sh --role vm1 --start "2026-12-17 01:05" --phase smoke --dry-run   # xem lịch
bash scripts/run_campaign.sh --role vm1 --start "2026-12-17 01:05" --phase smoke
```

Đợi thêm 10 phút rồi kiểm tra trong app IDPS Lab:

```
index=zeek_* | stats count by index, source
index=detections earliest=-1h | stats count, values(src_ip) as src by uc, detection_name
```

| Phải có | Nếu không có |
|---|---|
| Basic (3 rule) | `zeek_ext` thiếu `conn.log`/`http.log`: sensor ext hoặc định tuyến index hỏng |
| UC1 (2 rule) | `zeek_dmz` thiếu `conn.log` |
| `UC2 - DNS Tunneling Anomaly` | `zeek_lan` thiếu `dns.log`: bật promiscuous "Allow All" cho NIC LAN của VM2. Có `dns.log` mà vẫn không ra: chạy rule bằng tay, xem bước nào trả về 0 dòng |
| UC3, UC4 (2 rule) | `index=zeek_all source="*/intel.log"` (cho IOC); chạy rule bằng tay xem lỗi |
| UC5 | Cần ít nhất 3 giai đoạn của VM3 trong `index=detections` |

**Chưa ra đủ thì sửa trước, đừng chạy `main`.**

## 3. Chạy chính thức

Bắt đầu cách `smoke` ít nhất 45 phút, vào phút 00, 15, 30 hoặc 45:

```bash
nohup bash scripts/run_campaign.sh --role vm1 --start "2026-12-17 02:30" --phase main > ~/main.out 2>&1 &
nohup bash scripts/run_campaign.sh --role vm1 --start "2026-12-17 11:00" --phase uc5  > ~/uc5.out 2>&1 &
```

Làm tương tự trên VM3 và VM6 (VM6 không có việc trong `uc5`). Có thể khởi động cả hai lệnh cùng lúc, mỗi lệnh tự chờ tới giờ. UC5 phải bắt đầu **sau 18:00 giờ VN** như trên, để cửa sổ tương quan 2 giờ không dính đợt trước. Thiếu thời gian: thêm `--uc5-rounds 3` trên cả VM1 và VM3 và ghi rõ trong báo cáo.

Không tắt hay khởi động lại VM giữa chừng. Việc đã quá giờ sẽ bị bỏ qua và ghi `BO QUA` trong log.

## 4. Lấy số liệu

1. Chép `~/s7_runs/<phase>-*/gt-<vm>.jsonl` (của `main` và `uc5`, **không** lấy `smoke`) về VM5, rồi nạp:
   `sudo bash lab/vm5-splunk/ingest_ground_truth.sh vm1 <file>`.
2. Chọn time range từ 2 giờ trước giờ bắt đầu `main` đến khi `uc5` xong.
3. Chạy `evaluation/ground-truth/match.spl`, `evaluation/spl/metrics.spl` (3 khối). Các dòng `evasion_*` là kết quả né tránh.
4. Xuất CSV vào `evaluation/results/`, ảnh chụp vào `evaluation/evidence/s7/`. Ghi lại commit đang chạy.

## 5. Phần chặn (có người duyệt)

Bật lại agent: `sudo systemctl start block-agent`. Trên VM5, từ chối các yêu cầu cũ để không lẫn vào số liệu duyệt:

```bash
export SPLUNK_USER=admin SPLUNK_PASSWORD=...
Q=/opt/splunk/etc/apps/idps_lab/bin/response_queue.py
python3 $Q list | awk '$1 ~ /^[0-9a-f]{12}$/ {print $1}' | xargs -r -n1 -I{} python3 $Q reject {} --by cleanup
```

Cảnh báo cùng nguồn–đích bị nén 30 phút, nên đợi 30 phút sau đợt tấn công cuối. Chạy lần lượt từng mục, duyệt, rồi chạy lại tấn công để chứng minh đã bị chặn:

| Thứ tự | Tấn công | Duyệt |
|---|---|---|
| 1 | UC3 (VM6) | `block_egress` |
| 2 | UC4 (VM6) | `block_dst 10.0.0.12` |
| 3 | UC2 `--direct-dns` (VM6) | chỉ duyệt `dst_ip=10.0.0.10`, **không duyệt `10.0.2.10`** |
| 4 | UC1 (VM3) | `isolate_host 10.0.1.10` |
| 5 | Basic port scan (VM1) | tự động |

Mục 3 chặn luôn IP chính của VM1 nên gỡ ngay sau khi chụp ảnh: `sudo nft flush set inet idps blocked_dst`.

Số liệu: `evaluation/spl/latency.spl` khối 2–4. `cleanup` có trạng thái `rejected`, bỏ qua khi đọc khối 2.
