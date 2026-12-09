# Ground truth

Schema + SPL đối chiếu ground_truth với detections.

## Checklist

- [x] schema.md
- [x] match.spl

## Nạp ground truth vào Splunk

Mọi script tấn công (`attacks/**`, cả bash lẫn Python) ghi mỗi episode một dòng JSON vào `$GROUND_TRUTH_LOG` (mặc định `/tmp/idps_ground_truth.jsonl`, hoặc `--gt-file`). Sau khi chạy xong một đợt:

1. Chép file về VM5 (VM1 ở ext-net không tới được VM5: đi qua máy host hoặc shared folder).
2. Trên VM5: `sudo bash lab/vm5-splunk/ingest_ground_truth.sh vm1 /đường/dẫn/file.jsonl`.
3. Kiểm tra: `index=ground_truth | table _time episode_id uc src_host dest_host action`.

App `idps_lab` (`default/inputs.conf`, `props.conf`) theo dõi `/opt/idps/ground_truth`, index `ground_truth`, sourcetype `idps:groundtruth`, thời gian sự kiện = `start_time`. Chỉ nạp file mới; không chạy lại file đã nạp (sẽ trùng episode).
