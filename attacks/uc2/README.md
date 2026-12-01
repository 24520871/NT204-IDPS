# Attack scripts – UC2

Kịch bản kiểm thử DNS tunneling kích hoạt `UC2 - DNS Tunneling Anomaly` (và tùy chọn `UC2 - Direct External DNS Specification Violation`), có ghi `ground_truth`.

## Cách sử dụng

```bash
# Chế độ giả lập high-entropy TXT/A queries qua resolver VM4 (10.0.2.10)
bash attacks/uc2/run_uc2_dnstunnel.sh --mode sim --count 25

# Kèm kiểm tra vi phạm đặc tả DNS đi thẳng ra VM1 (10.0.0.10:53)
bash attacks/uc2/run_uc2_dnstunnel.sh --mode sim --direct-dns

# Dùng dnscat2/iodine nếu đã cài trên VM6 và server tương ứng trên VM1
bash attacks/uc2/run_uc2_dnstunnel.sh --mode dnscat2
```

## Checklist

- [x] Script (`run_uc2_dnstunnel.sh`)
- [x] Ghi `ground_truth`
