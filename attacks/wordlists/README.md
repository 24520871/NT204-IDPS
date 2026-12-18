# Wordlists (chỉ dùng cho lab cô lập)

Mật khẩu/username yếu dùng cho `hydra` ở các script brute force. **Cố ý yếu, chỉ cho lab.**

| File | Dùng ở |
|---|---|
| `usernames.txt` | SSH brute (`run_ssh_bruteforce.sh`) |
| `passwords.txt` | SSH brute, HTTP brute (`run_http_bruteforce.sh`) |

Số dòng của file là số lần thử; `action` trong `ground_truth` ghi lại số này.
Muốn đổi khối lượng tấn công thì sửa file hoặc truyền `--passwords PATH`.
