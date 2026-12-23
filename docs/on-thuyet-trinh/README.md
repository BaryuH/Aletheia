# Aletheia · Tập nói và bảo vệ trước lớp

**Mở [bộ 22 slide](../../slides/aletheia.pdf) bên cạnh sổ tay của mình.** Khi tập lượt đầu, chỉ nói phần trích dẫn, nhìn vào hình ở chỗ in nghiêng. Lượt sau, đóng lời thoại, thử giải thích lại bằng chính bức ảnh trên màn hình. Phần kỹ thuật và 60 câu phản biện để ôn, không đọc nối vào bài nói.

| Người nói | Sổ tay riêng | Mở thẳng phần thầy hỏi |
|---|---|---|
| Gia Huy | [Mở bài, giảng lại cả ba nhánh, fusion, demo, đánh giá](GIA-HUY.md) | [15 câu hệ thống và thực nghiệm](GIA-HUY.md#thầy-hỏi-em-đáp) |
| Khánh Vi | [Cách lưu JPEG để lại dấu vết](KHANH-VI.md) | [15 câu nén và định vị](KHANH-VI.md#thầy-hỏi-em-đáp) |
| Thành Huy | [Sao chép trong ảnh, độ hạt và cảm biến](THANH-HUY.md) | [15 câu so khớp và nhiễu](THANH-HUY.md#thầy-hỏi-em-đáp) |
| Hưng Hoàng | [Mạng RGB + SRM, học và khoanh vùng](HUNG-HOANG.md) | [15 câu kiến trúc và đánh giá AI](HUNG-HOANG.md#thầy-hỏi-em-đáp) |

## Cầm đồng hồ khi tổng duyệt

Dùng **một đồng hồ từ đầu buổi**, không bấm lại mỗi lần đổi người. Đây là lịch **có demo**, thay cho mốc trên từng tiêu đề trong [kịch bản không demo](../fusion-e009/THUYET-TRINH.md). Mỗi khoảng đã tính cả chỉ hình, chờ khán giả và chuyển lời.

| Giờ trên đồng hồ | Chiếu | Ai nói | Ý cuối để chuyển phần |
|---|---|---|---|
| 00:00–03:00 | 1–4 | Gia Huy | Chỉ có bức ảnh bãi xe trống. Thử đọc dấu của lần lưu ảnh trước. |
| 03:00–06:30 | 5–8 | Khánh Vi | Hai vùng có thể được lưu giống nhau. Nếu nền được chép ngay trong ảnh thì sao? |
| 06:30–11:30 | 9–13 | Thành Huy | Tìm mảnh lặp và dấu cảm biến. Nếu đoạn đường được vẽ mới thì lấy đâu ra bản sao? |
| 11:30–13:45 | 14–15 | Hưng Hoàng | Hai góc nhìn tạo một bản đồ và một điểm AI. Đến lượt gộp với hai bộ dò còn lại. |
| 13:45–14:45 | 16 | Gia Huy | Ảnh hổ bị bỏ sót. Mở đúng ảnh đó để kiểm tra xem AI khoanh chỗ nào. |
| 14:45–19:45 | Web | Gia Huy | Bãi xe → hổ → sân lát gạch → tải kết quả. Vài ảnh chỉ minh họa, cần đo trên cả tập. |
| 19:45–27:00 | 17–22 | Gia Huy | So cùng ảnh, đọc hai loại lỗi, quay lại chuyện chiếc xe. |
| 27:00–30:00 | Giữ 22 | Cả nhóm | Nghe hết câu, trả lời thẳng, đưa một bằng chứng rồi dừng. |

**Nếu chậm:** bỏ phần tải tệp trực tiếp và nói tác dụng của hai tệp trong một câu. Giữ ca hổ ở slide 16, số báo nhầm ở slide 20 và giới hạn ở slide 22. Không đẩy phần hỏi đáp ra ngoài phút 30.

## Một ảnh, bốn cách nhìn

Để tập nói liền mạch, cả nhóm dùng cùng tình huống: một chiếc xe đỏ biến mất. Mỗi người tiếp đúng một ý của bạn trước, không giới thiệu lại đề tài.

- **Vi:** “Em không biết xe ở đâu. Em thử xem đoạn nền ấy có phản ứng với việc nén lại giống phần đường còn lại không.”
- **Thành Huy:** “Nếu người sửa lấy nền ngay bên cạnh, có thể hai chỗ có cùng dấu nén. Em tìm xem có cả cụm vết nứt nào lặp lại không.”
- **Hoàng:** “Nếu người sửa nhờ máy vẽ một mảng đường mới, có thể không còn cụm nào lặp. Em cho mạng học từ những ảnh đã biết vùng bị sửa.”
- **Gia Huy:** “Mỗi cách có thể sai vì một lý do khác nhau. Em muốn biết gộp các điểm lại thì người xem phải kiểm tra thêm bao nhiêu ảnh, và bỏ sót ít đi bao nhiêu.”

Đây là **ba giả thuyết** về một cảnh minh họa. Bản bãi xe trên web được tạo bằng cách chép nền. Không gọi nó là ba ảnh test, cũng không nói mỗi thuật toán chỉ phát hiện đúng một kiểu sửa.

## Tổng duyệt demo trước khi vào lớp

Khởi động theo [hướng dẫn của ứng dụng](../../app/README.md). Xác nhận máy có trọng số **RGB+SRM 256, epoch 9** và hai tệp `autosplice/manipulated/54541_1.jpg`, `comofod/002_F.png` trong bộ test. Ảnh và trọng số không đi kèm sổ tay. Mở sẵn cửa sổ trình chiếu ở slide 16 và cửa sổ web bên cạnh. Chọn cột trùng với giao diện trên máy, **không cần làm cả hai**.

| Mục tiêu | Nếu thấy «Thư viện demo» | Nếu thấy «Ảnh minh họa / Ca benchmark» |
|---|---|---|
| Gợi lại xe đỏ | Bãi xe trống → Xem điểm fusion | Ảnh minh họa → Bản đã sao chép nền để xóa xe → Phân tích ảnh |
| Xem AI ngay cả khi fusion bỏ sót | Hổ giữa cây lá → Định vị bằng AI → Tổng hợp | Ca benchmark → AutoSplice A1 → Phân tích ảnh → DL · Vùng nghi chỉnh sửa |
| So hai bản đồ trên cùng PNG | Sân lát gạch → Tìm dấu sao chép → Vùng AI | Ca benchmark → CoMoFoD 002 → Phân tích ảnh → Sao chép & nhiễu → lớp DL |
| Giữ kết quả | Vùng AI → tải PNG; Tổng hợp → tải JSON | Tải mặt nạ DL (PNG) → Tải báo cáo JSON |

**Nếu không có AI hoặc thiếu ảnh:** đừng giả lập kết quả. Dùng bãi xe nếu có, sau đó chiếu [bảng ca A1 và C2](../fusion-e009/CASES.md). Nói rõ đây là điểm đã lưu; tính trung bình A1 và C2 để minh họa khác biệt giữa điểm gần 0 và không có điểm. Nếu mất mạng, mở các tệp trong repo. Trở lại slide 17.

## Đóng vai thầy khó tính

Một bạn giữ sổ tay, người trả lời chỉ nhìn slide. Với mỗi lượt, người hỏi chọn một số **01–05 (Vừa), 06–10 (Khá), 11–15 (Khó)** trong sổ tay của người trả lời. Chưa đọc đáp án. Đợi bạn nói xong mới dùng dòng **Nếu thầy vặn thêm** để kiểm tra chiều sâu.

1. **Vòng giải thích:** mỗi người trả lời một câu Vừa trong 20 giây, tránh dùng chính thuật ngữ đang được hỏi để giải thích nó.
2. **Vòng đổi vai:** Vi, Thành Huy và Hoàng lần lượt chỉ một hình của mình và chọn một câu Khá cho **Gia Huy**. Gia Huy nói trước, chủ nhánh chỉ sửa một ý còn thiếu. Sau đó mỗi người giải một câu Khá trong phần mình.
3. **Vòng bảo vệ 3 phút:** bốc ba câu Khó, mỗi câu một phút gồm 10 giây hỏi, 35 giây đáp và 15 giây truy vấn. Đổi người hỏi ở lượt sau. Đây là cách tập; không cố trả lời đủ 60 câu trong buổi báo cáo.

**Cách chấm một câu, tối đa 3 điểm:** 1 điểm trả lời đúng trọng tâm ngay câu đầu; 1 điểm chỉ được cơ chế, phép tính hoặc số liệu; 1 điểm nêu được trường hợp kết luận không còn đúng. Trượt ý nào, tập lại ý đó. Mẫu khi chưa kiểm chứng: “Từ bảng này em chỉ kết luận được … Để tách hai nguyên nhân, em sẽ giữ … cố định và chỉ thay …”

## Thống nhất trước khi lên nói

| Dễ nói nhầm | Cách nói có thể bảo vệ |
|---|---|
| “Ảnh gốc” luôn là ảnh thật | Trong bảng độ bền, **gốc** là tệp trước khi nhóm áp biến đổi; có cả ảnh thật lẫn ảnh đã sửa. Khi nói nhãn, dùng **ảnh thật / ảnh sửa**. |
| “Không có điểm tức là 0” | Không có bằng chứng thì bỏ khỏi trung bình. Số 0 là điểm hợp lệ. Không có điểm nào thì không kết luận. |
| “AI khoanh 20% nghĩa là đúng 20%” | Đó là diện tích dự đoán. Muốn biết đúng bao nhiêu phải đối chiếu mặt nạ chuẩn. Fusion không tạo mặt nạ. |
| “Thêm AI tốt hơn” | Trên bốn tập **chưa biến đổi**, AUC quan sát của fusion có AI cao hơn **fusion không AI**. Không suy ra F1 luôn tăng hay fusion luôn thắng AI riêng. |
| “Đã khóa ngưỡng thì chắc chắn test độc lập” | Khóa ngưỡng ngăn chỉnh theo test ở lượt này. CASIA và CoMoFoD đã được xem trước; e009 từng được chọn sau khi xem CocoGlide. |

**Nguồn chung:** [Bảng trên slide](../fusion-e009/RESULTS.md) · [Ngưỡng chính xác](../fusion-e009/locks.json) · [Đếm đúng/sai](../fusion-e009/confusion.csv) · [Phân chia theo ảnh nguồn](../../data/README.md#frozen-benchmark-splits) · [Quy trình biến đổi](../robustness-profiles.md). Dùng e009 khi nói theo slide và demo. e044 là thí nghiệm đối chiếu, không lấy hàng đẹp nhất của mỗi lần chạy để ghép thành một bảng.
