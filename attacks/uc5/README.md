# Attack scripts – UC5

Chuỗi multi-stage: exploit -> egress trái spec -> pivot DMZ→LAN -> C2 -> exfil. Dùng lại script đã viết ở S4, không viết lại.

| Vai trò | Lệnh | Giai đoạn |
|---|---|---|
| VM1 (Kali) | `bash attacks/uc5/run_uc5_chain.sh --role vm1` | exploit: payload CMDi/SQLi/path traversal vào DVWA (VM3). In `episode` id. |
| VM3 (web, giả lập đã bị chiếm) | `bash attacks/uc5/run_uc5_chain.sh --role vm3 --episode <id>` | egress + pivot (`attacks/uc1/run_uc1_lateral.sh --mode dmz`), C2 (`attacks/uc4/run_beacon.py` tới `VM1_C2_IP:80`), exfil (`attacks/uc3/run_exfil.py` tới `VM1_UPDATE_IP:80`, 15 MB) |

Tùy chọn: `--stage-delay SEC` (mặc định 60) giữa các giai đoạn, `--gt-file PATH`.

## Ghi chú

- Hai bước chạy ở hai máy (bán tự động): bước exploit không thực sự cho phép thực thi lệnh từ xa trên VM3; vai trò `vm3` mô phỏng kẻ tấn công đã có chỗ đứng trên web server.
- Beacon tới `VM1_C2_IP:80` bị firewall drop (DMZ chỉ được tới `VM1_UPDATE_IP`); rule UC4 vẫn bắt được vì các kết nối `S0` đều đặn. Exfil đi tới `VM1_UPDATE_IP:80` (được phép) nên kết nối hoàn tất và có bytes. Cần listener cổng 80 trên VM1 cho `10.0.0.11`.
- Ground truth: mỗi giai đoạn một dòng `uc5` (`action=uc5_stage_<tên>`, cùng `episode_id`) cộng các dòng `uc1`/`uc3`/`uc4` từ script con. Nạp vào Splunk bằng `lab/vm5-splunk/ingest_ground_truth.sh`.
- Sau khi chạy, đợi vài chu kỳ cron 5 phút rồi kiểm tra `index=detections uc=uc5`.

## Checklist

- [x] Script chuỗi
- [x] Ghi ground_truth
- [ ] Chạy trên lab thật
