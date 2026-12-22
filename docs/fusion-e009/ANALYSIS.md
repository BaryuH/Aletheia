# Phân tích kết quả theo thuật toán

AUC đo khả năng xếp hạng, F1 và tỷ lệ báo nhầm phụ thuộc ngưỡng khóa. Ô trống nghĩa là không có đủ bằng chứng, không phải giá trị 0. Ví dụ lỗi trong CSV được chọn bằng thứ tự SHA-256 cố định từ các ca sai; không chẩn đoán nguyên nhân nội dung ảnh chỉ từ một điểm số.

| Dataset | Phương pháp | Baseline: AUC / F1 / accuracy | Có điểm | Recall / FPR | Suy giảm AUC lớn nhất trên cùng ID (profile, Δ) |
|---|---|---:|---:|---:|---|
| casia2 | JPEG | 0.350 / 0.357 / 0.218 | 7601/7601 | 0.999 / 0.999 | color_jitter: +0.109 (n=7601) |
| casia2 | Copy–move | 0.593 / 0.334 / 0.692 | 7601/7601 | 0.356 / 0.215 | gaussian_noise: -0.017 (n=7601) |
| casia2 | AI e009 | 0.616 / 0.368 / 0.649 | 7601/7601 | 0.469 / 0.301 | social_resize: -0.130 (n=7601) |
| casia2 | Fusion không AI | 0.532 / 0.329 / 0.668 | 7601/7601 | 0.375 / 0.251 | gaussian_noise: +0.030 (n=7601) |
| casia2 | Fusion có AI | 0.594 / 0.330 / 0.695 | 7601/7601 | 0.346 / 0.209 | social_resize: -0.005 (n=7601) |
| autosplice | JPEG | 0.485 / 0.757 / 0.608 | 876/876 | 0.996 / 1.000 | gaussian_noise: -0.028 (n=876) |
| autosplice | Copy–move | 0.549 / 0.758 / 0.611 | 876/876 | 1.000 / 1.000 | blur: -0.026 (n=876) |
| autosplice | AI e009 | 0.860 / 0.800 / 0.773 | 876/876 | 0.742 / 0.179 | blur: -0.252 (n=876) |
| autosplice | Fusion không AI | 0.542 / 0.758 / 0.611 | 876/876 | 1.000 / 1.000 | blur: -0.006 (n=876) |
| autosplice | Fusion có AI | 0.659 / 0.785 / 0.677 | 876/876 | 0.966 / 0.777 | social_resize: -0.108 (n=876) |
| comofod | JPEG | — / — / — | 0/320 | — / — | — |
| comofod | Copy–move | 0.684 / 0.762 / 0.731 | 320/320 | 0.863 / 0.400 | blur: -0.038 (n=320) |
| comofod | AI e009 | 0.493 / 0.568 / 0.487 | 320/320 | 0.675 / 0.700 | social_resize: -0.006 (n=320) |
| comofod | Fusion không AI | 0.684 / 0.762 / 0.731 | 320/320 | 0.863 / 0.400 | blur: -0.038 (n=320) |
| comofod | Fusion có AI | 0.709 / 0.741 / 0.688 | 320/320 | 0.894 / 0.519 | blur: -0.059 (n=320) |
| cocoglide | JPEG | — / — / — | 0/1024 | — / — | — |
| cocoglide | Copy–move | 0.516 / 0.667 / 0.500 | 1024/1024 | 1.000 / 1.000 | blur: -0.017 (n=1024) |
| cocoglide | AI e009 | 0.586 / 0.550 / 0.555 | 1024/1024 | 0.545 / 0.436 | screen_recapture: -0.104 (n=1024) |
| cocoglide | Fusion không AI | 0.516 / 0.514 / 0.508 | 1024/1024 | 0.521 / 0.506 | blur: -0.017 (n=1024) |
| cocoglide | Fusion có AI | 0.539 / 0.544 / 0.522 | 1024/1024 | 0.570 / 0.525 | blur: -0.036 (n=1024) |

## Cách diễn giải

- JPEG không có verdict cho ảnh PNG nguyên bản. Nếu điều kiện JPEG Q75 làm số ảnh có điểm tăng, đó là lần tạo bằng chứng JPEG đầu tiên; không so AUC trên hai quần thể như thể chúng giống nhau.
- Ngưỡng copy–move trên AutoSplice, chuyển nguyên sang CocoGlide, được chọn bằng max-F1 trên validation. Ngưỡng 0 dẫn đến mọi score hợp lệ đều dương: xem cột FPR và đối chứng AUC trước khi diễn giải F1.
- Fusion không AI khi chỉ một module có điểm chính là điểm module đó; xem `contributors_histogram`. Fusion không thay thế mask hoặc tạo metric pixel.
- Tham khảo các thí nghiệm định vị riêng của tác giả: `docs/jpeg_struct.md`, `docs/copymove_noise.md`, `docs/ai_deep.md`. Không gán điểm pixel của các thí nghiệm ấy cho fusion hay cho ảnh sau biến đổi.

[Confusion và đổi quyết định từng điều kiện](confusion.csv) · [ID ca báo nhầm/bỏ sót](error-examples.csv) · [So sánh ghép cặp](robustness.csv).

## So với module đơn và đối chứng gán tất cả ảnh là giả

- **casia2**: thêm AI vào fusion làm ΔAUC +0.062, ΔF1 +0.001. Module đơn AUC cao nhất: AI e009 (0.616); module đơn F1 cao nhất: AI e009 (0.368). Đoán mọi ảnh là giả cho F1 0.357, so với fusion có AI 0.330.
- **autosplice**: thêm AI vào fusion làm ΔAUC +0.117, ΔF1 +0.027. Module đơn AUC cao nhất: AI e009 (0.860); module đơn F1 cao nhất: AI e009 (0.800). Đoán mọi ảnh là giả cho F1 0.758, so với fusion có AI 0.785.
- **comofod**: thêm AI vào fusion làm ΔAUC +0.026, ΔF1 -0.021. Module đơn AUC cao nhất: Copy–move (0.684); module đơn F1 cao nhất: Copy–move (0.762). Đoán mọi ảnh là giả cho F1 0.667, so với fusion có AI 0.741.
- **cocoglide**: thêm AI vào fusion làm ΔAUC +0.023, ΔF1 +0.030. Module đơn AUC cao nhất: AI e009 (0.586); module đơn F1 cao nhất: Copy–move (0.667). Đoán mọi ảnh là giả cho F1 0.667, so với fusion có AI 0.544.

Không chọn thuật toán/ngưỡng mới bằng bảng test này. AUC dưới 0,5 không phải lý do đảo điểm hậu nghiệm; một hệ thống mới cần kiểm chứng trên validation và một tập kiểm tra độc lập.

## Bất định của chênh lệch baseline

Khoảng percentile 95%, lấy mẫu lại theo `source_group` 2.000 lần trong mỗi dataset. Cùng nhóm/cùng số lần lặp cho cả hai mô hình mỗi lần lấy mẫu. Đây là bất định có điều kiện trên corpus hiện có, không khắc phục việc từng xem test hoặc dịch chuyển miền. [Bảng đầy đủ AUC/F1/accuracy](baseline-paired-ci.csv).

- casia2: ΔAUC +0.062, khoảng [+0.022; +0.068], 4971 nhóm.
- autosplice: ΔAUC +0.117, khoảng [+0.104; +0.130], 341 nhóm.
- comofod: ΔAUC +0.026, khoảng [-0.003; +0.054], 46 nhóm.
- cocoglide: ΔAUC +0.023, khoảng [+0.013; +0.034], 512 nhóm.

## CASIA: thành phần ảnh giả giữa hai split

- validation: nhóm tên `Tp_S` chiếm 351/413 (85.0%) ảnh giả.
- test: nhóm tên `Tp_S` chiếm 616/1651 (37.3%) ảnh giả.

Hai split khác nhau về thành phần này. Đây là mô tả quần thể, không chứng minh nguyên nhân hoặc biện minh cho việc chọn lại ngưỡng trên test.

## Thử tối ưu không học trọng số, chỉ trên validation

Sau khi khởi chạy benchmark chính, so sánh mô tả trung bình cố định với trung vị cố định. Cùng các module không từ chối, cùng fold theo source group; dịch ngưỡng theo max-F1 ở các fold huấn luyện, không dùng fold đánh giá. Các checkpoint không được train lại cho từng fold. Không chọn lại kết quả test hay ghi đè cấu hình chính. Khi chỉ có hai module, trung vị bằng trung bình. [Bảng validation](validation-sensitivity.csv).

- casia2: AUC 0.729 → 0.642; F1 ngoài fold 0.495 → 0.492 (mean → median).
- autosplice: AUC 0.604 → 0.568; F1 ngoài fold 0.787 → 0.766 (mean → median).
- comofod: AUC 0.521 → 0.521; F1 ngoài fold 0.691 → 0.691 (mean → median).
