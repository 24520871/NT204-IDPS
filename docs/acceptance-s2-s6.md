# Hướng dẫn nghiệm thu S2–S6 trên VirtualBox

Mục tiêu: chạy thực tế những gì mới chỉ được kiểm tra tĩnh. Làm tuần tự; mỗi bước có **kỳ vọng** và **nếu lỗi**. Chụp ảnh các bước đánh dấu 📷 lưu vào `evaluation/evidence/s5-s6/`.

Quy ước: `VM1` Kali (10.0.0.10), `VM2` firewall+Zeek (mgmt 10.0.9.1), `VM3` web (10.0.1.10), `VM4` LAN server (10.0.2.10), `VM5` Splunk (10.0.9.10, host-only 192.168.56.10), `VM6` workstation (10.0.2.21). Lệnh chạy trong thư mục gốc của repo trên từng VM (`git pull` trước).

## 0. Chuẩn bị

1. **Snapshot** cả 6 VM trong VirtualBox (tên `before-s5s6`) để quay lại nếu cấu hình hỏng.
2. Trên VM2, VM5 và các VM tấn công: `git pull` nhánh `main` (đã có PR #9). VM1 cần repo để chạy `attacks/` và `traffic/`; VM3 và VM6 cũng cần (VM3 chạy UC5 vai `vm3`, VM6 chạy benign/UC2).
3. Kiểm tra giờ đồng bộ: `chronyc tracking` trên VM2, VM5 (chênh vài giây là ổn).

## 1. VM5: triển khai app Splunk

```bash
sudo bash lab/vm5-splunk/deploy_app.sh
```

Script build app (`scripts/build_app.sh`), chép vào `/opt/splunk/etc/apps/idps_lab` và **restart Splunk** (cần cho định tuyến index).

**Kỳ vọng:** `Built ... (12 saved searches)`; Splunk Web `http://192.168.56.10:8000` có app **IDPS Lab**; trong Settings → Searches, reports and alerts có 12 saved search (Basic ×3, Signature, UC1 ×2, UC2 ×2, UC3, UC4 ×2, UC5). 📷 danh sách saved search.
**Nếu lỗi:** `build_app.sh` báo thiếu header → xem dòng ERROR; Splunk không khởi động → `sudo -u splunk /opt/splunk/bin/splunk btool check`.

## 2. VM2: áp dụng cấu hình Zeek, UF, Block Agent

```bash
sudo bash lab/vm2-firewall-zeek/apply.sh
```

Làm lần lượt: nạp nftables, chép cấu hình Zeek + `zeekctl check` + `deploy`, chép cấu hình UF + restart, cài và khởi động Block Agent.

**Kỳ vọng và kiểm tra:**
```bash
sudo /opt/zeek/bin/zeekctl status                       # 3 worker + logger + manager + proxy: running
head -n1 /opt/zeek/spool/logger/conn.log                # có "idps_sensor":"worker-ext" (hoặc dmz/lan)
systemctl status block-agent --no-pager                 # active (running)
sudo ss -ltnp | grep 8443                               # nghe tren 10.0.9.1:8443
sudo nft list ruleset | grep -E "blocked_src|isolated_hosts"
```
📷 `zeekctl status`, một dòng `conn.log`, `systemctl status block-agent`.

**Nếu `zeekctl check` lỗi** (có thể xảy ra ở script `site-idps.zeek`): chạy `sudo /opt/zeek/bin/zeekctl diag` và gửi nguyên văn lỗi. Nghi ngờ chính là cú pháp `Log::default_ext_func` hoặc `Cluster::node`. Nếu `idps_sensor` ra `standalone`/rỗng: tên worker không được gắn như kỳ vọng, cần đổi cách gắn tên.
**Nếu Block Agent không chạy:** `journalctl -u block-agent -n 50`.

## 3. Copy token và chứng chỉ sang VM5 (một lần)

Trên VM2 file ở `/etc/block-agent/token` và `/etc/block-agent/cert.pem`. Copy sang VM5 (ví dụ qua `scp`, hoặc dán nội dung), đặt:

```bash
# VM5
U=$(stat -c %U /opt/splunk); D=/opt/splunk/etc/apps/idps_lab/local
sudo install -d -o $U $D
sudo install -m 600 -o $U <token-da-copy> $D/block_agent.token
sudo install -m 644 -o $U <cert-da-copy>  $D/block_agent_ca.pem
```

Thử gọi Block Agent từ VM5:
```bash
TOKEN=$(sudo cat /opt/splunk/etc/apps/idps_lab/local/block_agent.token)
CA=/opt/splunk/etc/apps/idps_lab/local/block_agent_ca.pem
call() { curl -s --cacert $CA -H "Authorization: Bearer $TOKEN" -d "$1" https://10.0.9.1:8443/v1/action; echo; }
call '{"action":"block_src","params":{"src_ip":"10.0.0.50"},"timeout_s":60,"requested_by":"manual","reason":"test"}'   # ok
call '{"action":"block_src","params":{"src_ip":"10.0.9.10"}}'                                                  # 403 allowlisted
call '{"action":"run","params":{"src_ip":"10.0.0.50"}}'                                                        # 400 unknown action
```
Trên VM2: `sudo nft list set inet idps blocked_src` thấy `10.0.0.50 expires ...` và biến mất sau ~60 giây; `tail /var/log/block-agent/audit.jsonl` có 3 dòng (`ok`, `rejected`, `rejected`). 📷 kết quả.

## 4. Kiểm tra ingest và định tuyến index

Sinh ít traffic benign:
```bash
bash traffic/run_ext_benign.sh            # VM1
bash traffic/run_lan_benign.sh --mode once # VM6
```
Trên Splunk Search (đợi 1–2 phút):
```
index=zeek_ext OR index=zeek_dmz OR index=zeek_lan | stats count by index, source
index=zeek_* `zeek_conn` | head 5 | table _time index id.orig_h id.resp_h community_id idps_sensor
```
**Kỳ vọng:** `conn.log` có ở cả ba index; `idps_sensor` khớp tên index (`worker-ext` ↔ `zeek_ext`...); trường `id.orig_h`, `community_id` hiện ra. 📷
**Nếu `index=zeek_ext` rỗng nhưng `index=zeek_all` có dữ liệu:** định tuyến không chạy (kiểm tra Splunk đã restart, và `idps_sensor` có trong log). Nếu trường JSON không tách: kiểm tra `props.conf [zeek:json]` đã vào app.

## 5. Basic rule + chặn tự động (S5)

```bash
bash attacks/basic/run_port_scan.sh           # VM1
```
Đợi 1–2 phút (cron 1 phút). Trên Splunk:
```
index=detections detection_name="Basic - Port Scan" | table _time src_ip dest_ip evidence
index=fw_audit sourcetype="idps:blockagent:audit" | table _time action params.src_ip result timeout_s requested_by
```
**Kỳ vọng:** có detection; có dòng audit `block_src ... ok` với `timeout_s=1800`. Trên VM2: `sudo nft list set inet idps blocked_src` thấy `10.0.0.10`. Chạy lại scan: bị drop (nmap không thấy cổng mở). 📷 detection, audit, nft set.
**Lưu ý:** IP VM1 bị chặn 30 phút; xóa nhanh bằng `sudo nft delete element inet idps blocked_src { 10.0.0.10 }` để làm tiếp.
**Nếu không có detection:** kiểm tra macro (`| search `zeek_conn` ...`) và `index=zeek_ext`; nếu có detection nhưng không chặn: xem log alert action, `index=_internal sourcetype=splunkd component=sendmodalert block_agent` hoặc `$SPLUNK_HOME/var/log/splunk/splunkd.log`.

## 6. Signature và UC1–UC4 (cần analyst duyệt)

Với mỗi mục: chạy script → đợi chu kỳ cron (5 phút với UC, 1 phút với signature) → kiểm tra detection → xem hàng chờ → duyệt.

| Mục | Chạy trên | Lệnh | Kỳ vọng trong `index=detections` |
|---|---|---|---|
| Signature | VM1 | `bash attacks/basic/run_http_bruteforce.sh --with-sig` | `Signature - Web Exploit Payload` |
| UC1 | VM3 | `bash attacks/uc1/run_uc1_lateral.sh --mode dmz` | `UC1 - DMZ Matrix 3.2 Violation`, `UC1 - Internal Recon...` |
| UC2 | VM6 | `bash attacks/uc2/run_uc2_dnstunnel.sh --direct-dns` | `UC2 - DNS Tunneling Anomaly`, `UC2 - Direct External DNS...` |
| UC3 | VM6 | `python3 attacks/uc3/run_exfil.py --dest-ip 10.0.0.11 --port 80 --size-mb 15` | `UC3 - Data Exfiltration` (cần listener cổng 80 trên VM1, `10.0.0.11`) |
| UC4 | VM6 | `python3 attacks/uc4/run_beacon.py --dest-ip 10.0.0.12 --port 80 --count 12 --interval 10` | `UC4 - C2 Beaconing Behavior` |

Chuẩn bị listener trên VM1 (cổng 80 cho `10.0.0.11`, `10.0.0.12`): ví dụ `sudo python3 -m http.server 80 --bind 10.0.0.11` (một cửa sổ, và tương tự cho `.12`).

Signature: nếu không có detection, mở `index=zeek_* (`zeek_signatures` OR `zeek_notice`) | head 20` và **gửi tôi tên log và tên trường thật** (nghi ngờ `signatures.log` vs `notice.log`).

Hàng chờ duyệt (UC1–UC4):
```bash
export SPLUNK_USER=admin SPLUNK_PASSWORD=...   # tren VM5
python3 /opt/splunk/etc/apps/idps_lab/bin/response_queue.py list
python3 /opt/splunk/etc/apps/idps_lab/bin/response_queue.py approve <request_id> --by <ten>
```
**Kỳ vọng:** `list` thấy yêu cầu `pending`; sau `approve`, `fw_audit` có dòng tương ứng, và `sudo nft list set inet idps <set>` trên VM2 có phần tử. 📷 hàng chờ, audit, nft set.
**Cảnh báo an toàn:** UC2 chỉ duyệt khi `dest_ip` là IP authoritative ngoài, **không duyệt VM4 (resolver)**; UC4 không duyệt nếu `dest_ip` là `10.0.0.11`.

## 7. UC5 end-to-end

Kiểm tra logic UC5 trước bằng fixture: dán từng file `detections/uc5-multistage/tests/chain_*.spl` vào Splunk Search, so với dòng đầu file (`chain_positive` → 1 dòng, `n_stages=5`; các file còn lại → 0 dòng). 📷 `chain_positive`.

Chạy chuỗi thật:
```bash
bash attacks/uc5/run_uc5_chain.sh --role vm1                           # VM1: in episode id
bash attacks/uc5/run_uc5_chain.sh --role vm3 --episode <episode_id>    # VM3
```
Đợi vài chu kỳ cron 5 phút. Kiểm tra: `index=detections uc=uc5 | table _time src_ip dest_ip c2_ip n_stages total_risk evidence`; `list` hàng chờ phải có 3 yêu cầu (`block_dst`, `isolate_host`, `block_src`). Duyệt đủ ba, rồi thử kết nối từ VM3 ra ngoài/ra LAN: bị chặn. 📷 dòng UC5 (có `timeline=`), 3 yêu cầu, dashboard.

## 8. Dashboard và ground truth

- Splunk Web → app IDPS Lab → **IDPS Overview**: các panel (chuỗi UC5, theo detection, ingest, hành động chặn, hàng chờ) có dữ liệu. 📷
- Ground truth: chép `/tmp/idps_ground_truth.jsonl` từ VM1/VM3/VM6 sang VM5 (qua máy host hoặc shared folder), rồi
  `sudo bash lab/vm5-splunk/ingest_ground_truth.sh vm1 /duong/dan/file.jsonl`
  và kiểm tra `index=ground_truth | table _time episode_id uc src_host dest_host action`. 📷

## 9. Kết quả cần gửi lại

Gửi cho tôi hoặc ghi vào `evaluation/evidence/s5-s6/`:
1. Kết quả `zeekctl check`/`diag` nếu lỗi (bước 2) và dòng `conn.log` mẫu.
2. Mục nào ở bước 4–7 **không** đạt kỳ vọng, kèm ảnh/log.
3. Tên log và trường thật của signature (bước 6).

Sau đó tôi sẽ sửa các lỗi lộ ra và tick `BUILD_PLAN.md` cho S2, S5, S6.

## Dọn dẹp / quay lại

- Xóa chặn còn lại: `sudo nft flush set inet idps blocked_src` (tương tự `blocked_dst`, `blocked_egress`, `isolated_hosts`).
- Hỏng cấu hình nặng: khôi phục snapshot `before-s5s6`.
