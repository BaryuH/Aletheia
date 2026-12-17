# Aletheia — Phân công nghiên cứu và chuẩn bị dữ liệu

Một vùng trời được ghép thêm có thể đánh lừa mắt người, nhưng nhịp nén JPEG hay hạt nhiễu của cảm biến đôi khi vẫn kể một câu chuyện khác. Aletheia đặt những dấu vết ấy cạnh bằng chứng từ mô hình học sâu để trả lời hai câu hỏi: **ảnh có dấu hiệu bị sửa không, và nếu có thì ở đâu?**

## Luồng tải dữ liệu: từ nguồn phát hành đến benchmark

**Chọn bộ dữ liệu → kiểm tra quyền sử dụng → tải và giải nén → sắp xếp ảnh và mask → chạy thử.** Loader chỉ đọc tệp có sẵn, không tự tải dữ liệu. Để thử luồng, chỉ cần chuẩn bị một bộ.

| Bộ dữ liệu và nơi lấy | Nội dung cần chuẩn bị dưới `data/raw/` |
|---|---|
| CASIA v2.0 · [Danh mục tải IMDLBenCo](https://scu-zjz.github.io/IMDLBenCo-doc/imdl_data_model_hub/data/IMDLdatasets.html) | Chọn đúng **CASIA v2.0**. Đặt ảnh thật vào `casia2/Au/`, ảnh sửa vào `casia2/Tp/`. Nếu có mask đã xác minh, đặt vào `casia2/masks/` với cùng tên gốc như ảnh sửa. |
| Columbia Uncompressed · [Columbia DVMM](https://www.ee.columbia.edu/ln/dvmm/downloads/authsplcuncmp) | Đặt ảnh thật vào `columbia/4cam_auth/`, ảnh ghép vào `columbia/4cam_splc/`. Không dùng ảnh đường biên thay cho mask vùng ghép. |
| CoMoFoD · [Trang tải của VCL](https://www.vcl.fer.hr/comofod/download.html) | Chọn một nhóm kích thước. Trong `comofod/`, giữ các cặp cùng mã: `_O` là ảnh gốc, `_F` là ảnh sửa, `_B` là mask nếu có. Không trộn các bản hậu xử lý vào nhóm gốc. |
| AutoSplice · [Kho của nhóm tác giả](https://github.com/shanface33/AutoSplice_Dataset) | Dựa vào nhãn phát hành để xếp ảnh vào `autosplice/authentic/`, `autosplice/manipulated/` và mask vào `autosplice/masks/` nếu có. Nếu dùng [CocoGlide](https://github.com/grip-unina/TruFor) thay thế, giữ cùng cấu trúc nhưng dùng thư mục gốc riêng, không trộn hai bộ. |

1. **Khi tải:** đọc điều kiện sử dụng hoặc xin quyền truy cập nếu cần. Ghi lại nguồn, phiên bản và tập con đã chọn để cả nhóm có thể lặp lại thí nghiệm. Không đưa ảnh lên Git hoặc chia sẻ lại trên Kaggle nếu giấy phép không cho phép.
2. **Khi giải nén:** giữ nguyên tệp ảnh, không mở rồi lưu lại; thao tác đó có thể làm mất dấu nén cần giám định. Mỗi thư mục chỉ chứa một phiên bản và một tập chia (train, validation hoặc test). Mask phải khớp kích thước và hướng lưu của ảnh. Thiếu mask thì để thiếu, không tạo mask đen. Xem [quy cách đầy đủ](data/README.md).
3. **Khi chạy:** từ thư mục gốc repo, dùng lệnh dưới đây sau khi đã chuẩn bị CASIA. `--data-root` trỏ tới **thư mục cha chứa `casia2/`**, không phải chính `casia2/`. Trên Kaggle, thay `data/raw` bằng đường dẫn cha thực tế dưới `/kaggle/input/` nếu dữ liệu đã đúng cấu trúc; nếu cần sắp xếp lại, dùng `/kaggle/working/`. Chọn thư mục đầu ra có quyền ghi.

```sh
aletheia-benchmark --dataset casia2 --data-root data/raw --analyzers jpeg_struct --attack none --output-dir outputs
aletheia-aggregate --output-dir outputs
```

**Dấu hiệu luồng chạy đúng ở giai đoạn này:** benchmark đọc được các mẫu và tạo báo cáo JSON; lệnh tổng hợp in bảng CSV. Analyzer chưa triển khai nên chỉ số chưa tính được là `null` trong JSON. Đây là kiểm tra đường đi của dữ liệu, không phải kết quả phát hiện ảnh giả.

## Phân công cho bốn thành viên

Các đầu ra dưới đây là **mục tiêu bàn giao**, chưa phải tính năng đã hoàn thành. Đường dẫn module trong bảng tính từ `src/aletheia/`, trừ `benchmarks/` và `app/` ở gốc repo.

| Người phụ trách | Phạm vi sở hữu | Công việc và đầu ra cần bàn giao |
|---|---|---|
| **1 · Khánh Vi** | `analyzers/jpeg_struct/` | Đọc marker JPEG, bảng lượng tử DQT và EXIF từ byte gốc. Đối chiếu ELA, JPEG Ghost và dấu hiệu nén hai lần. Bàn giao bản đồ bất thường nén cùng bằng chứng giải thích được; phân biệt “đã nén lại” với “đã sửa nội dung”. |
| **2 · Thành Huy** | `analyzers/copymove_noise/` | So sánh Block-DCT, PatchMatch và SIFT/AKAZE + RANSAC trên các cặp vùng sao chép; khảo sát nhiễu DWT và dấu vết CFA. Bàn giao mặt nạ cặp vùng và bản đồ nhiễu, kèm ca đối chứng có hoa văn lặp tự nhiên. |
| **3 · Hưng Hoàng** | `analyzers/ai_deep/` | Khảo sát phổ FFT và tín hiệu SRM, phát triển mạng phân đoạn hai nhánh RGB–tần số cho AI inpainting. Bàn giao bản đồ xác suất cùng kích thước ảnh và so sánh hai nhánh với từng nhánh riêng trên cùng tập kiểm thử. |
| **4 · Gia Huy** | `fusion/`, `attacks/`, `reporting/`, `benchmarks/`, `app/` | Hợp nhất bằng chứng từ ba module; đo thay đổi sau nén JPEG, resize, chụp lại màn hình, thêm nhiễu, làm mờ và chỉnh màu. Bàn giao quyết định hợp nhất, bảng benchmark so với ảnh chưa biến đổi, giao diện demo và báo cáo PDF. |

**Cách ghép nhánh:** Mỗi người sửa module và file test riêng. Ba analyzer đã có tên trong registry nên không cần sửa registry khi thay phần triển khai. Nếu cần đổi hợp đồng `core/`, cấu hình dùng chung hoặc quy cách dataset, thống nhất qua một PR riêng trước khi các nhánh sử dụng thay đổi đó.
