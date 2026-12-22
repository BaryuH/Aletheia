# Kết quả và thảo luận: fusion có giúp phát hiện ảnh chỉnh sửa?

Trên ảnh gốc, thêm AI vào fusion làm AUC tăng ở cả bốn tập, nhưng **không có một cấu hình tốt nhất cho mọi tập và mọi chỉ số**. AI chạy riêng tốt hơn fusion trên AutoSplice; trên CoMoFoD, copy–move chạy riêng đạt F1 cao hơn fusion. Các kết luận dưới đây là về **phân loại ở mức ảnh**, không phải định vị điểm ảnh.

## Thiết kế đánh giá

Đánh giá 9.821 ảnh test: CASIA 7.601, AutoSplice 876, CoMoFoD 320 và CocoGlide 1.024. Mỗi ảnh được chấm nguyên bản và sau sáu biến đổi độc lập trên cùng `sample_id`: tổng cộng 68.747 lượt, **không phải 68.747 ảnh độc lập**. So sánh ba bộ phát hiện (JPEG, copy–move, AI RGB+SRM epoch 9) với hai cấu hình fusion (không AI và có AI). Fusion lấy trung bình các module trả về điểm; không học trọng số. Module không đủ bằng chứng không tham gia trung bình, khác với module cho điểm 0.

Ngưỡng quyết định được khóa trước khi chấm test và không đổi sau biến đổi. CocoGlide dùng ngưỡng chuyển từ AutoSplice. AUC đo khả năng xếp ảnh giả cao hơn ảnh thật; F1 đo chất lượng quyết định ở ngưỡng đã khóa, phụ thuộc tỷ lệ ảnh giả. Xem [ngưỡng từng phương pháp](locks.json) và [quy trình biến đổi](../robustness-profiles.md).

## 1. Ảnh nguyên bản

![Hình 1. AUC và F1 trên ảnh gốc của năm phương pháp; JPEG không có điểm cho PNG nguyên bản.](baseline-metrics.svg)

*Hình 1. Cùng một split test trong mỗi dataset. Ô trống dữ liệu không phải điểm 0. [Số liệu gốc, gồm accuracy và độ phủ](baseline.csv).*

- **AutoSplice:** AI riêng đạt AUC **0,860**, F1 **0,800**; fusion có AI đạt **0,659** và **0,785**. Ở ngưỡng riêng của mỗi phương pháp, fusion bỏ sót ít ảnh giả hơn (18 thay vì 138 trên 535 ảnh giả), nhưng báo nhầm nhiều ảnh thật hơn (265 thay vì 61 trên 341 ảnh thật). Vì vậy recall cao hơn không đồng nghĩa bộ phát hiện tốt hơn.
- **CoMoFoD:** JPEG không trả điểm cho 320 PNG gốc nên fusion không AI trùng với copy–move. Thêm AI làm AUC tăng **0,684 → 0,709** nhưng F1 giảm **0,762 → 0,741**. Khoảng bootstrap ghép cặp 95% cho ΔAUC là **[−0,003; +0,054]**, bao gồm 0; chưa đủ cơ sở để khẳng định lợi ích xếp hạng ổn định trên tập này.
- **CASIA:** thêm AI làm AUC tăng **0,532 → 0,594**, còn F1 gần như không đổi (**0,329 → 0,330**). Nhóm tên `Tp_S` chiếm 85,0% ảnh giả trong validation nhưng chỉ 37,3% trong test. Đây là khác biệt thành phần dữ liệu, không chứng minh nguyên nhân chênh lệch điểm.
- **CocoGlide:** fusion có AI đạt AUC **0,539**, F1 **0,544**. Copy–move riêng có F1 **0,667** nhưng ở ngưỡng chuyển từ AutoSplice, nó gọi **mọi ảnh là giả**: bắt được cả 512 ảnh giả và báo nhầm cả 512 ảnh thật. Đọc F1 một mình sẽ dẫn đến kết luận sai về hiệu quả phát hiện.

## 2. Sau biến đổi

![Hình 2. Thay đổi AUC của fusion có AI sau sáu biến đổi so với ảnh gốc, trên cùng các ID.](robustness-delta.svg)

*Hình 2. ΔAUC = AUC sau biến đổi − AUC gốc, trên các ID có điểm ở cả hai điều kiện. Số âm là giảm khả năng xếp hạng, không phải tỷ lệ ảnh bị phân loại sai. [Số liệu của cả năm phương pháp](robustness.csv).*

Trên AutoSplice, resize làm AUC của fusion giảm mạnh nhất (**0,659 → 0,551**); blur giảm gần bằng (**ΔAUC −0,107**). Trên CoMoFoD và CocoGlide, blur đưa AUC về **0,651** và **0,504**; mức sau gần xếp hạng ngẫu nhiên (0,5). Độ bền vì vậy phụ thuộc vào cả dữ liệu lẫn cách hậu xử lý. Trên đầu vào JPEG, các phép biến đổi raster ở đây còn mã hóa lại ảnh ở Q95; không thể quy toàn bộ chênh lệch cho riêng thao tác trên pixel. Điều kiện chụp lại màn hình là **mô phỏng**, không phải ảnh chụp bằng camera.

## 3. Đọc ca sai và giới hạn kết luận

[Ca sai cụ thể](CASES.md) đối chiếu nhãn, ảnh gốc và điểm từng module với quyết định của fusion. Các ca này minh họa cách phán đoán thay đổi, không ước lượng tần suất lỗi. Tần suất được tính từ [ma trận nhầm lẫn trên toàn bộ ID](confusion.csv).

Fusion không xuất mask: **không có IoU pixel cho fusion**. Test CASIA và CoMoFoD đã được xem trong các lần chạy trước; epoch 9 từng được chọn sau khi xem kết quả CocoGlide. Không trình bày CocoGlide là tập kiểm chứng hoàn toàn độc lập. Nhóm giữ trung bình cố định: thay bằng trung vị không cải thiện F1 ngoài fold trên bất kỳ tập validation nào đã so sánh. Không điều chỉnh thuật toán hoặc ngưỡng theo kết quả test này.

**Phụ lục:** [20 dòng ảnh gốc](baseline.csv) · [120 dòng sau biến đổi](robustness.csv) · [khoảng bất định theo nhóm nguồn](baseline-paired-ci.csv) · [phân tích chi tiết và đối chứng](ANALYSIS.md) · [phiên bản và dấu kiểm dữ liệu](provenance.json).
