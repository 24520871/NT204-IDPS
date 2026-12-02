# Splunk app idps_lab

Toàn bộ cấu hình Splunk (indexes, props, transforms, savedsearches, macros, dashboards) lưu dạng app.

## Thành phần

| Thành phần | Vị trí |
|---|---|
| Index, props/transforms (định tuyến Zeek, ground truth), macro | `default/indexes.conf`, `props.conf`, `transforms.conf`, `macros.conf` |
| Saved search | Sinh bởi `scripts/build_app.sh` từ `detections/*/*.spl` (không chỉnh tay) |
| Alert action chặn + hàng chờ duyệt | `bin/block_agent.py`, `bin/response_queue.py`, `default/alert_actions.conf`, `collections.conf` |
| Lookup | `lookups/baseline_*.csv` (S4), `lookups/uc5_stage_map.csv` (S6) |
| Dashboard | `default/data/ui/views/overview.xml` (tổng hợp), `response_queue.xml`; menu `nav/default.xml` |

## Checklist

- [x] default/indexes.conf
- [x] default/macros.conf
- [x] default/savedsearches.conf (sinh bởi `build_app.sh`)
- [x] default/data/ui/views/*.xml
- [x] alert action -> Block Agent
- [ ] Triển khai và kiểm tra trên Splunk VM5 (`lab/vm5-splunk/deploy_app.sh`)
