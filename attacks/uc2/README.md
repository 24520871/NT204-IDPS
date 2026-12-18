# Attack scripts – UC2

Kịch bản kiểm thử DNS tunneling kích hoạt `UC2 - DNS Tunneling Anomaly` (và tùy chọn `UC2 - Direct External DNS Specification Violation`), có ghi `ground_truth`. **Dùng tool tunnel thật** `iodine` (mặc định) hoặc `dnscat2`; thiếu tool thì báo lỗi.

## Chuẩn bị server (một lần)

Tunnel đi **qua resolver**: VM6 → VM4 (`dnsmasq`) → VM1 (`iodined`). Cần:

1. **VM1:** `sudo bash lab/vm1-kali/install.sh configure` — dựng `iodined` cho `tun.evil-lab.test` ở cổng `5353` (không đụng cổng 53 của INetSim).
2. **VM4:** `sudo bash lab/vm4-lan/install.sh configure` — `dnsmasq` forward riêng zone `tun.evil-lab.test` tới VM1 cổng `5353`.
3. **VM2:** `sudo bash lab/vm2-firewall-zeek/apply.sh` — mở cổng tunnel cho resolver `10.0.2.10 → 10.0.0.10`.

Mật khẩu/cổng/domain tunnel ở `lab/lab.env` (`TUN_*`), hai đầu dùng chung. `iodine`/`iodined` cần `iodine >= 0.7` (hỗ trợ `-p`) và quyền root để tạo interface.

## Cách sử dụng

```bash
# iodine qua resolver VM4, chạy ~90s (cần sudo)
sudo bash attacks/uc2/run_uc2_dnstunnel.sh --mode iodine --duration 90

# dnscat2 thay cho iodine
bash attacks/uc2/run_uc2_dnstunnel.sh --mode dnscat2

# Kèm kiểm tra vi phạm đặc tả DNS đi thẳng ra VM1 (10.0.0.10:53)
sudo bash attacks/uc2/run_uc2_dnstunnel.sh --mode iodine --direct-dns
```

## Checklist

- [x] Script (`run_uc2_dnstunnel.sh`)
- [x] Ghi `ground_truth`
