# Aletheia · Demo giám định ảnh

Từ thư mục gốc repo, dùng Python 3.12 trong môi trường ảo:

```sh
python -m pip install -e ".[app,deep]"
python -m streamlit run app/streamlit_app.py
```

Mở **http://127.0.0.1:8501**. Ứng dụng dùng bộ dò thật trên máy, không gửi ảnh đến API bên ngoài và không ghi ảnh tải lên ra đĩa. Chạy cục bộ; không triển khai trực tiếp như dịch vụ công cộng. Lệnh khởi động dùng cấu hình `.streamlit/config.toml` của repo.

**Thư viện demo** mở từng tình huống riêng. Kéo vạch trên ảnh, dùng phím mũi tên hoặc bấm **Ảnh gốc / So sánh / Đã sửa** để xem thay đổi. Nút chính phân tích **bản đã sửa** và mở thẳng công cụ của tình huống. **Phân tích bản gốc** chấm riêng ảnh đối chứng. Mỗi lần chỉ một ảnh được đưa vào bộ dò, không kèm nhãn hay ảnh còn lại. Có thể phóng to ảnh khi trình chiếu.

**Ảnh của bạn → Phân tích ảnh** nhận một JPEG/PNG một khung hình (≤ 8 MiB, ≤ 1 triệu pixel, mỗi cạnh ≤ 2.048 px). Không tự thu nhỏ hoặc nén lại để phân tích. Chuyển công cụ để xem cùng kết quả, không cần tải lên lần nữa. Trở lại **Ảnh của bạn** để mở lại kết quả hoặc **Xóa khỏi phiên**. Tải lại trang, chọn tệp mới hoặc kết thúc phiên sẽ làm mất quyền truy cập kết quả cũ.

**Các công cụ:** **Tổng hợp** hiển thị điểm fusion, điểm từng bộ dò và báo cáo JSON. **Vùng AI** cho xem và tải mặt nạ. **Phản hồi AI**, **Sao chép** và **Nén JPEG** mỗi trang chỉ hiển thị bản đồ của bộ dò tương ứng. Nút quay lại cạnh tên tệp đưa bạn về đúng tình huống.

**AI:** đặt checkpoint bàn giao `rgb-srm-256-e009.pt` tại `outputs/ai-deep-weights/` hoặc trỏ `ALETHEIA_AI_CHECKPOINT` đến tệp tin cậy rồi khởi động lại. Bộ nạp kiểm tra SHA-256 theo provenance đã công bố. Nếu không có checkpoint mặc định, cài `.[app]` là đủ chạy JPEG và copy–move. AI không có điểm; không dùng model khởi tạo ngẫu nhiên. Không tải checkpoint qua giao diện.

### Kịch bản demo 5 phút

Trước giờ trình bày: mở web và kiểm tra **Vùng AI**. Thư viện chỉ hiện những ca có sẵn trong `data/raw/test/`, không tải dữ liệu từ Internet. Nếu thiếu bản gốc, vẫn phân tích được bản đã sửa. **Bãi xe trống** luôn có sẵn: hai JPEG 352 × 256 được tạo trên máy, không thuộc benchmark. Nút **Tiếp** trên trang kết quả chuyển thẳng sang tình huống kế tiếp theo thứ tự bên dưới.

| Thời gian | Thao tác | Điều cần chỉ cho khán giả |
|---|---|---|
| 0:00–1:00 | **Bãi xe trống → Xem điểm fusion**. | Nền từ ô bên trái đã che xe đỏ. Điểm fusion trả lời *ảnh nào cần xem lại*, chưa trả lời *nhìn vào đâu*. |
| 1:00–3:00 | **Thư viện demo → Hổ giữa cây lá → Định vị bằng AI**. So sánh lớp hồng với ảnh đầu vào, rồi mở **Tổng hợp**. | Các pixel hồng đạt ngưỡng riêng của checkpoint. Ngay cả khi fusion dưới ngưỡng, AI vẫn có thể đánh dấu vùng. |
| 3:00–4:15 | **Thư viện demo → Sân lát gạch → Tìm dấu sao chép**. Chuyển sang **Vùng AI**. | Phân biệt phản hồi cam của bộ dò cổ điển với dự đoán hồng của AI. PNG không có điểm JPEG, không phải điểm 0. |
| 4:15–5:00 | Bấm **Tải mặt nạ PNG**, rồi **Tổng hợp → Tải báo cáo JSON**. | PNG trắng/đen đúng kích thước ảnh; JSON có ngưỡng pixel, số pixel đánh dấu và tổng pixel. Tỷ lệ diện tích không phải IoU hay phần trăm chắc chắn ảnh giả. |

Phương án thay ca thứ hai: **Mèo dưới chăn → Xem phản hồi AI** (CocoGlide C2), rồi so sánh với **Vùng AI** để giải thích tác dụng của ngưỡng pixel.

**Cách đọc:** fusion lấy trung bình các điểm có bằng chứng, so với [ngưỡng validation AutoSplice](../docs/fusion-e009/locks.json) của cấu hình tương ứng (có/không AI). Điểm dưới ngưỡng không chứng minh ảnh thật; ngưỡng này không được hiệu chuẩn riêng cho ảnh tải lên. PNG gốc không có bằng chứng JPEG. Lớp phủ cam là bản đồ của **từng bộ dò**, không phải mặt nạ fusion. Báo cáo JSON chứa điểm, ngưỡng, tên tệp và trạng thái, không chứa pixel hay EXIF.
