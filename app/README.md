# Aletheia · Demo giám định ảnh

Từ thư mục gốc repo, dùng Python 3.12 trong môi trường ảo:

```sh
python -m pip install -e ".[app,deep]"
python -m streamlit run app/streamlit_app.py
```

Mở **http://127.0.0.1:8501**. Ứng dụng dùng bộ dò thật trên máy, không gửi ảnh đến API bên ngoài và không ghi ảnh tải lên ra đĩa. Chạy cục bộ; không triển khai trực tiếp như dịch vụ công cộng. Lệnh khởi động dùng cấu hình `.streamlit/config.toml` của repo.

**Demo trước lớp:** chọn **Ảnh minh họa → Bản gốc có xe → Phân tích ảnh**, sau đó chọn bản đã sao chép nền để xóa xe và phân tích lại. Hai JPEG 352 × 256 được tạo trên máy; bản chỉnh sửa chép nền từ ô đỗ bên trái sang ô có xe đỏ. Nhãn tình huống không đi vào phép tính và bộ dò có thể sai. Chọn **Ảnh của bạn** để thử một JPEG/PNG một khung hình (≤ 8 MiB, ≤ 1 triệu pixel, mỗi cạnh ≤ 2.048 px). Không tự thu nhỏ hoặc nén lại để phân tích.

**AI:** đặt checkpoint bàn giao `rgb-srm-256-e009.pt` tại `outputs/ai-deep-weights/` hoặc trỏ `ALETHEIA_AI_CHECKPOINT` đến tệp tin cậy rồi khởi động lại. Bộ nạp kiểm tra SHA-256 theo provenance đã công bố. Nếu không có checkpoint mặc định, cài `.[app]` là đủ chạy JPEG và copy–move. AI không có điểm; không dùng model khởi tạo ngẫu nhiên. Không tải checkpoint qua giao diện.

### Kịch bản demo 5 phút

Trước giờ trình bày: mở web, nạp thử một ảnh và kiểm tra có lớp **DL · Vùng nghi chỉnh sửa**. Nếu có bộ test ở `data/raw/test/`, chọn **Ca benchmark** để dùng ngay ảnh có sẵn; demo không tải dữ liệu từ Internet. Nếu không có, dùng ảnh minh họa hoặc tải ảnh riêng.

| Thời gian | Thao tác | Điều cần chỉ cho khán giả |
|---|---|---|
| 0:00–1:00 | Chọn **Ảnh minh họa → Bản đã sao chép nền để xóa xe → Phân tích ảnh**. | “Điểm fusion trả lời *ảnh nào cần xem lại*, chưa trả lời *nhìn vào đâu*.” |
| 1:00–3:00 | Chọn **Ca benchmark → AutoSplice · Hổ giữa cây lá (A1)**, phân tích. Ở **Đối chiếu vùng ảnh**, so ảnh gốc và lớp **DL · Vùng nghi chỉnh sửa**. | Các pixel hồng đạt ngưỡng pixel riêng của checkpoint. Chỉ vị trí trực tiếp trên ảnh. Ngay cả khi fusion dưới ngưỡng, DL vẫn có thể đánh dấu vùng. Không suy rằng toàn bộ con hổ là phần đã sửa. |
| 3:00–4:15 | Chọn **Ca benchmark → CoMoFoD · Sao chép vùng (002)** và phân tích; đổi lớp từ DL sang **Sao chép & nhiễu**. | Phân biệt vùng hồng do DL dự đoán với cường độ phản hồi cam của bộ dò cổ điển. PNG không có điểm JPEG, không phải điểm 0. |
| 4:15–5:00 | Quay lại lớp DL, bấm **Tải mặt nạ DL (PNG)**, rồi **Tải báo cáo JSON**. | PNG trắng/đen đúng kích thước ảnh; JSON có ngưỡng pixel, số pixel đánh dấu và tổng pixel. Tỷ lệ diện tích không phải IoU hay phần trăm chắc chắn ảnh giả. |

Phương án thay ca thứ hai nếu muốn tập trung vào AI inpainting: **CocoGlide · Inpainting (C2)**. Không thay đổi ngưỡng để làm ví dụ trông đẹp hơn.

**Cách đọc:** fusion lấy trung bình các điểm có bằng chứng, so với [ngưỡng validation AutoSplice](../docs/fusion-e009/locks.json) của cấu hình tương ứng (có/không AI). Điểm dưới ngưỡng không chứng minh ảnh thật; ngưỡng này không được hiệu chuẩn riêng cho ảnh tải lên. PNG gốc không có bằng chứng JPEG. Lớp phủ cam là bản đồ của **từng bộ dò**, không phải mặt nạ fusion. Báo cáo JSON chứa điểm, ngưỡng, tên tệp và trạng thái, không chứa pixel hay EXIF.
