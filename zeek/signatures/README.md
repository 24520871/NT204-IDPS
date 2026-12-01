# Zeek signatures (.sig)

Signature payload cho lỗ hổng web DMZ và User-Agent công cụ tấn công.

## Danh sách file

- [`tool-ua.sig`](tool-ua.sig): Phát hiện User-Agent các công cụ dò quét/tấn công (`nmap`, `nikto`, `gobuster`, `dirb`/`dirbuster`, `sqlmap`, `hydra`, `nuclei`, `ffuf`/`wfuzz`, `masscan`).
- [`webapp-exploit.sig`](webapp-exploit.sig): Phát hiện payload khai thác Web DMZ (`10.0.1.10`) gồm Command Injection (CMDi), SQL Injection (SQLi) và Path Traversal trên cả HTTP URI và POST body.

## Triển khai trên VM2

`lab/vm2-firewall-zeek/apply.sh` sao chép `zeek/signatures/*.sig` vào `/opt/zeek/share/zeek/site/signatures/` (hoặc `/opt/zeek/share/zeek/site/`) và nạp qua `@load-sigs` trong `local.zeek` (xem [`../site-idps.zeek`](../site-idps.zeek)), sau đó chạy:

```bash
sudo /opt/zeek/bin/zeekctl check
sudo /opt/zeek/bin/zeekctl deploy
```

## Kiểm thử nhanh

```bash
# Từ VM1 tới VM3 (10.0.1.10)
curl -s -A "sqlmap/1.7" "http://10.0.1.10/dvwa/" >/dev/null
curl -s -X POST "http://10.0.1.10/dvwa/vulnerabilities/exec/" -d "ip=127.0.0.1;id&Submit=Submit" >/dev/null
# Kiểm tra log trên VM2:
grep -E "idps-ua-|idps-web-" /opt/zeek/spool/logger/signatures.log
```

## Checklist

- [x] `webapp-exploit.sig`
- [x] `tool-ua.sig`
- [ ] Kiểm thử trên VM2 thật -> `signatures.log` / `notice.log`
