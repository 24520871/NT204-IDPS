# Basic (scan, brute force)

| Mục | Nội dung |
|---|---|
| Tín hiệu kích hoạt | Vượt ngưỡng số cổng/host hoặc số lần đăng nhập thất bại từ một IP ngoài. |
| Hành động chặn (nftables trên VM2) | `block_src` chặn IP nguồn bên ngoài, timeout 30 phút (1800 s). |
| Chế độ | Tự động |
| Tiêu chí thành công | Các lần thử tiếp theo từ IP đó không nhận được phản hồi. |

## Triển khai
- `detections/basic-attack-rules/*.spl` (`response: auto`, `response_action: block_src`).
- Alert action `block_agent` gọi Block Agent ngay, không cần duyệt. Chỉ `block_src` + `uc=basic` được phép tự động; mọi trường hợp khác bị ép sang hàng chờ duyệt.

## Kiểm chứng
- Quét lại từ IP đó: kết nối bị drop (conn `S0` ở NIC ext), không còn `SF`/`REJ` mới.
- `fw_audit` có dòng `block_src ... result=ok`.
- Sau 30 phút set tự hết hạn: `nft list set inet idps blocked_src`.

## An toàn
- IP nằm trong allowlist (VM2, VM5, gateway, mgmt-net) bị Block Agent từ chối (`403`).
- Rule loại IP đã bị chặn qua `fw_audit` nên không báo lặp.
