# Block Agent (VM2)

Dịch vụ Python (chỉ thư viện chuẩn) chạy trên VM2, chỉ nghe ở IP mgmt (`VM2_MGMT_IP:BLOCK_AGENT_PORT`), chỉ nhận yêu cầu HTTPS từ VM5 kèm token.

## API

`POST /v1/action`, header `Authorization: Bearer <token>`, body JSON:

```json
{"action": "block_src", "params": {"src_ip": "10.0.0.50"}, "timeout_s": 1800, "requested_by": "splunk-basic", "reason": "Basic - Port Scan"}
```

| action | params | nft set (`inet idps`) |
|---|---|---|
| `block_src` | `src_ip` | `blocked_src` |
| `block_dst` | `dst_ip` | `blocked_dst` |
| `block_egress` | `src_ip`, `dst_ip` | `blocked_egress` (src . dst) |
| `isolate_host` | `host_ip` | `isolated_hosts` |

Trả về `200 {"result":"ok"}`, `400` (sai tham số), `401` (token), `403` (sai IP nguồn hoặc IP trong allowlist), `500` (nft lỗi). `timeout_s` mặc định 1800, hợp lệ 60–86400.

## An toàn

- Không chạy lệnh tùy ý: chỉ 4 action cố định, tham số là IPv4 đơn lẻ (không CIDR, không loopback/multicast/reserved), `nft` gọi bằng danh sách tham số, không qua shell.
- Allowlist (`BLOCK_AGENT_ALLOWLIST`): mọi IP của VM2, VM5, gateway, cả mgmt-net, cộng `BLOCK_AGENT_ALLOWLIST_EXTRA` trong `lab/lab.env`. Mục trong allowlist không bao giờ bị chặn.
- Chạy bằng user `blockagent` chỉ với `CAP_NET_ADMIN` (xem `block-agent.service`).
- Mọi yêu cầu (kể cả bị từ chối) ghi một dòng JSON vào `/var/log/block-agent/audit.jsonl`; UF đẩy vào index `fw_audit`, sourcetype `idps:blockagent:audit`. Trường: `ts, action, params, requested_by, result, timeout_s, reason`.

## Triển khai

`sudo bash lab/vm2-firewall-zeek/apply.sh` (cũng được gọi từ `install.sh configure`) sẽ: tạo user, sinh token (`/etc/block-agent/token`) và cert tự ký (SAN = IP mgmt) nếu chưa có, ghi `/etc/block-agent/agent.env`, cài unit và restart dịch vụ.

Sau lần đầu, copy sang VM5 (ngoài git):

```bash
# trên VM5 (thư mục app: $SPLUNK_HOME/etc/apps/idps_lab/local/)
scp <vm2>:/etc/block-agent/token     block_agent.token      # chmod 600, owner splunk
scp <vm2>:/etc/block-agent/cert.pem  block_agent_ca.pem
```

## Test

```bash
python -m unittest discover -s lab/vm2-firewall-zeek/block-agent/tests -v
```

Test dùng mock `nft` và server HTTP cục bộ (không cần VM/Splunk). Kiểm tra thật trên VM2 sau khi cài:

```bash
nft list set inet idps blocked_src     # phần tử + thời gian còn lại
tail -f /var/log/block-agent/audit.jsonl
```
