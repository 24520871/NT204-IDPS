# Attack scripts – UC1

Kịch bản kiểm thử kích hoạt các rule `UC1 - DMZ Matrix 3.2 Violation` và `UC1 - Internal Recon and New Baseline Pair` trong `detections/uc1-lateral-movement/`, có ghi `ground_truth`. **Dùng tool thật** `nmap` (`-sS`, không root thì `-sT`); thiếu `nmap` thì báo lỗi.

## Cách sử dụng

```bash
# Chế độ DMZ -> LAN (chạy trên VM3 10.0.1.10)
bash attacks/uc1/run_uc1_lateral.sh --mode dmz

# Chế độ Intra-LAN (chạy trên VM6 10.0.2.21)
bash attacks/uc1/run_uc1_lateral.sh --mode lan
```

## Checklist

- [x] Script (`run_uc1_lateral.sh`)
- [x] Ghi `ground_truth`
