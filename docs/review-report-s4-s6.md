# Báo cáo review và chỉnh sửa code của các thành viên (S2–S6)

Ngày: 2026-12-02. Phạm vi: code của Oceankingdom (S3/S4: Basic, UC1, UC2, `.sig`/`.intel`, benign), MinhKhoa1407 (S4: UC3, UC4) và Ndakoii (S1/S2: ingest, Zeek, UF), được rà soát tĩnh rồi chỉnh trong 3 PR: #7 (fix UC3/UC4), #9 (S5 + S6 + sửa ingest). Tất cả chỉ được kiểm tra tĩnh và bằng unit test cục bộ (mock `nft`); **chưa chạy trên lab thật** (Zeek, Splunk, nftables).

## 0. Quyết định của leader (2026-12-02)

| Quyết định | Người thực hiện |
|---|---|
| Các mục còn mở A–H do **chủ sở hữu tự sửa**; người review chỉ kiểm tra lại. | Oceankingdom (B, C, D, E, F, G, H), MinhKhoa1407 (A) |
| Mục F: **tách `dmz-matrix-violation.spl` thành 2 rule**: risk 40 (DMZ→LAN, LAN→DMZ) và risk 60 (DMZ→ext, web server khởi tạo trái spec); cập nhật `uc5_stage_map.csv` cho hai tên rule mới. | Oceankingdom |
| Mục A: **UC3 dùng baseline p99 theo host** (`p99_bytes_out` trong `baseline_hosts.csv`) và thêm điều kiện đích mới; cần chạy `traffic/baseline_export.spl` trên lab trước. | MinhKhoa1407 |
| Các quy ước còn lại (uc của signature, risk của signature User-Agent, giai đoạn UC5 của DNS tunneling, cách duyệt hàng chờ, quy ước nhánh/PR) **chưa chốt**: giữ như hiện trạng (`uc: basic`, DNS tunneling ở `c2`, duyệt bằng CLI, một nhánh/PR mỗi stage). | Leader |
| Nghiệm thu trên VirtualBox theo [`docs/acceptance-s2-s6.md`](acceptance-s2-s6.md). | Cả nhóm |

## 1. Tóm tắt

| Nhóm | Số mục | Trạng thái |
|---|---|---|
| Lỗi nặng đã sửa | 4 | Đã sửa trong code, chờ xác nhận trên lab |
| Lỗi vừa đã sửa | 3 | Đã sửa, chờ xác nhận trên lab |
| Phát hiện còn mở (chưa sửa) | 11 | Cần chủ sở hữu quyết định |

## 2. Đã sửa

### 2.1 MinhKhoa1407 (UC3, UC4) – PR #7

| # | File | Vấn đề | Sửa |
|---|---|---|---|
| 1 | `attacks/uc3/run_exfil.py`, `attacks/uc4/run_beacon.py` | Mặc định cổng 8080, nhưng firewall chỉ cho LAN→ext TCP 80/443 (Bảng 3.2). Gói bị drop nên Zeek chỉ thấy `S0`, `orig_bytes=0`: UC3 không bao giờ vượt 10 MB. | Mặc định cổng 80. Cần listener cổng 80 trên VM1 (`10.0.0.12`, `10.0.0.13`) và nên chạy từ VM6. |
| 2 | `detections/uc4-c2-beaconing/uc4_c2_beaconing.spl` | Báo nhầm chính traffic benign FP3 (cron update đều mỗi 60 giây tới `10.0.0.11`). Backtest "0 kết quả" sẽ fail. | Loại `10.0.0.11:80/443` (update server). Hard-code IP: đổi IP thì phải sửa rule. |
| 3 | `detections/uc3-data-exfiltration/uc3_data_exfiltration.spl` | `mvjoin(services, ",")` trả null khi conn không có `service` (đúng kịch bản attack), có thể làm `evidence` null. | Bọc `coalesce(..., "unknown")`. |

### 2.2 Oceankingdom (Basic, UC1, UC2, `.sig`/`.intel`) – PR #9

| # | File | Vấn đề | Sửa |
|---|---|---|---|
| 4 | `detections/basic-attack-rules/{port-scan,ssh-brute-force,http-brute-force}.spl` | Loại IP đã chặn bằng `coalesce(src_ip, params)`, nhưng `params` trong audit của Block Agent là JSON object nên không khớp. | `coalesce('params.src_ip', 'params.host_ip', src_ip)`, thêm `props.conf` (`KV_MODE=json`) cho sourcetype audit. |
| 5 | `zeek/site-idps.zeek` | Chưa được `@load` ở đâu, nên signature và intel không bao giờ chạy. Chưa đặt `Site::local_nets`. | Thêm `@load site-idps` vào `local.zeek`; `apply.sh` chép sig/intel/`site-idps.zeek` vào Zeek và `zeekctl deploy`; đặt `Site::local_nets` (10.0.1/2/9.0/24). |
| 6 | Các file `.spl` UC1/UC2/UC3/UC4 (10 file) | Chưa khai báo hành động phản ứng. | Thêm 3 dòng header `# response:`, `# response_action:`, `# response_timeout:` theo Bảng 3.3 (không đổi logic rule). |
| 7 | (thiếu) rule cho signature | Contract có "Signature khớp payload khai thác web" (risk 50) nhưng không rule nào đọc kết quả `.sig`. | Thêm `detections/signature-rules/web-exploit-signature.spl` (đọc cả `signatures.log` lẫn `notice.log`). |

### 2.3 Ndakoii (S1/S2: ingest, Zeek, UF)

| # | File | Vấn đề | Sửa |
|---|---|---|---|
| 8 | `lab/vm2-firewall-zeek/uf/inputs.conf`, app Splunk | Mọi log Zeek vào `zeek_all` với một sourcetype `zeek:json`, trong khi toàn bộ rule truy vấn `zeek_ext/dmz/lan` và macro `TODO_*`. Kết quả: mọi rule trả 0. | `site-idps.zeek` gắn trường `idps_sensor` (tên worker) vào mọi log; `props.conf`/`transforms.conf` định tuyến sang `zeek_ext/dmz/lan`; điền 8 macro (`sourcetype=zeek:json source="*/conn.log"` …); `KV_MODE=json`; thêm index `zeek_all` vào app; `deploy_app.sh` restart Splunk; `apply.sh` chép cấu hình UF và restart. |
| 9 | `lab/vm2-firewall-zeek/{apply.sh,install.sh}`, `lab/lab.env` | Các bước Zeek, UF, Block Agent còn `TODO`. | Hoàn thiện (xem 3.2), thêm `ZEEK_HOME`, `BLOCK_AGENT_ALLOWLIST_EXTRA`. |
| 10 | `docs/s1-s2-handover.md`, README của `zeek/`, `uf/` | Mô tả chưa khớp cấu hình mới. | Cập nhật và thêm các search kiểm tra sau deploy. |

### 2.4 Ground truth (liên quan Oceankingdom và MinhKhoa1407)

- Script bash của Oceankingdom ghi `/tmp/idps_ground_truth.jsonl`; script Python của MinhKhoa1407 ghi `attacks/ucX/ground_truth_ucX.jsonl`; không có input vào Splunk.
- Thống nhất: mọi script đọc `$GROUND_TRUTH_LOG` (mặc định `/tmp/idps_ground_truth.jsonl`). VM5: input `ground_truth` trong app, `props.conf`, script `lab/vm5-splunk/ingest_ground_truth.sh` kiểm tra đủ 7 trường theo contract trước khi nạp.

## 3. Phần mới tôi thêm (không sửa code người khác)

### 3.1 S5 – Prevention & response
Block Agent (HTTPS, token, chỉ nhận IP VM5, 4 action cố định, IPv4 đơn lẻ, `nft` không qua shell, allowlist, audit JSON) + systemd unit + provisioning; alert action `block_agent` (auto chỉ cho Basic + `block_src`, còn lại vào hàng chờ KV), CLI duyệt `response_queue.py`, view `response_queue`; playbook Bảng 3.3 cho Basic và UC1–UC5; `build_app.sh` đọc header `# response:` để gắn alert action và bật suppress 30 phút.

### 3.2 S6 – UC5 và dashboard
Rule UC5 (≥ 3 giai đoạn trong 2 giờ, gộp theo host), lookup `uc5_stage_map`, alert action nhiều hành động (`block_dst,isolate_host,block_src`), script `attacks/uc5/run_uc5_chain.sh`, dashboard `overview` và `nav`, 5 fixture `makeresults` + test đồng bộ.

## 4. Còn mở – chủ sở hữu cần xem

| # | Chủ | Vấn đề | Mức |
|---|---|---|---|
| A | MinhKhoa1407 | UC3 hard-code ngưỡng, không dùng `baseline_hosts.csv` (`p99_bytes_out`) và thiếu điều kiện "đích mới" như BUILD_PLAN. FP2 (backup VM6→VM4, nội bộ) bị rule loại sẵn nên không kiểm tra gì. `total_out > 50MB` đứng một mình báo cả upload hợp lệ. | Vừa |
| B | Oceankingdom | `ssh-brute-force.spl`: `dedup` theo `community_id` gộp `ssh.log` và `conn.log` của cùng kết nối, có thể mất `auth_success`; script dùng `BatchMode=yes` nên Zeek thường không suy ra được mật khẩu sai. Nên đếm kết nối tới cổng 22 theo cặp nguồn–đích. | Vừa |
| C | Oceankingdom | `internal-recon-new-pair.spl`: `new_pair_conns >= 1` báo mọi cặp ngoài seed (7 dòng). Sẽ báo rất nhiều khi chạy thật. | Vừa |
| D | Oceankingdom | `baseline_export.spl` query 2 nhận `RSTO`/`RSTR` làm cặp "hợp lệ": baseline bị nhiễm nếu khung benign lẫn traffic scan. | Thấp |
| E | Oceankingdom | `dns-tunneling-anomaly.spl`: `root_domain` lấy hai nhãn cuối nên mọi `*.lab.test` gộp một root; `max_entropy >= 4.2 AND unique >= 10` có nguy cơ chạm domain dài hợp lệ (FP1); `CNAME` bị tính vào `is_txt_null`; truy vấn qua VM4 sinh thêm alert với `src_ip=10.0.2.10`. | Vừa |
| F | Oceankingdom | `dmz-matrix-violation.spl`: một `risk_score=60` cho mọi vi phạm, trong khi contract tách 40 (vi phạm ma trận) và 60 (web server khởi tạo trái spec). | Thấp |
| G | Oceankingdom | `webapp-exploit.sig`: regex CMDi không có word-boundary (`;category=`, `;id=` khớp); `dst-port == 443` vô nghĩa vì HTTPS mã hóa. | Thấp |
| H | Oceankingdom | `run_uc2_dnstunnel.sh`: cú pháp truyền domain positional cho `dnscat` chưa kiểm chứng; chế độ `iodine` dùng `dnscat.lab.test` gây khó hiểu. | Thấp |
| I | Cả nhóm | Signature User-Agent công cụ (`tool-ua.sig`) chưa có rule vì contract chưa chốt `risk_score`. | Thấp |
| J | Ndakoii | Tên log nơi Zeek ghi kết quả signature (`signatures.log` hay `notice.log`) và tên trường (`sig_id`, `event_msg`, `src_addr`) chưa kiểm chứng. Cần chạy `attacks/basic/run_http_bruteforce.sh --with-sig`. | Cần xác nhận |
| K | Cả nhóm | Giới hạn của UC5: tương quan theo host; chuỗi đi qua host thứ hai bị tách thành hai chuỗi nhỏ. | Ghi trong README |

## 5. Những điều chưa kiểm chứng trên lab (checklist nghiệm thu)

1. `zeekctl check` và `deploy` chạy được; `head -n1 /opt/zeek/spool/logger/conn.log` có `"idps_sensor":"worker-..."`. Cú pháp `Log::default_ext_func` với Zeek 8.0.11 chưa được kiểm chứng, và giả định `Cluster::node` mang tên worker ở nơi `Log::write` chạy.
2. `index=zeek_ext OR zeek_dmz OR zeek_lan | stats count by index, source` có dữ liệu sau khi restart Splunk (định tuyến chỉ áp dụng cho dữ liệu mới).
3. Block Agent: `nft list set inet idps blocked_src` hiện phần tử và hết hạn đúng timeout; `fw_audit` nhận dòng audit; alert action chạy trong Splunk; token và cert được copy sang VM5.
4. Rule signature, UC5 (chạy 5 fixture `makeresults`), dashboard `overview`.
5. Attack UC3/UC4 qua cổng 80 với listener trên VM1; benign 10.0.0.11 không còn báo UC4; UC5 end-to-end bằng `run_uc5_chain.sh`.
6. Bộ test Python: `python -m unittest discover -s lab/vm2-firewall-zeek/block-agent/tests` (25 test) và `-s detections/uc5-multistage/tests` (đồng bộ rule/fixture).

## 6. Quy ước đã áp dụng

- Không đổi logic phát hiện của người khác ngoài các mục ở phần 2; mọi thay đổi trong file của họ nhỏ và có lý do ghi rõ ở trên.
- Commit ngắn một dòng, tiền tố `[Sx]`, không co-author.
