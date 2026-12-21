# Aletheia — Báo cáo thực nghiệm AI-deep

**Phụ trách:** Hưng Hoàng · **Module:** `src/aletheia/analyzers/ai_deep/` · **Nhánh làm việc:** `ai-deep`.

Báo cáo này tổng hợp phần đã triển khai và những thí nghiệm có đầu ra kiểm chứng được. Phạm vi theo [PHANCONG.md](../PHANCONG.md): khảo sát FFT/SRM, định vị vùng AI inpainting bằng mạng phân đoạn, so sánh RGB-only, SRM-only và RGB+SRM trên AutoSplice JPEG-75, rồi đánh giá ngoài miền trên CocoGlide. Các kết quả chính đều dùng `--attack none`, tức không áp thêm biến đổi sau khi đọc ảnh. CASIA, CoMoFoD, ablation các phép biến đổi và fusion toàn hệ thống không nằm trong báo cáo này.

## 1. Kết quả chính

- **Đã hoàn thiện luồng từ dữ liệu đến benchmark:** đối chiếu manifest, train ba biến thể, chọn checkpoint và ngưỡng trên validation, suy luận, chấm điểm và xuất báo cáo theo bộ test. Heatmap trả về đúng kích thước ảnh đầu vào gốc.
- **Bộ checkpoint bàn giao `256×256`:** RGB-only epoch 68, SRM-only epoch 20 và RGB+SRM epoch 9, tương ứng **19,79%**, **19,74%** và **26,43% IoU** trên CocoGlide. Đây là các đỉnh IoU quan sát được theo từng biến thể tại độ phân giải này. [Kết quả đầy đủ của bộ bàn giao](#63-bộ-checkpoint-bàn-giao-theo-iou-cocoglide)
- **Ở `384×384`:** RGB+SRM dẫn về IoU trên AutoSplice JPEG-75 (**54,02%**), tăng **5,47 điểm phần trăm** so với RGB-only. SRM-only dẫn về IoU trên CocoGlide (**24,43%**), còn RGB+SRM có AUC cấp ảnh cao nhất trên CocoGlide (**0,6027**).
- **Ở `256×256`:** khi dùng checkpoint tốt nhất theo AutoSplice validation, cả ba nhánh tăng IoU trên AutoSplice nhưng giảm IoU trên CocoGlide so với `384×384`; AUC CocoGlide tăng ở cả ba. Tăng khả năng phát hiện cấp ảnh không đồng nghĩa khoanh vùng tốt hơn.
- **Đã benchmark theo tiến trình train `256×256`:** 52 dòng cho hai bộ test, từ 25 checkpoint khác nhau. Với RGB+SRM, IoU CocoGlide giảm từ **26,43%** ở epoch 9 xuống **17,30%** ở epoch 44, checkpoint cuối được chọn theo AutoSplice validation.
- **Đã chạy baseline ngoài DinoLizer:** checkpoint chính thức đạt **74,25% macro IoU** trên đúng 512 mask CocoGlide của repo, gần mức **74%** công bố trong paper. Đây là đối chiếu cùng mẫu và hàm chấm, không phải đối chứng cùng ngân sách hoặc dữ liệu train.

## 2. Dữ liệu và quy trình đánh giá

### 2.1. Tập dữ liệu và độ phủ

| Bộ / split | Ảnh gốc | Ảnh sửa | Tổng ảnh | Ảnh có mask | Vai trò |
|---|---:|---:|---:|---:|---|
| AutoSplice JPEG-75 / train | 1.591 | 2.532 | 4.123 | 2.532 | Cập nhật trọng số |
| AutoSplice JPEG-75 / validation | 341 | 554 | 895 | 554 | Chọn epoch, cấu hình và hai ngưỡng |
| AutoSplice JPEG-75 / test | 341 | 535 | 876 | 535 | Đánh giá cùng miền |
| CocoGlide / test | 512 | 512 | 1.024 | 512 | Đánh giá ngoài miền |

- **AutoSplice:** dùng `Authentic`, `Forged_JPEG75` và `Mask` từ [bản phát hành của tác giả](https://github.com/shanface33/AutoSplice_Dataset). `JPEG-75` chỉ biến thể nén của ảnh sửa; không trộn các ảnh sửa JPEG-90/100 vào inventory. Repo chia theo `source_group`, xấp xỉ 70/15/15 ở cấp ảnh nguồn, để ảnh gốc và các bản sửa liên quan không đi vào các split khác nhau. Đây là split dự án, không phải split 60:40 của paper AutoSplice.
- **CocoGlide:** dùng [archive của nhóm TruFor](https://www.grip.unina.it/download/prog/TruFor/CocoGlide.zip), gồm 512 cặp ảnh thật và ảnh chỉnh sửa bằng GLIDE. Ảnh được tạo từ crop `256×256` theo [paper TruFor](https://arxiv.org/html/2212.10957v3#A2). Việc phóng crop lên `384×384` không bổ sung pixel gốc. Không train, fine-tune hay hiệu chỉnh ngưỡng trên CocoGlide.
- **Kiểm soát đầu vào:** đối chiếu tập ID, không chỉ đếm ảnh. Dùng [manifest AutoSplice](../data/splits/autosplice.csv), [manifest CocoGlide](../data/splits/cocoglide.csv) và [quy tắc staging](../data/README.md#frozen-benchmark-splits). Manifest gọi split `validation`; thư mục trainer đọc là `val/`. Mask phải khớp ảnh, không thay mask thiếu bằng mask đen trong benchmark.

### 2.2. Đo gì và không đo gì

| Cấp đánh giá | Chỉ số | Diễn giải |
|---|---|---|
| Ảnh | ROC-AUC | Khả năng xếp ảnh sửa cao hơn ảnh thật theo điểm nghi ngờ; không cần ngưỡng quyết định. |
| Ảnh | F1 | Cân bằng precision và recall của nhãn **ảnh đã sửa**, tại ngưỡng ảnh đã khóa. |
| Ảnh | Accuracy | Tỷ lệ ảnh được gắn đúng nhãn, gồm cả ảnh gốc và ảnh sửa; không phải balanced accuracy. |
| Pixel | IoU | `TP / (TP + FP + FN)`: phần giao giữa mask dự đoán và mask thật chia phần hợp. Chỉ số chính cho định vị. |
| Pixel | F1 | `2TP / (2TP + FP + FN)`: đo thiếu và thừa vùng sửa trên một thang khác với IoU. |
| Pixel | MCC | Tương quan nhị phân giữa mask dự đoán và chuẩn, dùng cả TP, FP, FN và TN. |

Ba chỉ số pixel được tính **riêng từng ảnh có mask và heatmap**, rồi lấy trung bình theo ảnh. Không gộp mọi pixel của toàn bộ dataset thành một mask lớn, không lấy trung bình kết quả của hai dataset và không quy đổi macro IoU thành macro F1. Model có thể có AUC cấp ảnh tốt hơn mà mask lại kém hơn. Trong các benchmark chính, cả ba nhánh chấm đủ **876/876** ảnh AutoSplice và **1.024/1.024** ảnh CocoGlide ở cấp ảnh; cấp pixel lần lượt chấm đủ **535** và **512** ảnh có annotation.

## 3. Pipeline đã triển khai

### 3.1. Mô hình và dữ liệu đầu vào

| Biến thể | Đầu vào encoder | Kiến trúc | Tham số học được |
|---|---|---|---:|
| RGB-only (`rgb`) | Ba kênh màu RGB | Một encoder và một decoder | 66.229 |
| SRM-only (`srm`) | Ba bản đồ phần dư không gian | Một encoder và một decoder | 66.229 |
| RGB+SRM (`rgb-srm`) | RGB và phần dư SRM của cùng ảnh | Hai encoder độc lập, concat đặc trưng, một decoder chung | 92.617 |

**Chuẩn hóa:** ảnh RGB được resize bilinear về `image_size × image_size`, không giữ tỷ lệ khung hình, rồi chuyển pixel từ dải `0…255` sang `0…1`. Mask train dùng nearest-neighbor để không nội suy nhãn. Mask nhị phân dùng giá trị logic gốc/sửa; `0/255` là cách biểu diễn khi lưu PNG, không phải hai mức xác suất.

**Encoder và decoder:** mỗi encoder tạo 12 kênh ở kích thước đầu vào và 24 kênh ở nửa kích thước sau max pooling. RGB+SRM ghép hai nhánh **theo chiều kênh ở cả hai độ phân giải**, tạo 24 và 48 kênh. Đặc trưng mức sâu đi tiếp qua bottleneck; decoder dùng hai mức qua skip connections để trả **một** heatmap. Đây là ghép đặc trưng, không phải ghép hai mask hay cộng trọng số hai đầu ra. Khối tích chập dùng GroupNorm và ReLU. Encoder và decoder khởi tạo mới và được tối ưu cùng nhau; ba kernel SRM là buffer cố định.

**SRM:** lấy trung bình các kênh RGB để tạo ảnh xám, rồi lọc bằng ba kernel phần dư tổng bằng 0. Chúng làm nổi biến thiên cục bộ, cạnh và texture; đáp ứng SRM mạnh tự nó không phải bằng chứng chỉnh sửa. Encoder SRM học cách diễn giải phần dư trong ngữ cảnh.

**Inference:** sigmoid chuyển logit thành điểm theo pixel. Điểm cấp ảnh lấy trung bình của **1% pixel có điểm cao nhất** trên lưới model (làm tròn số pixel lên). Tỷ lệ 1% được cố định trong code, không phải tỷ lệ vùng sửa dự đoán và chưa được đối chứng với các tỷ lệ khác. Heatmap được phóng bilinear về kích thước gốc để chấm mask; không khôi phục chi tiết đã mất trong resize. Có thể lưu heatmap float và mask nhị phân bằng `--prediction-dir`.

### 3.2. Khảo sát phổ FFT trên validation

Trainer tính FFT 2D trên RGB đã resize, bỏ thành phần DC và đo **tỷ lệ công suất có bán kính tần số từ `0,25` chu kỳ/pixel trở lên** trong tổng công suất không-DC. Sau đó lấy trung bình theo lớp ảnh trên AutoSplice validation. Đây là **chẩn đoán dữ liệu ở lượt validation đầu tiên**, không phải đầu vào của decoder và không phải điểm dự đoán riêng.

| Resize | Ảnh gốc | Ảnh sửa |
|---|---:|---:|
| `256×256` | 2,0402% | 1,5259% |
| `384×384` | 0,8409% | 0,6174% |

Hai nhóm có tỷ lệ trung bình khác nhau trên split đã chọn; con số cũng đổi đáng kể theo resize. Kết quả không chứng minh mọi ảnh sửa có ít thành phần cao tần hơn, cũng không tách riêng tác động của nén, nội dung, resize hay bộ sinh ảnh. Không nên dùng một ngưỡng FFT từ bảng này để gắn nhãn ảnh.

### 3.3. Train, chọn checkpoint và khóa ngưỡng

- **Optimizer:** Adam với LR cố định trong từng lượt; các lượt chốt dùng `0.001`. Không dùng scheduler, không đặt weight decay khác `0`. Seed `42`. Chưa thực nghiệm AdamW, weight decay hay một bộ seed để đo độ biến thiên giữa lần train.
- **Loss:** `BCEWithLogits` trên toàn batch cộng Dice loss tính trên mẫu có foreground. BCE giám sát từng pixel; Dice tập trung vào mức trùng vùng sửa, không thưởng Dice dễ trên ảnh toàn nền.
- **Ngưỡng pixel:** ở mỗi epoch, thử `0.1, 0.2, …, 0.9` trên validation. Chọn ngưỡng tối đa hóa `selection_score = (IoU vùng sửa + 1 − authentic_pixel_fpr) / 2`; nếu hoà, chọn ngưỡng pixel cao hơn. `authentic_pixel_fpr` là tỷ lệ pixel bị tô nhầm **trên ảnh gốc**, không phải tỷ lệ ảnh báo nhầm hay phần tô lem trên ảnh sửa.
- **Checkpoint:** `best.pt` chỉ cập nhật khi `selection_score` tăng nghiêm ngặt. Với `patience=10`, dừng khi 10 epoch liên tiếp không vượt kết quả tốt nhất, tối đa 100 epoch trong các lượt chốt. `selection_score` cân bằng định vị và báo nhầm với trọng số ngang nhau; đây là quyết định của dự án, không phải chỉ số test chuẩn của các paper.
- **Ngưỡng ảnh:** tìm từ các điểm ảnh trên validation để tối đa hóa balanced accuracy, tức trung bình recall ảnh sửa và specificity ảnh gốc. Dùng `score >= image_threshold`. Balanced accuracy **không** chọn checkpoint và AUC test **không** tham gia chọn ngưỡng hay epoch.
- **Khóa:** giữ `variant`, `image_size`, trọng số và cả hai ngưỡng trong checkpoint. Cả hai tập test dùng đúng checkpoint và ngưỡng đó. File YAML kết quả ghi lại cấu hình và đường dẫn model; không ghi đè ngưỡng của checkpoint.

## 4. Tuning `384×384` và checkpoint được chốt

### 4.1. Tìm learning rate

Mỗi ô là `selection_score` tốt nhất quan sát trên **AutoSplice validation**, không phải điểm test.

| LR | RGB-only | SRM-only | RGB+SRM |
|---:|---:|---:|---:|
| `0.01` | 0,6923 | 0,7146 | 0,7323 |
| `0.001` | **0,7066** | **0,7297** | **0,7528** |
| `0.0001` | 0,6965 | 0,7227 | 0,7400 |
| `0.00001` | 0,6120 — log một phần | 0,6526 | 0,6458 — log một phần |

Trial `0.00001` của RGB-only và RGB+SRM bị hủy sau khi nhóm quyết định lấy `0.001`; hai điểm ở dòng đó là các giá trị tốt nhất thấy trong log đến thời điểm hủy, **không phải điểm của trial đã hoàn thành**. SRM-only đã chạy hết cả bốn LR. Không dùng các trial `128`/`256` của grid RGB ban đầu để chọn checkpoint `384`. Thí nghiệm `256` ở mục 6 là một lượt riêng, không phải phần tiếp theo của grid RGB cũ.

### 4.2. Ngưỡng và cấu hình các checkpoint chính

| Kích thước | Nhánh | Batch | Epoch chạy / best | Selection score | IoU val | Pixel FPR ảnh gốc val | Ngưỡng ảnh | Ngưỡng pixel |
|---|---|---:|---|---:|---:|---:|---:|---:|
| `384` | RGB-only | 64 | 60 / 50 | 0,7066 | 47,90% | 6,59% | 0,900922 | 0,5 |
| `384` | SRM-only | 32 | 50 / 40 | 0,7297 | 52,00% | 6,06% | 0,916761 | 0,6 |
| `384` | RGB+SRM | 32 | 74 / 64 | 0,7528 | 54,09% | 3,53% | 0,907736 | 0,4 |
| `256` | RGB-only | 64 | 100 / 92 | 0,7370 | 52,12% | 4,73% | 0,972281 | 0,6 |
| `256` | SRM-only | 32 | 100 / 97 | 0,7580 | 57,00% | 5,40% | 0,954763 | 0,5 |
| `256` | RGB+SRM | 32 | 54 / 44 | 0,7682 | 57,83% | 4,18% | 0,940593 | 0,5 |

Ngưỡng trong bảng được làm tròn để đọc; benchmark sử dụng giá trị đầy đủ trong `best.pt`. Ba biến thể `384` cùng độ phân giải, LR, split và quy trình chọn model, nhưng khác batch do VRAM. Vì vậy đây là so sánh ba cấu hình đã chốt, **không phải phép loại bỏ nhánh cô lập hoàn toàn**. Hai độ phân giải giữ batch giống nhau cho **cùng một biến thể** để không cố ý đổi thêm biến này.

## 5. Benchmark `384×384` với checkpoint chọn trên validation

### 5.1. AutoSplice JPEG-75 test

| Nhánh | AUC ảnh | F1 ảnh | Accuracy ảnh | IoU pixel | F1 pixel | MCC pixel |
|---|---:|---:|---:|---:|---:|---:|
| RGB-only | 0,8382 | 76,33% | 74,09% | 48,55% | 60,36% | 0,4818 |
| SRM-only | 0,8812 | 79,88% | 76,94% | 53,27% | **65,61%** | 0,5260 |
| RGB+SRM | **0,9378** | **88,06%** | **86,42%** | **54,02%** | 65,49% | **0,5298** |

RGB+SRM dẫn về IoU và các chỉ số cấp ảnh, nhưng SRM-only dẫn F1 pixel. Chênh IoU giữa RGB+SRM và SRM-only là **0,75 điểm phần trăm**; chưa có khoảng tin cậy hay kết quả lặp nhiều seed để kết luận chênh này ổn định.

### 5.2. CocoGlide test

| Nhánh | AUC ảnh | F1 ảnh | Accuracy ảnh | IoU pixel | F1 pixel | MCC pixel |
|---|---:|---:|---:|---:|---:|---:|
| RGB-only | 0,5241 | 52,54% | 51,66% | 21,22% | 30,68% | 0,1950 |
| SRM-only | 0,5755 | **54,84%** | 54,49% | **24,43%** | **34,85%** | **0,2683** |
| RGB+SRM | **0,6027** | 52,39% | **57,23%** | 21,74% | 30,30% | 0,2318 |

So với RGB-only, SRM-only tăng **3,20 điểm phần trăm IoU** và RGB+SRM tăng **0,52 điểm**. Thêm RGB vào cấu hình có SRM không giữ được lợi thế về mask trên CocoGlide trong lượt này, dù AUC tăng. Không quy kết riêng nhánh RGB là nguyên nhân: encoder, trọng số học được và ngưỡng đều thay đổi giữa hai cấu hình.

## 6. Thí nghiệm độ phân giải `256×256`

Huấn luyện mỗi biến thể **một lần**, LR `0.001`, tối đa 100 epoch, patience 10. Tại mỗi mốc 10 epoch và epoch dừng cuối, lưu **best-so-far theo AutoSplice validation**. Chẳng hạn, mốc 20 có thể dùng epoch 19, không mặc định lấy trọng số cuối mốc. Mốc 50 và mốc dừng 54 của RGB+SRM cùng trỏ tới epoch 44; checkpoint giống nhau chỉ suy luận một lần cho mỗi dataset. Có **26 mốc** cho ba nhánh × 2 tập test = **52 dòng**, từ **25 checkpoint riêng biệt**.

### 6.1. Kết quả với checkpoint được chọn trên validation

| Dataset | Nhánh | AUC ảnh | F1 ảnh | Accuracy ảnh | IoU pixel | F1 pixel | MCC pixel |
|---|---|---:|---:|---:|---:|---:|---:|
| AutoSplice | RGB-only | 0,8755 | 82,22% | 79,91% | 52,00% | 63,41% | 0,5253 |
| AutoSplice | SRM-only | **0,9369** | 86,92% | 84,82% | **58,90%** | **70,49%** | 0,5846 |
| AutoSplice | RGB+SRM | 0,9279 | **88,41%** | **86,42%** | 58,71% | 70,01% | **0,5889** |
| CocoGlide | RGB-only | 0,5599 | 44,66% | 54,49% | 16,79% | 24,14% | 0,1942 |
| CocoGlide | SRM-only | **0,6734** | 44,23% | **59,86%** | 15,25% | 21,12% | 0,1862 |
| CocoGlide | RGB+SRM | 0,6271 | **45,77%** | 57,42% | **17,30%** | **24,43%** | **0,2170** |

**So với `384`**, IoU AutoSplice thay đổi **+3,46**, **+5,63**, **+4,69** điểm phần trăm theo thứ tự RGB, SRM, RGB+SRM. Trên CocoGlide, thay đổi tương ứng là **−4,43**, **−9,18**, **−4,44**. AUC CocoGlide tăng cả ba, nhưng F1 cấp ảnh giảm tại các ngưỡng đã khóa của từng checkpoint. Không thể nói một độ phân giải thắng cho mọi mục tiêu.

### 6.2. IoU theo từng mốc

Mỗi ô có dạng **`epoch checkpoint · IoU AutoSplice / IoU CocoGlide`**. Dấu `—` là mốc không đạt được do dừng sớm hoặc không được đặt lịch cho nhánh chạy đủ 100 epoch. AUC, F1, accuracy, MCC, ngưỡng và đường dẫn JSON theo từng mốc có trong [CSV 52 dòng](../outputs/kaggle-ai-deep-256-benchmark-v2-results/aletheia-ai-deep-milestones/milestone-benchmark.csv).

| Mốc | RGB-only | SRM-only | RGB+SRM |
|---:|---|---|---|
| 10 | e9 · 47,75% / 15,10% | e10 · 53,95% / 18,18% | e9 · 55,26% / 26,43% |
| 20 | e19 · 50,90% / 14,51% | e20 · 55,68% / 19,74% | e16 · 58,17% / 19,98% |
| 30 | e28 · 50,44% / 15,92% | e28 · 55,88% / 17,12% | e29 · 59,40% / 20,55% |
| 40 | e40 · 49,76% / 14,54% | e35 · 57,18% / 12,83% | e37 · 60,56% / 19,03% |
| 50 | e49 · 53,11% / 16,22% | e45 · 58,06% / 14,66% | e44 · 58,71% / 17,30% |
| 54 (dừng sớm) | — | — | e44 · 58,71% / 17,30% |
| 60 | e57 · 52,80% / 16,82% | e59 · 57,38% / 14,99% | — |
| 70 | e68 · 52,84% / 19,79% | e64 · 58,99% / 15,83% | — |
| 80 | e79 · 52,62% / 17,87% | e72 · 58,20% / 15,95% | — |
| 90 | e89 · 53,40% / 17,98% | e89 · 57,88% / 14,96% | — |
| 100 | e92 · 52,00% / 16,79% | e97 · 58,90% / 15,25% | — |

**Diễn giải xu hướng:** RGB+SRM từ epoch 9 đến 44 giảm train loss từ `0,7570` xuống `0,5210` và tăng IoU validation từ `53,71%` lên `57,83%`. AutoSplice test cũng tăng, trong khi CocoGlide giảm 9,13 điểm phần trăm IoU. Đây là dấu hiệu **khả năng tổng quát ngoài miền giảm trong lượt chạy này**, không đủ để kết luận overfit cùng miền hay quy nguyên nhân cho riêng LR, weight decay hoặc SRM. SRM-only cũng có điểm định vị ngoài miền cao hơn ở mốc sớm; RGB-only không giảm khi chỉ so mốc 10 với checkpoint cuối. Mục 6.1 dùng các epoch đã chọn trên AutoSplice validation.

Lượt huấn luyện ban đầu hoàn thành cả ba nhánh, nhưng bước benchmark dừng vì bản tải CocoGlide không khớp checksum. Đã thu hồi 25 checkpoint và báo cáo huấn luyện, rồi chạy [notebook benchmark-only v2](https://www.kaggle.com/code/hphfrg06/aletheia-ai-deep-256-benchmark) với đúng archive và manifest. Không huấn luyện lại. Kết quả test `256` trong báo cáo này lấy từ lượt Kaggle hoàn chỉnh, không dùng kết quả local dở dang để lấp số liệu.

### 6.3. Bộ checkpoint bàn giao theo IoU CocoGlide

Chọn checkpoint có IoU pixel cao nhất của mỗi biến thể trong các mốc `256×256` đã đánh giá. RGB-only dùng `rgb-256-e068` ở mốc 70, SRM-only dùng `srm-256-e020` ở mốc 20 và RGB+SRM dùng `rgb-srm-256-e009` ở mốc 10. Mỗi checkpoint giữ nguyên ngưỡng đã chọn trên AutoSplice validation khi chấm cả hai tập test.

| Tập test | Checkpoint | AUC ảnh | F1 ảnh | Accuracy ảnh | IoU pixel | F1 pixel | MCC pixel |
|---|---|---:|---:|---:|---:|---:|---:|
| AutoSplice JPEG-75 | `rgb-256-e068` | 0,8518 | **80,36%** | **77,28%** | 52,84% | 64,69% | 0,5283 |
| AutoSplice JPEG-75 | `srm-256-e020` | **0,8683** | 79,18% | 76,71% | **55,68%** | **68,32%** | 0,5583 |
| AutoSplice JPEG-75 | `rgb-srm-256-e009` | 0,8600 | 79,96% | **77,28%** | 55,26% | 68,15% | **0,5668** |
| CocoGlide | `rgb-256-e068` | 0,5654 | 51,35% | 55,96% | 19,79% | 28,28% | 0,2141 |
| CocoGlide | `srm-256-e020` | **0,6569** | 49,51% | **59,77%** | 19,74% | 28,49% | 0,2360 |
| CocoGlide | `rgb-srm-256-e009` | 0,5860 | **55,03%** | 55,47% | **26,43%** | **37,34%** | **0,2990** |

Trong bộ bàn giao, trên CocoGlide RGB+SRM hơn RGB-only **6,64** và SRM-only **6,69 điểm phần trăm IoU**. SRM-only dẫn IoU trên AutoSplice với **55,68%**. Checkpoint RGB+SRM epoch 37 đạt **60,56%** IoU AutoSplice trong bảng theo mốc và được lưu làm kết quả tham khảo.

Việc xếp hạng theo điểm CocoGlide là đánh giá hồi cứu trên tập test đã quan sát. Mục 5 và mục 6.1 trình bày kết quả theo quy trình chọn checkpoint chỉ trên AutoSplice validation. [CSV sáu lượt bàn giao](../outputs/ai-deep-submission/benchmark-main.csv)

### 6.4. Ca sai trên AutoSplice và CocoGlide

Dưới đây là hai ca của cùng checkpoint `rgb-srm-256-e009`. Cả hai ảnh đều đã được chỉnh sửa. Các ca được suy luận lại trên CPU ở ngưỡng ảnh **0,8877** và ngưỡng pixel **0,5**.

#### AutoSplice JPEG-75 · Khoanh thiếu vùng sửa

Với ảnh `autosplice/manipulated/50546_0.jpg`, mô hình cho điểm **0,7807** và nhận nhầm thành ảnh gốc. Mask chuẩn phủ phần lớn chiếc bánh. Heatmap chỉ vượt ngưỡng ở vài cụm rời rạc trên mặt và mép bánh. Mô hình khoanh đúng **8.668/58.423 pixel** thuộc vùng sửa, bỏ sót **49.755 pixel** và khoanh thừa **300 pixel**. Vì chỉ một phần nhỏ vùng sửa được khoanh, **IoU còn 14,76%**. [Ảnh test và hình đối chiếu trong ZIP AutoSplice](../outputs/ai-deep-submission/checkpoint-256/ai_deep_autosplice_6c92687e6a304be1b6dee9d645eafb9f.zip)

#### CocoGlide · Khoanh sai vị trí

Với ảnh `cocoglide/manipulated/glide_inpainting_val2017_579893_up.png`, mô hình cho điểm **0,8200** và cũng nhận nhầm thành ảnh gốc. Mask chuẩn nằm trên biển báo ở mép phải. Điểm heatmap cao nhất trong vùng đó chỉ đạt **0,4481**, dưới ngưỡng pixel. Các vùng vượt ngưỡng lại nằm quanh tán cây và đường biên với bầu trời. Mô hình bỏ sót cả **5.052 pixel** thuộc vùng sửa và khoanh thừa **2.457 pixel**, nên **IoU và F1 pixel đều bằng 0**. [Ảnh test và hình đối chiếu trong ZIP CocoGlide](../outputs/ai-deep-submission/checkpoint-256/ai_deep_cocoglide_3bd6a862545041cfbb20eb71d6e87089.zip)

Ở ca AutoSplice, mô hình có định vị được một phần vùng sửa. Ở ca CocoGlide, toàn bộ vùng được khoanh nằm ngoài mask chuẩn. Các hình đối chiếu cho thấy hai kiểu sai này. Nguyên nhân khiến heatmap kích hoạt ở từng vùng chưa được kiểm chứng.

## 7. Mốc tham khảo trước và baseline ngoài

### 7.1. Pipeline trước tuning

Hai CSV lịch sử ở gốc repo ([AutoSplice](../autosplice-comparison.csv), [CocoGlide](../cocoglide-comparison.csv)) là **lượt cũ**, không gộp cùng các bảng chính. Macro IoU lịch sử theo thứ tự RGB / SRM / RGB+SRM là `48,87% / 48,53% / 50,29%` trên AutoSplice và `22,71% / 24,93% / 23,78%` trên CocoGlide. RGB `384` mới tăng AUC AutoSplice từ `0,7170` lên `0,8382`, nhưng IoU CocoGlide giảm từ `22,71%` xuống `21,22%`. CSV cũ không đủ metadata để quy thay đổi cho riêng kích thước, LR hay số epoch.

### 7.2. Đã tái đo DinoLizer trên manifest CocoGlide

Dùng [mã upstream DinoLizer](https://github.com/anonyme610/dinolizer/tree/3241ce530a685e6e0560db4e0d8aaa9f28de6fc6) và [checkpoint công bố](https://nextcloud.univ-lille.fr/index.php/s/HS6CLT73DZpZEyq), không train lại. Giữ cửa sổ `504×504`, stride `128`, gộp logit cửa sổ chồng lấp trước khi lấy xác suất inpaint, trả heatmap về lưới gốc. Ngưỡng pixel `0.5`. Dùng cùng hàm pixel metric của repo và xác minh đủ **512 ID, không thiếu hay trùng mẫu**. Không tự tạo điểm cấp ảnh/AUC cho baseline này.

| Baseline trên CocoGlide | Macro IoU | Macro F1 pixel | Macro MCC pixel |
|---|---:|---:|---:|
| DinoLizer — chạy lại trong repo | **74,25%** | **82,17%** | **0,7892** |
| Aletheia SRM-only `384` — nhánh định vị tốt nhất trong bảng chính | 24,43% | 34,85% | 0,2683 |

DinoLizer hơn **49,82 điểm phần trăm IoU** trong đối chiếu này. Paper [DinoLizer v2, Bảng II](https://arxiv.org/html/2511.20722v2#S3.T2) báo `74%` cho **DinoLizer**, còn `17%` ở dòng khác là **CAT-Net v2**. Không coi đây là ablation kiến trúc: DinoLizer dùng backbone DINOv2 fine-tune bằng LoRA, dữ liệu B-Free/TGIF, mục tiêu ba lớp phân biệt vùng VAE tái tạo với vùng inpaint, và inference theo cửa sổ. Aletheia train CNN hai lớp từ đầu trên AutoSplice, resize ảnh toàn khung. Ngưỡng của hai model cũng khác nhau (`0.5` và `0.6`).

**Ca sai đã ghi nhận, thuộc baseline ngoài:** DinoLizer cho `IoU=0`, `F1=0`, `MCC≈−0,0091` trên `cocoglide/manipulated/glide_inpainting_val2017_267351_up.png`. Ảnh có mask; không có vùng giao ở ngưỡng chấm, dù model có báo nhầm một số pixel. Không gán nguyên nhân cho vật thể hoặc texture vì chưa có ảnh đối chiếu trong artifact báo cáo. Ca này không thay thế ca sai cần minh họa riêng cho Aletheia khi bàn giao.

### 7.3. Số trích từ paper, không phải số tái chạy

| Paper / phương pháp | Tập test | IoU | F1 pixel |
|---|---|---:|---:|
| [AutoSplice, Bảng 6](https://arxiv.org/html/2304.06870v1#S4.T6) / CAT-Net fine-tuned | AutoSplice JPEG-90 | 59,4% | 69,3% |
| [AutoSplice, Bảng 6](https://arxiv.org/html/2304.06870v1#S4.T6) / PSCC-Net fine-tuned | AutoSplice JPEG-90 | 69,3% | 77,1% |
| [MPC, Bảng 4](https://arxiv.org/pdf/2406.13565) / CAT-Net | CocoGlide | 28,8% | 36,3% |
| [MPC, Bảng 4](https://arxiv.org/pdf/2406.13565) / TruFor | CocoGlide | 29,1% | 35,9% |
| [MPC, Bảng 4](https://arxiv.org/pdf/2406.13565) / MPC | CocoGlide | 33,4% | 42,4% |

Paper AutoSplice fine-tune trên **JPEG-75** nhưng Bảng 6 test **JPEG-90/100**. Các kết quả MPC khác dữ liệu huấn luyện và protocol ngưỡng so với Aletheia. Các model trong bảng này không được tái chạy trong phần AI-deep, nên không gọi là xếp hạng ngang điều kiện. Chỉ DinoLizer ở mục 7.2 đã được chấm lại trên manifest của repo.

## 8. Tái lập và kiểm chứng

### 8.1. Môi trường và các lượt chạy

- **Colab:** đã stage AutoSplice, đối chiếu split và chạy smoke `RGB`, 1 epoch, `64×64`, giới hạn 8 ảnh mỗi lớp mỗi split trên T4. Dùng Python tương thích `>=3.10,<3.13`; bản Colab dùng Python 3.12 và truyền đường dẫn dataset config tuyệt đối khi không chạy từ thư mục gốc repo.
- **Kaggle:** snapshot Python/config/manifest được nhúng vào notebook, không cần cài package Aletheia khi runtime notebook là Python 3.13. Hai T4 chạy hai process độc lập. Probe thử variant thật và đo đỉnh CUDA memory reserved. Ở `384`, batch 64 của RGB qua mức dự phòng 15%; RGB+SRM batch 64 không OOM trong probe ngắn nhưng không đạt dự phòng này. Grid SRM/RGB+SRM chọn batch chung 32. Lượt fixed 20 epoch giữ được RGB và SRM, nhưng không được dùng thay cho checkpoint tuning.
- **Benchmark `384`:** tải checkpoint đã chọn, benchmark cả hai test set với ngưỡng giữ nguyên và kiểm tra sáu dòng đúng độ phủ. **`256`:** xác minh 52 dòng đúng mốc, đúng epoch được chọn, đúng ngưỡng từ training report và đúng độ phủ. **DinoLizer:** kiểm tra nạp checkpoint, inference 25 cửa sổ trên một mẫu thật, xác minh đủ 512 mask và tính lại macro metrics từ CSV từng ảnh. Kiểm thử trainer sau khi bổ sung snapshot theo mốc: 8 test đạt; smoke thu nhỏ đã chạy cùng evaluator trên cả hai đường dataset.

| Lượt | Notebook / artifact nguồn | Nhận dạng source bundle |
|---|---|---|
| Tuning RGB `384` | [RGB Tune Grid B64, version 2](https://www.kaggle.com/code/hphfrg06/aletheia-rgb-tune-grid-b64) | `0720827deb21a45116705b543b515f6142e3ddb82297781ba596f1ba9facadf1` |
| Tuning SRM / RGB+SRM `384` | [LR SRM RGB-SRM 384, version 1](https://www.kaggle.com/code/hphfrg06/aletheia-lr-srm-rgb-srm-384) | `f44694a4e23bbe23a96e09b75f6338533b6d1dca7c8ed8a7cde11267b23a56a2` |
| Train ba nhánh `256` | [AI Deep 256 Milestones, version 1](https://www.kaggle.com/code/hphfrg06/aletheia-ai-deep-256-milestones) | `7cf92e66d9cce7ccf2f54ec327c329ee5b7f9481070914fc2dbeff1475b3038b` |
| Test theo mốc `256` | [AI Deep 256 Benchmark, version 2](https://www.kaggle.com/code/hphfrg06/aletheia-ai-deep-256-benchmark) | Bundle chấm điểm dùng lại 25 checkpoint đã xuất |
| DinoLizer | [DinoLizer CocoGlide, version 1](https://www.kaggle.com/code/hphfrg06/aletheia-dinolizer-cocoglide) | Upstream `3241ce530a685e6e0560db4e0d8aaa9f28de6fc6` |

Git HEAD tại thời điểm lập báo cáo là `71e0297`. Các notebook nhúng **snapshot từ working tree**, khi một số thay đổi còn chưa commit. Không dùng `71e0297` để khẳng định rằng tất cả source notebook đã nằm trong commit đó; dùng source snapshot và phiên bản notebook làm định danh chính xác cho lượt train. Khi bàn giao PR, ghi hash commit thực tế của mã bàn giao bên cạnh các snapshot trên.

### 8.2. Lệnh tái lập chính

Chạy từ gốc repo trong môi trường Python tương thích; với `--device cuda` cần GPU và bản PyTorch có CUDA. Lệnh staging bên dưới yêu cầu đã giải nén archive AutoSplice vào thư mục nguồn chứa `Authentic/`, `Forged_JPEG75/` và `Mask/`.

```bash
python -m pip install -e '.[deep]'
python -m aletheia.datasets.stage_autosplice \
  --source data/raw/autosplice \
  --output-root data/raw/autosplice-split-repro
```

Trainer chọn YAML theo biến thể. [RGB](../configs/ai_deep/rgb.yaml), [SRM](../configs/ai_deep/srm.yaml) và [RGB+SRM](../configs/ai_deep/rgb-srm.yaml) hiện chạy lần lượt 68, 20 và 9 epoch, theo epoch của các checkpoint bàn giao. Cả ba dùng kích thước `256×256`, LR `0.001`, seed `42` và batch 64. Dừng sớm mặc định tắt để chạy đủ số epoch đã đặt. Thí nghiệm gốc ở mục 6 dùng batch lần lượt 64, 32 và 32, với giới hạn 100 epoch và `patience=10` để khảo sát nhiều mốc. YAML tùy chỉnh truyền qua `--config` ghi đè cấu hình của biến thể. Cờ truyền trực tiếp có ưu tiên cao nhất.

Huấn luyện và lưu checkpoint ở các mốc 10 epoch bằng các lệnh sau. Dùng cùng các lệnh này trên máy local, Colab hoặc Kaggle sau khi chuẩn bị repo và dữ liệu. Chọn `--device cuda` khi runtime có GPU và PyTorch hỗ trợ CUDA.

```sh
python -m aletheia.analyzers.ai_deep.train --variant rgb --split-root data/raw/autosplice-split-repro --output-dir outputs/ai-deep-repro/train/rgb --benchmark-every 10 --device auto
python -m aletheia.analyzers.ai_deep.train --variant srm --split-root data/raw/autosplice-split-repro --output-dir outputs/ai-deep-repro/train/srm --benchmark-every 10 --device auto
python -m aletheia.analyzers.ai_deep.train --variant rgb-srm --split-root data/raw/autosplice-split-repro --output-dir outputs/ai-deep-repro/train/rgb-srm --benchmark-every 10 --device auto
```

Để tái lập chấm điểm cho bộ bàn giao, dùng checkpoint đã lưu của đúng lượt. Ví dụ dưới đây chạy AutoSplice với RGB+SRM epoch 9:

```sh
python -m benchmarks.run_benchmark --dataset autosplice --analyzers ai_deep --data-root data/raw/autosplice-split-repro/test --attack none --ai-deep-checkpoint outputs/kaggle-ai-deep-256-milestones-results/aletheia-ai-deep-milestones/rgb-srm/6b5ea4aed4484be49dd1ad40853ce2ec/best-epoch-009.pt --ai-deep-device auto --output-dir outputs/ai-deep-repro/autosplice-test
python -m benchmarks.aggregate_results --output-dir outputs/ai-deep-repro/autosplice-test
```

Để chấm CocoGlide từ ZIP với runner kiểm tra đúng manifest và đúng ID train/validation trong báo cáo, dùng thư mục checkpoint đã tải có bố cục `<variant>/<run_id>/best.pt` và `report.json`. Ví dụ dưới đây dùng checkpoint `256` đã có đúng bố cục đó:

```bash
python -m aletheia.analyzers.ai_deep.run_ai_deep \
  --cocoglide data/raw/CocoGlide.zip \
  --checkpoints-from outputs/kaggle-ai-deep-256-milestones-results/aletheia-ai-deep-milestones \
  --device cuda --output-dir outputs/ai-deep-repro-cocoglide
```

Nếu cần lưu minh họa, dùng `--save-predictions` với runner trên GPU hoặc `--prediction-dir` với lệnh benchmark từng checkpoint. Lệnh tái lập ở đây chỉ là hướng dẫn, không phải một lượt benchmark mới đã chạy.

### 8.3. Hiện vật và trạng thái bàn giao

| Hiện vật | Đường dẫn lưu trong workspace |
|---|---|
| Bộ bàn giao `256`: 6 ZIP, CSV tổng hợp và JSON gốc Kaggle | [Danh sách ZIP](../outputs/ai-deep-submission/checkpoint-256/README.md) · [CSV](../outputs/ai-deep-submission/benchmark-main.csv) · [JSON gốc](../outputs/ai-deep-submission/source-json-256/aletheia-ai-deep-milestones/benchmark/) |
| Trọng số, log, heatmap và mask của sáu lượt bàn giao | [Bản ZIP đầy đủ lưu local](../outputs/ai-deep-submission/tham-khao/ban-day-du-256/README.md) |
| Benchmark `384` theo validation: CSV và 6 JSON gốc | [Thư mục benchmark `384`](../outputs/ai-deep-tuned-384/three-variant-benchmark/) |
| ZIP tham khảo cho `384` và RGB+SRM epoch 37 | [Danh sách hiện vật tham khảo](../outputs/ai-deep-submission/tham-khao/README.md) |
| Cấu hình khóa, `best.pt`, báo cáo huấn luyện `384` | [YAML](../outputs/ai-deep-tuned-384/configs/) · [Checkpoint và report](../outputs/ai-deep-tuned-384/best/) |
| Benchmark `256` theo mốc | [CSV 52 dòng](../outputs/kaggle-ai-deep-256-benchmark-v2-results/aletheia-ai-deep-milestones/milestone-benchmark.csv) · [Thư mục kết quả](../outputs/kaggle-ai-deep-256-benchmark-v2-results/) |
| Trọng số, train report và metadata từng mốc `256` | [Thư mục checkpoint đã thu hồi](../outputs/kaggle-ai-deep-256-milestones-results/aletheia-ai-deep-milestones/) |
| DinoLizer: báo cáo và CSV 2 shard | [Thư mục kết quả](../outputs/kaggle-dinolizer-cocoglide-results/aletheia-dinolizer-cocoglide/) |
| Code và config | [AI-deep](../src/aletheia/analyzers/ai_deep/) · [Config RGB](../configs/ai_deep/rgb.yaml) · [Config SRM](../configs/ai_deep/srm.yaml) · [Config RGB+SRM](../configs/ai_deep/rgb-srm.yaml) |
| Danh sách mẫu | [AutoSplice](../data/splits/autosplice.csv) · [CocoGlide](../data/splits/cocoglide.csv) |

| Tập test (`256×256`) | Run ID RGB-only epoch 68 | Run ID SRM-only epoch 20 | Run ID RGB+SRM epoch 9 |
|---|---|---|---|
| AutoSplice JPEG-75 | `62bc372bb471470483e6565dcb642b1e` | `a8742c38892046c29dc42fc0a9379392` | `6c92687e6a304be1b6dee9d645eafb9f` |
| CocoGlide | `70f057728fb1475889ca1e8dcf1c9301` | `d3cf05566b2f4208b11db0071c26dc10` | `3bd6a862545041cfbb20eb71d6e87089` |

Mỗi ZIP bàn giao có JSON benchmark gốc, CSV ghi sáu metric và độ phủ, danh sách ID test, cấu hình, và README ghi lệnh chạy, mã commit và giải thích ca sai của checkpoint đó trên cả hai tập test. Thư mục `failure-case/` chứa ảnh và hình đối chiếu của tập test tương ứng với ZIP. Các ca sai được suy luận lại trên CPU từ checkpoint của từng lượt. Trọng số, log và các file chứng cứ riêng nằm trong bản ZIP đầy đủ lưu local. Sáu ZIP bàn giao chưa được tải lên Drive.

Theo [quy ước bàn giao](../PHANCONG.md#nộp-kết-quả-benchmark-zip-trên-google-drive-không-nộp-lên-git), đóng ZIP riêng theo bộ test và lượt chạy với tên `ai_deep_<dataset>_<run_id>.zip`, nộp vào `Project - CS232/Hưng Hoàng/` trên Drive. Ghi `run_id`, kết luận và link ZIP trong PR; không commit `outputs/`, checkpoint, ZIP, ảnh kết quả, dataset gốc hay thông tin đăng nhập.

## 9. Giới hạn của kết luận

1. **So sánh nhánh:** batch và số tham số khác nhau; một seed chưa đủ để đánh giá mức chênh nhỏ có ổn định hay không. Không diễn giải chênh điểm như tác động nhân quả thuần của một nhánh.
2. **So sánh độ phân giải:** cùng batch theo nhánh và cùng split, nhưng việc resize toàn ảnh làm thay đổi chi tiết và ngữ cảnh; hai kích thước có lịch sử train và ngưỡng riêng. Không chuyển kết luận từ AutoSplice sang CocoGlide một cách mặc định.
3. **Đánh giá theo mốc:** đã quan sát điểm trên CocoGlide, nên mọi cấu hình mới được đề xuất từ các đồ thị hoặc đỉnh test là thí nghiệm khám phá. Muốn xác nhận cải thiện ngoài miền, khóa cấu hình với validation và kiểm tra trên một tập ngoài miền chưa xem.
4. **Các phương án chưa thực nghiệm:** trọng số RGB/SRM riêng ở đầu ra, AdamW/weight decay, thay tỷ lệ top 1%, cửa sổ trượt cho Aletheia, và `512×512`. Không đưa các phương án này vào bảng kết quả đã thực hiện.

Kết luận phù hợp với dữ liệu hiện có là **SRM cung cấp tín hiệu hữu ích**, nhưng lợi thế của ghép RGB+SRM và của độ phân giải cao/thấp **phụ thuộc tập test và mục tiêu**. Vì nhiệm vụ chính là định vị, đặt macro pixel IoU ở vị trí nổi bật, kèm F1/MCC pixel và AUC/F1/accuracy ảnh để tránh đánh đồng hai bài toán.
