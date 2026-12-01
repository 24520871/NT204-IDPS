# UC2 – DNS Tunneling

Kỹ thuật chính: **Anomaly-based + Specification-based**. Hành động đề xuất: `block_dst` (analyst duyệt).

## Giả thuyết tấn công

Kẻ tấn công thiết lập kênh C2 hoặc tuồn dữ liệu qua DNS (`dnscat2`, `iodine`, hoặc truy vấn DNS mã hóa hex/base32) từ máy trạm LAN (`10.0.2.21`) thông qua DNS resolver nội bộ (`10.0.2.10`) ra authoritative DNS trên VM1 (`tun.evil-lab.test`, `dnscat.lab.test`), hoặc gửi DNS trực tiếp ra ngoài bỏ qua resolver nội bộ.

## Dữ liệu đầu vào

- `index=zeek_lan`, `index=zeek_ext` với macro `` `zeek_dns` `` (và `` `zeek_conn` `` cho vi phạm đặc tả cổng 53).
- Khử trùng lặp theo `(community_id/uid, trans_id, query, qtype_name)` để giữ lại từng truy vấn riêng biệt trong cùng kết nối DNS.
- Bảng ngưỡng host `splunk/apps/idps_lab/lookups/baseline_hosts.csv` (`p99_dns_sub_len`, `p99_dns_entropy`).

## Logic phát hiện

1. **[`dns-tunneling-anomaly.spl`](dns-tunneling-anomaly.spl)** (`anomaly`, `risk_score=50`, `severity=high`, cron `*/5 * * * *`):
   - Tách `subdomain` và `root_domain`, tính độ dài `sub_len` và **Shannon entropy** từng ký tự trong SPL.
   - Đối chiếu với `p99_dns_sub_len` và `p99_dns_entropy` theo từng `src_ip` trong `baseline_hosts.csv` (mặc định fallback `60` và `4.0`).
   - Cảnh báo khi thỏa mãn một trong các điều kiện kết hợp:
     - `unique_subdomains >= 15` và (`avg_entropy > p99` hoặc `max_sub_len > p99`), hoặc
     - `unique_subdomains >= 10`, `txt_null_ratio >= 0.5` (`TXT`/`NULL`/`CNAME`) và `avg_sub_len >= 30`, hoặc
     - `max_entropy >= 4.2` và `unique_subdomains >= 10`.
2. **[`dns-direct-egress-spec.spl`](dns-direct-egress-spec.spl)** (`specification`, `risk_score=40`, `severity=medium`, cron `*/5 * * * *`):
   - Phát hiện host nội bộ (`10.0.1.0/24`, `10.0.2.0/24`) trừ resolver `10.0.2.10` gửi truy vấn UDP/TCP 53 trực tiếp ra ngoài mà không đi qua `10.0.2.10`.

## Kịch bản kiểm thử lành tính (FP control) & đáng ngờ

- **Lành tính (FP1 Control):** `traffic/run_lan_benign.sh --mode fp-dns` truy vấn các domain dài hợp lệ kiểu CDN/cloud/SPF/DKIM trong `traffic/domains_benign.txt`. Số lượng `unique_subdomains` thấp và `avg_entropy` dưới ngưỡng `p99` nên không tạo báo nhầm.
- **Đáng ngờ (True Positive):** `attacks/uc2/run_uc2_dnstunnel.sh` chạy `dnscat2`/`iodine` (nếu đã cài) hoặc tự sinh chuỗi truy vấn `TXT`/`A` dài, entropy cao tới `tun.evil-lab.test` qua `10.0.2.10`.

## Nguồn tham khảo

- Splunk Security Content: *DNS Query Length With High Standard Deviation* / *High Number of Subdomains*.
- Sigma `zeek_dns_tunneling` indicators adapted for pure-SPL Shannon entropy & host `p99` lookup.

## Checklist

- [x] Giả thuyết + dữ liệu đầu vào
- [x] SPL (`dns-tunneling-anomaly.spl`, `dns-direct-egress-spec.spl`)
- [x] Kịch bản test đáng ngờ + lành tính (FP1)
- [ ] Nghiệm thu trên lab thật & S5 playbook `block_dst`
