# Integration Contract – Hệ thống FLAD DDoS Detection (NT140.R12)

Tài liệu này khóa chặt các chuẩn giao tiếp về **Dữ liệu**, **Mô hình**, **Thuật toán FLAD** và **Định dạng Log**. Toàn bộ code của 3 thành viên (và code sinh bởi AI) bắt buộc phải tuân thủ 100% các quy ước dưới đây để ghép nối không xung đột.

---

## 1. Chuẩn Dữ Liệu Đầu Vào (Data Contract – M2)

Mọi file dữ liệu đã qua tiền xử lý LUCID đều phải lưu dưới định dạng **HDF5 (`.h5`)** và đặt trong thư mục `dataset/` (hoặc `dummy_data/` khi test).

### 1.1. Cấu trúc Dataset bên trong mỗi file `.h5`
Mỗi file `.h5` bắt buộc chứa 2 key chính:
* `X`: Mảng NumPy kiểu **`float32`**, kích thước **`(N, 10, 11)`**
  * `N`: Số lượng luồng mạng (flows).
  * `10`: Số gói tin tối đa xét trong mỗi flow (`max_packets = 10`, cửa sổ thời gian `time_window = 10s`).
  * `11`: Số đặc trưng header của mỗi gói tin theo chuẩn LUCID (đã chuẩn hóa về `[0, 1]` bằng `MinMaxScaler` fit trên tập Train).
* `y`: Mảng NumPy kiểu **`int32`**, kích thước **`(N,)`**
  * `0`: Lưu lượng lành tính (`Benign`).
  * `1`: Lưu lượng tấn công (`DDoS`).

### 1.2. Quy ước đặt tên file dữ liệu
* Dữ liệu từng Client: `client_{id}_train.h5`, `client_{id}_val.h5` (với `id` từ `0` đến `K-1`, ví dụ `client_0_train.h5`).
* Tập kiểm thử chung toàn cục (cân bằng mọi loại tấn công): `global_test.h5`.

---

## 2. Chuẩn Kiến Trúc Mô Hình (Model Contract – M3)

File `models/detector.py` bắt buộc cung cấp 2 hàm khởi tạo trả về đối tượng `tf.keras.Model` đã được `compile` sẵn:

```python
def build_cnn(input_shape: tuple = (10, 11), lr: float = 0.001) -> tf.keras.Model:
    """Kiến trúc 1D-CNN chuẩn của LUCID/FLAD."""
    pass

def build_mlp(input_shape: tuple = (10, 11), lr: float = 0.001) -> tf.keras.Model:
    """Kiến trúc MLP nhẹ (2 hidden layers x 32 neurons, ReLU)."""
    pass