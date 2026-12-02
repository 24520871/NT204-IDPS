# Signature rules

Detection dựa trên Zeek signature (`zeek/signatures/*.sig`), ghi vào index `detections` với `technique=signature`.

| File | Rule | Nguồn log | `risk_score` | `severity` |
|---|---|---|---|---|
| [`web-exploit-signature.spl`](web-exploit-signature.spl) | `Signature - Web Exploit Payload` | `signatures.log` (`zeek_signatures`) hoặc `notice.log` (`Signatures::*`) | 50 | `high` |

## Logic

- Lấy các lần khớp của `webapp-exploit.sig` (CMDi, SQLi, path traversal): `sig_id` bắt đầu `idps-web-` hoặc chuỗi sự kiện bắt đầu `Web Exploit`.
- Gom theo `src_ip`/`dest_ip`, evidence gồm số lần khớp và danh sách signature.
- Đọc cả `signatures.log` lẫn `notice.log` vì tên log nơi Zeek ghi kết quả signature chưa kiểm chứng trên lab. Rule chỉ cần một trong hai có dữ liệu.
- `uc: basic` vì contract chưa có `uc` riêng cho signature; UC5 coi đây là giai đoạn "exploit".
- Chưa gắn `# response:` vì Bảng 3.3 không có hành động cho tín hiệu này.

## Chưa làm

- Signature User-Agent công cụ (`tool-ua.sig`) chưa có rule vì contract chưa chốt `risk_score` cho tín hiệu này.
- Cần chạy `attacks/basic/run_http_bruteforce.sh --with-sig` trên lab để xác nhận tên log và tên trường (`sig_id`, `event_msg`, `src_addr`).
