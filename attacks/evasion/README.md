# Evasion scripts (S8)

`run_evasion.sh --type <loại>` chạy biến thể cố ý nằm dưới ngưỡng của rule, ghi `ground_truth` với `uc=evasion_<uc gốc>` để `evaluation/spl/metrics.spl` tính recall riêng.

| Loại | Chạy trên | Cách né | Rule bị thử | Thời lượng |
|---|---|---|---|---|
| `slow-scan` | VM1 | 1 cổng mỗi 30 giây | `Basic - Port Scan` | ~15 phút |
| `web-variants` | VM1 | Xuống dòng, `w\hoami`, `UNION/**/SELECT`, `....//` | `Signature - Web Exploit Payload` | vài giây |
| `slow-dns` | VM6 | 1 truy vấn mỗi 2 phút | `UC2 - DNS Tunneling Anomaly` | ~22 phút |
| `split-exfil` | VM6 | 3 phần 8 MB, cách 16 phút | `UC3 - Data Exfiltration` | ~33 phút |
| `jitter-beacon` | VM6 | Chu kỳ 10 giây lệch ±60% | `UC4 - C2 Beaconing Behavior` | ~4 phút |

Kỳ vọng: phần lớn **không bị phát hiện** (recall thấp). Đó là số liệu để viết phần giới hạn, không phải lỗi. Riêng `jitter-beacon` vẫn có thể bị `UC4 - C2 IOC Match` bắt vì IP C2 nằm trong danh sách IOC; xem cột `detections` của `match.spl` để biết rule nào bắt.

Chạy theo lịch: `scripts/run_campaign.sh --phase evasion`.

## Checklist

- [x] Script từng loại
- [ ] Đo trước/sau tuning
