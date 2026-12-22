# Bốn ca đối chiếu: khi nào phán đoán đổi sau làm mờ?

Bốn ảnh test dưới đây đều có ID trong [error-examples.csv](error-examples.csv). Đây là các ví dụ chọn để giải thích lỗi, không phải mẫu dùng để ước lượng tần suất. `none` là đầu vào gốc; `blur` là điều kiện làm mờ đã có điểm. Nhãn 1 = ảnh bị chỉnh sửa, 0 = ảnh xác thực. Một phương pháp dự đoán 1 khi điểm **lớn hơn hoặc bằng** ngưỡng riêng của nó.

| Phương pháp | Ngưỡng khóa (AutoSplice và CocoGlide) |
|---|---:|
| JPEG (`jpeg_struct`) | 0.4615308418147091 |
| Copy–move (`copymove_noise`) | 0 |
| AI (`ai_deep`) | 0.8876773118972778 |
| Fusion không AI (`without_ai`) | 0.24556186055968415 |
| Fusion có AI (`with_ai`) | 0.48843583965189064 |

CocoGlide dùng lại ngưỡng AutoSplice, không chọn ngưỡng từ các ảnh trên. Fusion lấy trung bình các **điểm có mặt**, không bỏ phiếu theo phán đoán từng module. Vì vậy điểm copy–move gần 0 có thể kéo trung bình xuống mặc dù bản thân module dự đoán 1. Dấu — là không có điểm, khác với số 0.

## Điểm và phán đoán

Điểm hiển thị đến sáu chữ số thập phân; phán đoán tính trước khi làm tròn. Hai cột cuối là phán đoán của AI đơn và fusion có AI (TP: phát hiện đúng ảnh sửa; TN: nhận đúng ảnh xác thực; FN: bỏ sót; FP: báo nhầm).

| Ca (nhãn) | Điều kiện | JPEG | Copy–move | AI | Fusion không AI | Fusion có AI | AI đơn | Fusion có AI |
|---|---|---:|---:|---:|---:|---:|---|---|
| A1 (1) | none | 0.552134 | 0.000039 | 0.905433 | 0.276086 | 0.485869 | TP | FN |
| A1 (1) | blur | 0.473155 | 0.000000 | 0.830237 | 0.236577 | 0.434464 | FN | FN |
| A2 (1) | none | 0.630206 | 0.022557 | 0.935109 | 0.326381 | 0.529290 | TP | TP |
| A2 (1) | blur | 0.553452 | 0.007450 | 0.897315 | 0.280451 | 0.486072 | TP | FN |
| C1 (0) | none | — | 0.005330 | 0.886490 | 0.005330 | 0.445910 | TN | TN |
| C1 (0) | blur | — | 0.003930 | 0.983573 | 0.003930 | 0.493751 | FP | FP |
| C2 (1) | none | — | 0.000000 | 0.900050 | 0.000000 | 0.450025 | TP | FN |
| C2 (1) | blur | — | 0.000386 | 0.795334 | 0.000386 | 0.397860 | FN | FN |

## Những gì quan sát được

- **A1 — `autosplice/manipulated/54541_1.jpg`.** Ảnh gốc thu nhỏ cho thấy hổ giữa cây lá. Ở `none`, AI nhận đúng, nhưng trung bình ba module thiếu khoảng 0.00257 so với ngưỡng fusion. Sau làm mờ, cả AI lẫn fusion đều bỏ sót. Lỗi fusion đã có **trước** khi làm mờ.
- **A2 — `autosplice/manipulated/48218_1.jpg`.** Ảnh gốc có một người đội mũ bảo hộ trắng. Fusion nhận đúng ở `none`; sau làm mờ cả ba điểm đều giảm, trung bình còn 0.486072, thiếu khoảng 0.00236 so với ngưỡng. AI vẫn nhận đúng. Ở điều kiện này, cả ba module riêng rẽ đều dự đoán 1 nhưng fusion có AI dự đoán 0: các phương pháp không dùng chung ngưỡng.
- **C1 — `cocoglide/authentic/bottle_375078.png`.** Vật thể thon dài, đen–trắng trên nền sáng. Sau làm mờ, AI và fusion cùng đổi từ đúng sang báo nhầm. Không có điểm JPEG ở cả hai điều kiện: điểm AI tăng từ 0.886490 lên 0.983573 đủ để trung bình hai điểm vượt ngưỡng fusion dù điểm copy–move giảm. ID xuất hiện trong CSV ở `color_jitter`/`ai_deep`; cặp `none`/`blur` ở đây lấy từ SQLite, không phải hai dòng lỗi trong CSV.
- **C2 — `cocoglide/manipulated/glide_inpainting_val2017_366199_up.png`.** Một con mèo ló ra dưới lớp vải sáng màu. AI đổi từ phát hiện đúng sang bỏ sót sau làm mờ, **không phải fusion đổi phán đoán**: trung bình AI và copy–move dưới ngưỡng ở cả hai điều kiện. Trong số các ID CocoGlide có mặt trong CSV, chỉ C1 đổi phán đoán của `with_ai` giữa hai điều kiện này; C2 minh họa vì sao phải nêu rõ phương pháp nào đổi.

Các phép so ngưỡng và thành phần của trung bình giải thích được **quyết định số học**, không giải thích được vì sao bộ dò cho điểm đó. Chẳng hạn, làm mờ có thể làm thay đổi chi tiết mà bộ dò sử dụng, nhưng điểm toàn ảnh và ảnh gốc thu nhỏ không cho biết chi tiết nào hay vùng nào đã bị sửa. Không suy nguyên nhân từ đối tượng nhìn thấy, cũng không coi ảnh thu nhỏ là căn cứ gán nhãn.

**Đối chiếu nguồn.** Cơ sở dữ liệu `scores.sqlite` nằm trong gói kết quả local `outputs/fusion_test_robustness_e009.zip`, không nằm trên GitHub. Đọc theo `(dataset, test, profile, sid)`, tính lại trung bình từ `j, c, a` không rỗng và so với [locks.json](locks.json). Cả 19 dòng trong CSV mang bốn ID trên đều khớp nhãn, điểm phương pháp, điểm `none`, ngưỡng và phán đoán sai theo nhãn. Hai bản CSV ví dụ lỗi và hai bản locks ở thư mục tài liệu/đầu ra khớp từng byte. Bốn ảnh gốc từ tập test có SHA-256 trùng `source_hash`; chỉ xem bản thu nhỏ trong bộ nhớ, không đưa ảnh vào báo cáo. Không chạy lại bộ phân tích hoặc phép làm mờ.
