# Zeek Intel – IOC của lab

IOC lab gồm IP alias C2/Exfil trên VM1, domain C2, domain gốc DNS tunnel và SHA256 hash mẫu. Định dạng chuẩn Zeek Intel phân tách cột bằng ký tự **TAB (`\t`)**.

## Danh sách IOC trong [`lab-iocs.intel`](lab-iocs.intel)

| Indicator | Type | Mô tả |
|---|---|---|
| `10.0.0.12` | `Intel::ADDR` | VM1 alias C2 server (`VM1_C2_IP`) |
| `10.0.0.13` | `Intel::ADDR` | VM1 alias Exfiltration server (`VM1_EXFIL_IP`) |
| `c2.evil-lab.test` | `Intel::DOMAIN` | Domain C2 giả lập |
| `beacon.evil-lab.test` | `Intel::DOMAIN` | Domain beaconing giả lập |
| `exfil.evil-lab.test` | `Intel::DOMAIN` | Domain đích exfiltration |
| `tun.evil-lab.test` | `Intel::DOMAIN` | Domain gốc DNS tunneling (UC2) |
| `dnscat.lab.test` | `Intel::DOMAIN` | Domain `dnscat2`/`iodine` (UC2) |
| `275a021b...51fd0f` | `Intel::FILE_HASH` | EICAR test SHA256 |
| `6b86b273...875b4b` | `Intel::FILE_HASH` | Hash mẫu kiểm thử nội bộ |

## Kiểm tra định dạng TAB

```bash
awk -F'\t' 'NF!=5 {print "ERR line " NR ": NF=" NF}' zeek/intel/lab-iocs.intel
```

## Triển khai trên VM2

Sao chép vào `/opt/zeek/share/zeek/site/intel/lab-iocs.intel`, nạp `policy/frameworks/intel/seen`, `policy/frameworks/intel/do_notice` và `Intel::read_files` (xem [`../site-idps.zeek`](../site-idps.zeek)), sau đó `sudo /opt/zeek/bin/zeekctl deploy`.

## Checklist

- [x] `lab-iocs.intel`
- [ ] Kiểm thử trên VM2 thật -> `intel.log` / `notice.log`
