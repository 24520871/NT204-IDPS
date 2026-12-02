# Response playbooks

Playbook theo Bảng 3.3 (proposal): mỗi file ghi tín hiệu, hành động, chế độ và tiêu chí thành công.

| Playbook | Chế độ | Hành động | Timeout mặc định |
|---|---|---|---|
| [basic.md](basic.md) | Tự động | `block_src` | 30 phút |
| [uc1.md](uc1.md) | Analyst duyệt | `isolate_host` | 1 giờ |
| [uc2.md](uc2.md) | Analyst duyệt | `block_dst` | 1 giờ |
| [uc3.md](uc3.md) | Analyst duyệt | `block_egress` | 1 giờ |
| [uc4.md](uc4.md) | Analyst duyệt | `block_dst` | 1 giờ |
| [uc5.md](uc5.md) | Analyst duyệt | `block_src` + `isolate_host` + `block_dst` | 1 giờ |

## Cách hoạt động

1. Rule trong `detections/**.spl` khai báo `# response:` (`auto` | `queue`), `# response_action:` và `# response_timeout:`; `scripts/build_app.sh` gắn alert action `block_agent` vào saved search.
2. `auto` (chỉ Basic): alert action gọi Block Agent (VM2) ngay.
3. `queue`: alert action ghi một dòng `pending` vào KV store `pending_actions`; analyst xem ở dashboard **Response Queue** rồi duyệt:
   `python3 $SPLUNK_HOME/etc/apps/idps_lab/bin/response_queue.py approve <request_id> --by <tên>` (hoặc `reject`).
4. Block Agent kiểm tra token, IP nguồn, allowlist, tham số, rồi thêm phần tử có timeout vào nftables set; mọi yêu cầu ghi `fw_audit`.

Hiện thực: `lab/vm2-firewall-zeek/block-agent/`, `splunk/apps/idps_lab/bin/`.
