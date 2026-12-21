# Aletheia — Phân công nghiên cứu và chuẩn bị dữ liệu

Một vùng trời được ghép thêm có thể đánh lừa mắt người, nhưng nhịp nén JPEG hay hạt nhiễu của cảm biến đôi khi vẫn kể một câu chuyện khác. Aletheia đặt những dấu vết ấy cạnh bằng chứng từ mô hình học sâu để trả lời hai câu hỏi: **ảnh có dấu hiệu bị sửa không, và nếu có thì ở đâu?**

## Luồng tải dữ liệu: từ nguồn phát hành đến benchmark

**Chọn bộ dữ liệu → kiểm tra quyền sử dụng → tải và giải nén → sắp xếp ảnh và mask → chạy thử.** Loader chỉ đọc tệp có sẵn, không tự tải dữ liệu. Để thử luồng, chỉ cần chuẩn bị một bộ.

| Bộ dữ liệu và nơi lấy | Nội dung cần chuẩn bị dưới `data/raw/` |
|---|---|
| CASIA v2.0 · [Danh mục tải IMDLBenCo](https://scu-zjz.github.io/IMDLBenCo-doc/imdl_data_model_hub/data/IMDLdatasets.html) | Chọn đúng **CASIA v2.0**. Đặt ảnh thật vào `casia2/Au/`, ảnh sửa vào `casia2/Tp/`. Nếu có mask đã xác minh, đặt vào `casia2/masks/` với cùng tên gốc như ảnh sửa. |
| Columbia Uncompressed · [Columbia DVMM](https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp) | Đặt ảnh thật vào `columbia/4cam_auth/`, ảnh ghép vào `columbia/4cam_splc/`. Không dùng ảnh đường biên thay cho mask vùng ghép. |
| CoMoFoD · [Trang tải của VCL](https://www.vcl.fer.hr/comofod/download.html) | Chọn một nhóm kích thước. Trong `comofod/`, giữ các cặp cùng mã: `_O` là ảnh gốc, `_F` là ảnh sửa, `_B` là mask nếu có. Không trộn các bản hậu xử lý vào nhóm gốc. |
| AutoSplice · [Kho của nhóm tác giả](https://github.com/shanface33/AutoSplice_Dataset) | Xếp ảnh JPEG-75 theo danh sách đã chốt vào `autosplice/authentic/`, `autosplice/manipulated/` và mask vào `autosplice/masks/` nếu có. |
| CocoGlide · [Nhóm TruFor](https://github.com/grip-unina/TruFor) | Xếp riêng 512 cặp ảnh thật/ảnh chỉnh sửa vào `test/cocoglide/` theo [hướng dẫn](data/README.md#frozen-benchmark-splits). Chỉ dùng để kiểm thử ngoài AutoSplice. |

1. **Khi tải:** đọc điều kiện sử dụng hoặc xin quyền truy cập nếu cần. Ghi lại nguồn, phiên bản và tập con đã chọn để cả nhóm có thể lặp lại thí nghiệm. Không đưa ảnh lên Git hoặc chia sẻ lại trên Kaggle nếu giấy phép không cho phép.
2. **Khi giải nén:** giữ nguyên tệp ảnh, không mở rồi lưu lại; thao tác đó có thể làm mất dấu nén cần giám định. Mỗi thư mục chỉ chứa một phiên bản và một tập chia (train, validation hoặc test). Mask phải khớp kích thước và hướng lưu của ảnh. Thiếu mask thì để thiếu, không tạo mask đen. Xem [quy cách đầy đủ](data/README.md).
3. **Khi chạy thử:** từ thư mục gốc repo, dùng lệnh dưới đây sau khi đã xếp riêng CASIA validation theo manifest. `--data-root` trỏ tới **thư mục cha chứa `casia2/`**, không phải chính `casia2/`. Trên Kaggle, thay `data/raw/validation` bằng đường dẫn cha của split thực tế và chọn thư mục đầu ra có quyền ghi.

```sh
aletheia-benchmark --dataset casia2 --data-root data/raw/validation --analyzers jpeg_struct --attack none --output-dir outputs/validation
aletheia-aggregate --output-dir outputs/validation
```

**Dấu hiệu luồng chạy đúng ở giai đoạn này:** benchmark đọc được các mẫu và tạo báo cáo JSON; lệnh tổng hợp in bảng CSV. Analyzer chưa triển khai nên chỉ số chưa tính được là `null` trong JSON. Đây là kiểm tra đường đi của dữ liệu, không phải kết quả phát hiện ảnh giả.

## Quy trình benchmark chung

1. **Chốt đầu vào.** Mỗi người dùng cùng [CSV của từng dataset](data/README.md#frozen-benchmark-splits); không tự chia lại. Xếp ảnh theo `data/raw/<split>/<sample_id>`. Loader đọc thư mục, không tự lọc CSV: trước khi chạy, đối chiếu **tập ID**, không chỉ số lượng. Nếu thiếu hoặc thừa ID thì sửa thư mục trước. Mask và mọi bản biến đổi đi theo split của ảnh gốc.
2. **Train và chọn ngưỡng.** Chỉ mô hình học sâu dùng `autosplice/train` (thư mục `data/raw/train/autosplice/`). Trên validation, chọn checkpoint, cấu hình và ngưỡng cho từng phương pháp; ghi tiêu chí chọn ngưỡng mức ảnh và mức pixel. Sao chép `configs/default.yaml` sang `outputs/locked.yaml`, ghi `thresholds.image` và `thresholds.pixel` đã chọn trước khi chạy test. Nếu phương pháp dùng ngưỡng khác nhau, lưu một cấu hình riêng cho mỗi phương pháp. `0.5` mặc định không phải ngưỡng đã được chọn trên validation.
3. **Test.** Giữ nguyên cấu hình, checkpoint và ngưỡng. Chạy `--attack none` trước. Khi phép biến đổi đã hỗ trợ, chạy lại trên **cùng danh sách ID**, không chọn lại ngưỡng. Với CocoGlide, dùng nguyên checkpoint và ngưỡng từ AutoSplice; báo riêng, không gộp điểm hai bộ. PR #1 của Vi đã xem toàn bộ CASIA trước khi có split: ghi rõ đây là đánh giá hồi cứu.
4. **Fusion mức ảnh.** Thêm `--fusion --sample-scores` vào `aletheia-benchmark` để so sánh điểm từng module với fusion trên cùng `sample_id`. Fusion lấy trung bình các `score` khác `None`, không học trọng số. Ví dụ `(0.8, None, 0.4)` cho `0.6`; cả ba đều `None` thì không đưa ra kết luận. Không tạo heatmap fusion. Chọn `thresholds.fusion` trên validation rồi khóa lại khi chạy test. Kiểm tra `contributors_histogram`: chỉ có một nguồn chấm thì fusion bằng điểm của nguồn đó, không phải bằng chứng đa module.
5. **Báo cáo.** Tách kết quả validation khỏi test. Với mỗi *phương pháp × dataset × phép biến đổi*, ghi số ảnh được chấm/tổng số, AUC/F1/accuracy mức ảnh. Với ảnh có cả mask chuẩn và heatmap, báo số ảnh được đánh giá cùng IoU/F1/MCC trung bình theo ảnh; chỉ số không xác định giữ `null`. Gửi ZIP theo mục bàn giao bên dưới.

Ví dụ chạy **test CASIA** sau khi đã lưu cấu hình khóa cho `jpeg_struct`:

```sh
aletheia-benchmark --dataset casia2 --data-root data/raw/test --analyzers jpeg_struct --attack none --config outputs/locked.yaml --output-dir outputs/test
aletheia-aggregate --output-dir outputs/test
```

## Phân công cho bốn thành viên

Các đầu ra dưới đây là **mục tiêu bàn giao**, chưa phải tính năng đã hoàn thành. Đường dẫn module trong bảng tính từ `src/aletheia/`, trừ `benchmarks/` và `app/` ở gốc repo.

| Người phụ trách | Phạm vi sở hữu | Công việc và đầu ra cần bàn giao |
|---|---|---|
| **1 · Khánh Vi** | `analyzers/jpeg_struct/` | Đọc marker JPEG, bảng lượng tử DQT và EXIF từ byte gốc. Đối chiếu ELA, JPEG Ghost và dấu hiệu nén hai lần. Bàn giao bản đồ bất thường nén cùng bằng chứng giải thích được; phân biệt “đã nén lại” với “đã sửa nội dung”. |
| **2 · Thành Huy** | `analyzers/copymove_noise/` | So sánh Block-DCT, PatchMatch và SIFT/AKAZE + RANSAC trên các cặp vùng sao chép; khảo sát nhiễu DWT và dấu vết CFA. Bàn giao mặt nạ cặp vùng và bản đồ nhiễu, kèm ca đối chứng có hoa văn lặp tự nhiên. |
| **3 · Hưng Hoàng** | `analyzers/ai_deep/` | Khảo sát phổ FFT và tín hiệu SRM, phát triển mạng phân đoạn hai nhánh RGB–tần số cho AI inpainting. Bàn giao bản đồ xác suất cùng kích thước ảnh và so sánh hai nhánh với từng nhánh riêng trên cùng tập kiểm thử. |
| **4 · Gia Huy** | `fusion/`, `attacks/`, `reporting/`, `benchmarks/`, `app/` | Hợp nhất bằng chứng từ ba module; đo thay đổi sau nén JPEG, resize, chụp lại màn hình, thêm nhiễu, làm mờ và chỉnh màu. Bàn giao quyết định hợp nhất, bảng benchmark so với ảnh chưa biến đổi, giao diện demo và báo cáo PDF. |

### Nhiệm vụ bắt buộc: tự chạy và giải thích thực nghiệm

Mỗi người tự chạy phương pháp mình phụ trách; không chỉ bàn giao mã nguồn. Dùng [danh sách `sample_id` đã chốt và hướng dẫn xếp theo split](data/README.md#frozen-benchmark-splits) cho CASIA JPEG, CoMoFoD small, AutoSplice JPEG-75 và CocoGlide. Chọn ngưỡng trên validation; không điều chỉnh theo kết quả test. Columbia không nằm trong benchmark đã chốt.

| Người thực hiện | Thực nghiệm và câu hỏi cần trả lời |
|---|---|
| **Khánh Vi** | Trên các tệp JPEG của **CASIA v2.0**, chạy riêng ELA, JPEG Ghost và phát hiện nén hai lần trên cùng mẫu. Phương pháp nào định vị được vùng ghép, phương pháp nào chỉ báo ảnh đã nén lại? Không chuyển ảnh không có bitstream JPEG sang JPEG để lấy điểm. |
| **Thành Huy** | Trên **CoMoFoD**, so sánh Block-DCT, PatchMatch và SIFT/AKAZE + RANSAC trên cùng cặp `_O`/`_F` và mask `_B`; phân tích ảnh hưởng của xoay, đổi tỷ lệ và hoa văn lặp tự nhiên. |
| **Hưng Hoàng** | Trên **AutoSplice JPEG-75**, so sánh nhánh RGB, nhánh SRM/tần số và mô hình hai nhánh trên cùng tập test. Khóa checkpoint và ngưỡng đã chọn trên AutoSplice, sau đó báo cáo riêng kết quả trên **CocoGlide** để đánh giá khả năng định vị trên bộ khác. |
| **Gia Huy** | Trên **bốn bộ đã chốt**, chạy từng analyzer với `--attack none` làm mốc. Dùng quy tắc fusion cố định, không học trọng số. So sánh fusion với từng module, ảnh sau biến đổi với ảnh chưa biến đổi trên cùng danh sách ảnh. Báo cáo cả thay đổi chất lượng lẫn số mẫu có kết quả. |

**Bàn giao:** Mỗi người nộp JSON và bảng CSV theo từng *phương pháp × dataset*, kèm lệnh chạy, mã commit, danh sách mẫu test, cấu hình, ngưỡng và seed/checkpoint nếu có. Báo cáo AUC/F1/accuracy mức ảnh; chỉ tính IoU/F1/MCC mức pixel trên mẫu có cả mask chuẩn và bản đồ dự đoán. Ghi số mẫu được chấm trên tổng số, giữ `null` khi không tính được chỉ số và giải thích ít nhất một ca sai hoặc thiếu bằng chứng.

Ba người phụ trách analyzer có thể thực nghiệm độc lập ngay khi phương pháp của mình trả kết quả. CLI chọn module qua `--analyzers`; chủ module cần ghi rõ cấu hình của từng biến thể. Chạy stub chỉ kiểm tra luồng, không phải kết quả thực nghiệm.

### Nộp kết quả benchmark: ZIP trên Google Drive, không nộp lên Git

1. Mở thư mục chung [Project - CS232 trên Google Drive](https://drive.google.com/drive/folders/1F-kNaT3pwP8EHAENdsTv8K6cTu-Wffyc?usp=sharing). Ngay trong đó, chọn **Mới → Thư mục** và đặt **đúng tên của mình**: `Khánh Vi`, `Thành Huy`, `Hưng Hoàng` hoặc `Gia Huy`. Nếu đã có thư mục mang tên mình thì dùng lại. Nếu không có quyền tạo thư mục hoặc tải tệp lên, hãy xin quyền chỉnh sửa từ chủ thư mục.
2. **Mỗi lần chạy, đóng gói toàn bộ kết quả thành một tệp `.zip`.** Gói phải có báo cáo JSON gốc, bảng CSV tổng hợp và ghi chú tái lập (lệnh chạy, mã commit, phiên bản dataset, danh sách mẫu test, cấu hình, ngưỡng, seed và mã checkpoint nếu có). Đính kèm các đầu ra thực tế của lần chạy: log, biểu đồ, heatmap/mask dự đoán, phân tích ca sai và báo cáo PDF nếu đã tạo. Không đóng gói dataset gốc, ảnh bị hạn chế chia sẻ, `.env` hoặc thông tin đăng nhập.
3. Đặt tên ZIP theo `<module>_<dataset>_<run_id>.zip` để không ghi đè lần chạy trước. **Tải nguyên tệp ZIP** vào thư mục cá nhân, không tải từng file rời. Ví dụ: `Project - CS232/Khánh Vi/jpeg_struct_casia2_<run_id>.zip`. Kiểm tra nhóm mở được liên kết tới tệp trước khi bàn giao.
4. **Git lưu mã nguồn, cấu hình và tài liệu; Drive lưu kết quả đầy đủ.** Giữ bản kết quả local trong `outputs/`. Trong PR, chỉ ghi `run_id`, kết luận ngắn và liên kết Drive tới đúng tệp ZIP; không commit ZIP, log, ảnh kết quả hay cả thư mục `outputs/`.

**Cách ghép nhánh:** Mỗi người sửa module và file test riêng. Ba analyzer đã có tên trong registry nên không cần sửa registry khi thay phần triển khai. Nếu cần đổi hợp đồng `core/`, cấu hình dùng chung hoặc quy cách dataset, thống nhất qua một PR riêng trước khi các nhánh sử dụng thay đổi đó.
