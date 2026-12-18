# NT204 – IDPS dựa trên Zeek và Splunk (Nhóm 7)

Hệ thống phát hiện và ngăn chặn xâm nhập cho lab mô phỏng doanh nghiệp nhỏ (ext / DMZ / LAN / mgmt). Zeek phân tích lưu lượng thụ động, Splunk tiếp nhận/tương quan/cảnh báo, nftables thực thi chặn qua Block Agent.

- Tiến độ: xem [BUILD_PLAN.md](BUILD_PLAN.md)
- Hợp đồng tích hợp: [docs/integration-contract.md](docs/integration-contract.md)
- Kiến trúc: [docs/architecture.md](docs/architecture.md)
- Giới hạn: [docs/limitations.md](docs/limitations.md)
- Chạy đánh giá S7, S8: [docs/run-guide-s7-s8.md](docs/run-guide-s7-s8.md)
- Kịch bản demo: [docs/demo-script.md](docs/demo-script.md)

## Triển khai

1. Dựng 6 VM và mạng: [docs/network-plan.md](docs/network-plan.md), script cài từng máy: [lab/README.md](lab/README.md).
2. Kiểm tra mạng: `bash scripts/verify-s1.sh <vm>`.
3. Áp cấu hình sau mỗi lần `git pull`: `sudo bash lab/vm2-firewall-zeek/apply.sh` (VM2), `sudo bash lab/vm5-splunk/deploy_app.sh` (VM5).
4. Copy token và chứng chỉ của Block Agent sang VM5, nghiệm thu từng phần: [docs/acceptance-s2-s6.md](docs/acceptance-s2-s6.md).
5. Cách phản ứng với cảnh báo: [playbooks/README.md](playbooks/README.md).

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `lab/` | Hướng dẫn và cấu hình cho 6 VM (kali, firewall+zeek, web DMZ, LAN server, Splunk, workstation) |
| `zeek/` | Signature `.sig` và IOC Intel |
| `splunk/apps/idps_lab/` | Splunk app (indexes, macros, savedsearches, dashboards) |
| `detections/` | Basic rules, UC1–UC5 (SPL, README, tests) |
| `attacks/` | Script tấn công có ghi ground truth, evasion |
| `traffic/` | Script sinh traffic lành tính |
| `evaluation/` | Ground truth, SPL đánh giá, kết quả, bằng chứng |
| `playbooks/` | Response playbook |
| `scripts/` | Tiện ích chung |

## Quy ước làm việc
- Nhánh `<stage>/<use-case>-<mô-tả>` (VD `s4/uc2-entropy-rule`), commit bắt đầu bằng `[S4][UC2]`; mỗi PR cần 1 reviewer khác, squash merge. Chi tiết trong `docs/integration-contract.md`.
- Không commit credential, token, pcap hoặc file máy ảo.
- Docs tiếng Việt; code, tên file và tên trường tiếng Anh.
