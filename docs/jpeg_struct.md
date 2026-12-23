# jpeg_struct: tài liệu học và lộ trình

Câu hỏi module này trả lời: **lịch sử nén JPEG của ảnh có nhất quán không, và nếu không thì vùng nào lệch?**

## 1. Ý tưởng gốc

JPEG nén mỗi khối 8×8 như sau:

1. Đổi RGB sang YCbCr, thường giảm độ phân giải Cb, Cr vì mắt kém nhạy với màu.
2. Trừ 128, rồi biến đổi DCT. Khối 64 pixel thành 64 hệ số tần số; góc trên trái là tần số thấp.
3. **Lượng tử hóa:** `k = round(hệ_số / q)`. Bước này mất thông tin, và là nguồn gốc của mọi dấu vết ta tìm.
4. Ghi `k` bằng mã Huffman. Bước này không mất thông tin.

Khi giải nén, hệ số được dựng lại là `k × q`, nên nó **luôn là bội của q**. Ảnh từng nén với bảng Q mang dấu "bội của Q". Nếu cắt một vùng từ ảnh khác dán vào, vùng đó mang dấu khác hoặc không có dấu.

Bảng lượng tử (DQT) là 64 giá trị `q`, mỗi tần số một giá trị. `q` lớn ở tần số cao vì mắt ít thấy chi tiết mịn.

## 2. Bốn nguồn bằng chứng

| Phương pháp | Cách làm | Vì sao hoạt động | Khi nào thất bại |
|---|---|---|---|
| Marker, DQT, EXIF | Đọc thẳng byte của file | File ghi lại lần lưu **cuối cùng** | Không định vị được vùng sửa; EXIF xóa hoặc sửa dễ dàng |
| ELA | Nén lại ở một quality, lấy trị tuyệt đối của hiệu | Vùng đã nén cùng mức gần như không đổi; vùng khác đổi nhiều hơn | Cạnh và hoa văn luôn sáng dù là ảnh thật; nhiều lần lưu lại làm mờ khác biệt |
| JPEG Ghost | Nén lại ở **nhiều** quality, tìm mức cho sai khác nhỏ nhất ở từng vùng | Sai khác chạm đáy ở đúng mức vùng đó từng được nén | Vùng dán lệch lưới 8×8; vùng dán từng nén ở mức cao hơn lần lưu cuối |
| Nén hai lần (DQ) | Xem histogram hệ số DCT của từng tần số | Hai lần làm tròn tạo khoảng trống hoặc đỉnh tuần hoàn | Hai lần dùng cùng bảng Q; lần nén sau thô hơn nhiều; vùng quá nhỏ |

### Ví dụ số cho nén hai lần

Cho các hệ số từ -30 đến 30. Đếm số lần xuất hiện của mỗi giá trị `k`:

| k | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Nén một lần, q=2 | 3 | 1 | 3 | 1 | 3 | 1 | 3 | 1 | 3 | 1 | 3 |
| Nén q=5 rồi q=2 | 5 | **0** | 5 | **0** | **0** | 5 | **0** | **0** | 5 | **0** | 5 |

Sau lần đầu chỉ còn các giá trị 0, 5, 10, 15... Chia tiếp cho 2 thì không thể ra 1, 3, 4, 6, 7, 9. Các ô trống lặp lại mỗi 5 bin. (Dao động 3/1 ở hàng đầu là do ví dụ dùng số nguyên và cách làm tròn nửa về số chẵn.)

**Từ phát hiện đến định vị:** nền của ảnh ghép đã nén hai lần nên histogram có chu kỳ. Vùng dán thường mất dấu nén lần một (lệch lưới, bị co giãn), nên phân bố không có chu kỳ. Khối nào rơi vào các bin "đáng lẽ trống" thì đáng ngờ. Lin và cộng sự biến ý này thành xác suất Bayes cho từng khối.

### "Đã nén lại" khác "đã sửa nội dung"

Đăng ảnh lên mạng xã hội cũng làm ảnh bị nén hai lần. Dấu vết nén hai lần **đồng đều toàn ảnh** chỉ chứng minh ảnh đã lưu lại. Nghi ngờ sửa nội dung cần sự **không nhất quán giữa các vùng**. Vì `score` trong repo nghĩa là "bị sửa", ảnh chỉ bị nén lại không được nhận score cao; thông tin đó ghi vào `details`.

## 3. Bản đồ code

Trong `src/aletheia/analyzers/jpeg_struct/`:

| Thầy hỏi "chỗ nào làm việc này?" | Vị trí |
|---|---|
| Nhận biết JPEG theo nội dung, không theo đuôi file | `bitstream.py`, `is_jpeg` |
| Duyệt các đoạn marker | `bitstream.py`, `read_segments` |
| Bỏ qua dữ liệu pixel đã nén | `bitstream.py`, `_skip_scan` |
| Thứ tự zigzag | `bitstream.py`, `zigzag_order` |
| Đọc bảng lượng tử | `bitstream.py`, `parse_dqt` |
| Kích thước ảnh, lấy mẫu màu | `bitstream.py`, `parse_sof` |
| Ước lượng quality | `bitstream.py`, `standard_table` và `estimate_quality` |
| Đọc EXIF | `exif.py`, `parse_exif` và `_read_directory` |
| In ra để demo | `dump.py` |
| Chứng minh code đúng (bước 1) | `tests/test_jpeg_struct.py`, so với Pillow |
| Lấy kênh sáng Y | `dct.py`, `to_luma` |
| Ma trận DCT, biến đổi xuôi/ngược | `dct.py`, `dct_matrix`, `dct2`, `idct2` |
| Lượng tử hóa, mô phỏng lưu lại JPEG | `dct.py`, `quantize`, `dequantize`, `recompress` |
| "Khối này khác phần còn lại bao nhiêu" (z-score bền) | `maps.py`, `robust_z` |
| Đổi z thành 0..1, điểm cả ảnh, phóng ra kích thước pixel | `maps.py`, `squash`, `outlier_score`, `to_pixels` |
| ELA | `ela.py`, `ela` |
| JPEG Ghost | `ghost.py`, `ghost` |
| Tìm chu kỳ histogram | `double_quant.py`, `find_period` |
| Xác suất bị sửa của từng khối | `double_quant.py`, `double_quant` |
| Ghép tất cả, từ chối chấm ảnh không phải JPEG | `analyzer.py`, `JpegStructAnalyzer.analyze` |
| Chạy riêng một phương pháp | `JpegStructAnalyzer(methods=("ghost",), name="jpeg_ghost")` |
| Chứng minh code đúng (bước 2–6) | `tests/test_jpeg_methods.py`, trên ảnh ghép tự tạo |
| Chạy riêng 3 phương pháp, lưu điểm từng ảnh (bước 7) | `experiment.py` |

Đọc theo thứ tự: `bitstream.py` → `dct.py` → `maps.py` → `ela.py` → `ghost.py` → `double_quant.py` → `analyzer.py`.

### Các con số đã chọn và lý do

| Tham số | Giá trị | Vì sao |
|---|---|---|
| Kênh phân tích | Chỉ Y (độ sáng) | Bảng lượng tử độ sáng chi tiết nhất; Cb, Cr thường bị giảm độ phân giải |
| Quality của ELA | 90 | Mức hay dùng trong thực tế; chỉ ảnh hưởng độ tương phản của bản đồ |
| Dải quality của Ghost | 40, 45, ..., thấp hơn lần lưu cuối 5 | Từ mức lưu cuối trở lên, mọi khối đều khớp như nhau nên không còn thông tin |
| Tần số dùng cho nén hai lần | 12 tần số AC đầu theo zigzag | Tần số thấp có nhiều hệ số khác 0, histogram đủ dày |
| Ngưỡng chu kỳ | độ sâu ≥ 0.6 | Dưới mức này coi như không có dấu nén hai lần, phương pháp từ chối chấm |
| Ánh xạ z → 0..1 | z / (z + 3) | Khối lệch 3 độ lệch chuẩn bền so với khối điển hình thì bằng 0.5, đúng ngưỡng pixel mặc định |
| Điểm cả ảnh | phân vị 99 của bản đồ | Vùng sửa thường nhỏ; lấy trung bình sẽ làm nó chìm |

### Kết quả trên ảnh ghép tự tạo

- **Nén hai lần:** nền lưu ở quality 60 rồi 90, vùng dán chưa từng nén. Vùng dán sáng gấp hơn 2 lần nền. Chu kỳ đo được ở tần số (1,0) là 5, khớp lý thuyết 10/gcd(10,2).
- **Ghost:** vùng dán từng lưu ở quality 60, cả ảnh lưu lại ở 90. Vùng dán sáng gấp hơn 3 lần nền, và phương pháp tìm đúng quality 60.
- **ELA:** cho bản đồ nhưng không tách rõ vùng dán trong cả hai kịch bản. Đây là điểm yếu đã biết: lỗi nén phụ thuộc nhiều vào hoa văn hơn vào lịch sử.
- Ảnh chỉ nén một lần: nén hai lần không phát hiện chu kỳ và từ chối chấm, `recompressed = False`.

### Những đơn giản hóa cần nói thật khi bị hỏi

- Hệ số DCT được tính lại từ pixel đã giải mã chứ không giải mã Huffman, nên có sai số làm tròn nhỏ. Với bước lượng tử từ 2 trở lên, sai số này hiếm khi đổi giá trị `k`.
- Nén lại được mô phỏng bằng bảng chuẩn libjpeg trên kênh Y, không phải bộ mã hóa đầy đủ. Test cho thấy lệch so với libjpeg dưới 0.5 mức xám.
- Phần nén hai lần là bản rút gọn của Lin và cộng sự: giả sử vùng sửa phân bố đều trong một chu kỳ, cộng xác suất bằng trung bình thay vì nhân.
- Lưới 8×8 được giả định thẳng hàng với góc ảnh. Ảnh bị cắt lệch lưới sẽ làm Ghost và nén hai lần yếu đi.

## 4. Câu hỏi dễ gặp

**Vì sao đọc byte gốc mà không dùng ảnh đã giải mã?** Giải mã xong chỉ còn pixel; marker, DQT và EXIF biến mất.

**Làm sao biết hết một segment?** Hai byte sau marker là độ dài big-endian, tính cả chính nó. Riêng SOS có dữ liệu pixel theo sau mà không ghi độ dài, nên phải tìm marker kế tiếp.

**Nếu dữ liệu pixel chứa byte FF thì sao?** Bộ mã hóa ghi `FF 00`. Vì vậy `FF` theo sau bởi `00` không phải marker. `FF D0` đến `FF D7` là marker khởi động lại, vẫn nằm trong scan.

**Vì sao zigzag?** Nó xếp tần số thấp trước, cao sau. Sau lượng tử hóa các hệ số cao thường bằng 0, nên tạo dãy số 0 dài, nén tốt. Bảng DQT cũng lưu theo thứ tự này.

**Quality 75 có được ghi trong file không?** Không. File chỉ ghi bảng. Ta thử quality 1 đến 100 theo công thức libjpeg và chọn bảng gần nhất. Sai số 0 là bảng chuẩn; sai số lớn là bảng riêng của máy ảnh hoặc phần mềm, khi đó con số quality chỉ là xấp xỉ.

**EXIF ghi Photoshop thì ảnh giả?** Không. Có thể chỉ chỉnh sáng. Không có EXIF cũng không chứng minh gì, vì nhiều nền tảng tự xóa.

**Vì sao Columbia không cho kết quả?** Ảnh không nén, không có DQT. Đúng ra là trả `score=None`, nghĩa là "không có bằng chứng", không phải "ảnh thật". Đổi ảnh sang JPEG rồi chấm là tự tạo ra dấu vết.

## 5. Bẫy dữ liệu CASIA v2.0

- Phần lớn ảnh `Tp` là TIFF, còn `Au` là JPEG/BMP. Chỉ nhìn định dạng file đã đoán được nhãn khá tốt, nên **chỉ so sánh trên tập JPEG** và báo rõ bao nhiêu mẫu bị loại.
- **Đã kiểm chứng trên tập JPEG đã xếp: bảng lượng tử lộ đáp án.**

  | | Số ảnh | Số bảng khác nhau | Dùng bảng chuẩn libjpeg | Quality hay gặp |
  |---|---|---|---|---|
  | Au | 7.437 | 50 | 89,1% | 84, 90 |
  | Tp | 2.064 | 7 | 0% | 93 (92%) |

  Chỉ hỏi "bảng có phải chuẩn libjpeg không" đã tách được hai lớp, AUC khoảng 0,95, mà không phát hiện chỉnh sửa nào. Vì vậy `analyzer.py` không dùng loại bảng để tính điểm, và Ghost đi cùng một đường cho mọi ảnh.
- Ngay cả khi code không dùng bảng, ảnh giả CASIA được lưu lần cuối ở quality cao hơn (khoảng 93 so với 84–90). ELA với quality cố định vì thế có thể tách lớp nhờ **mức nén cuối**, không nhờ vùng sửa. Muốn biết phương pháp có định vị thật không, hãy xem chỉ số **pixel** (IoU/F1/MCC trên mask), không chỉ AUC mức ảnh.
- Không đưa tên phần mềm hay bảng DQT vào score để "ăn điểm" trên CASIA.

## 6. Lộ trình

| Bước | File dự kiến | Nội dung | Tự kiểm tra đã hiểu |
|---|---|---|---|
| 1 ✅ | `bitstream.py`, `exif.py` | Marker, DQT, EXIF | Chạy `dump` trên ảnh của mình và giải thích từng dòng |
| 2 ✅ | `dct.py` | DCT 8×8, lượng tử hóa, giải lượng tử bằng NumPy | Tính tay hệ số DC của một khối hằng; DCT rồi IDCT ra lại khối cũ |
| 3 ✅ | `ela.py` | Nén lại trong bộ nhớ, bản đồ sai khác | Nói được vì sao cạnh sáng mà không phải giả |
| 4 ✅ | `ghost.py` | Quét quality, trung bình theo khối, chuẩn hóa | Tự ghép ảnh giả và tìm đúng quality vùng dán |
| 5 ✅ | `double_quant.py` | Histogram DCT, chu kỳ, xác suất từng khối | Vẽ lại ví dụ số ở mục 2 trên ảnh thật |
| 6 ✅ | `analyzer.py` | Gộp thành `ForensicResult` | Phân biệt được score, heatmap và details |
| 7 ✅ | `experiment.py` | Chạy riêng ba phương pháp trên CASIA, kiểm tra Columbia | Giải thích một ca đúng và một ca sai |

Mỗi bước 3–5 nên thử trước trên ảnh ghép tự tạo, vì ở đó ta biết chắc vùng nào giả và quality nào đã dùng.

### Lưu ý khi ghép vào repo

- `tests/test_contracts.py` đã được sửa: tập `IMPLEMENTED` liệt kê module đã chạy được (hiện là `jpeg_struct`). Module trong tập này được kiểm tra hợp đồng thay vì bị bắt trả `not_implemented`. Cần báo nhóm thay đổi này.
- Bước 7 cần chấm ba phương pháp riêng. Hàm `evaluate()` trong `benchmarks/run_benchmark.py` nhận danh sách analyzer bất kỳ, nên có thể truyền ba analyzer với ba `name` khác nhau mà không sửa registry.
- Ngưỡng chọn trên validation, không chọn trên test.

## 7. Chạy theo split đã chốt

Xếp CASIA JPEG đúng [manifest](../data/splits/casia2.csv): 1.900 ảnh validation và 7.601 ảnh test. Chạy trên `data/raw/validation` để chọn ngưỡng; sau đó khóa một file cấu hình cho mỗi phương pháp, giữ cấu trúc của `configs/default.yaml` với hai giá trị `thresholds.image` và `thresholds.pixel` đã chọn. Ví dụ chạy ELA trên test sau khi đã lưu cấu hình:

```sh
python -m aletheia.analyzers.jpeg_struct.experiment --dataset casia2 --data-root data/raw/test --variant jpeg_ela --config outputs/ela-locked.yaml --thresholds-chosen-on validation --output-dir outputs/test
```

Lặp lại với `--variant jpeg_ghost` và `--variant jpeg_dq` cùng file cấu hình tương ứng. Không dùng `--every` khi báo cáo đủ tập. Nếu không truyền `--variant`, cả ba phương pháp dùng **chung** cặp ngưỡng của `--config`. Cờ `--thresholds-chosen-on validation` chỉ ghi nhận nguồn ngưỡng do người chạy khai báo, không tự chọn ngưỡng. Bỏ cờ khi chưa có thông tin: `chosen_on` là `null`, kể cả với config tùy chỉnh.

### Kết quả trên split đã chốt

Code tại commit `d8c517e`, không có thay đổi chưa commit. Tập ID của mỗi split trên đĩa khớp tuyệt đối với manifest. **Đây là đánh giá hồi cứu:** toàn bộ CASIA đã được xem ở lần khảo sát bên dưới trước khi có split, nên tập test không phải dữ liệu chưa từng thấy.

**Chọn ngưỡng (chỉ trên 1.900 ảnh validation).** Tiêu chí chốt trước khi xem số, quét 0.01 đến 1.00, hòa thì lấy ngưỡng gần 0.5 nhất:

- Mức ảnh: tối đa balanced accuracy (trung bình tỉ lệ đúng của ảnh thật và ảnh giả). Đoán một đáp án cho mọi ảnh luôn được 0.5, nên không hưởng lợi từ việc tập lệch 78/22.
- Mức pixel: tối đa MCC trung bình theo ảnh. Tô kín cả ảnh được 0.

| Phương pháp | Ngưỡng ảnh | Balanced accuracy | Ngưỡng pixel | MCC pixel |
|---|---|---|---|---|
| ELA | 0.37 | 0.507 | 0.32 | 0.093 |
| Ghost | 0.91 | 0.505 | 0.29 | 0.044 |
| Nén hai lần | 0.65 | 0.541 | 0.53 | 0.182 |

**Test: 7.601 ảnh (5.950 thật, 1.651 giả, 1.644 mask), ngưỡng giữ nguyên.**

Mức ảnh:

| Phương pháp | Run | Ảnh chấm | AUC [khoảng tin cậy 95%] | F1 | Accuracy | Balanced accuracy |
|---|---|---|---|---|---|---|
| ELA | `ffcf55cc…` | 7.601 | 0.410 [0.398, 0.425] | 0.317 | 0.342 | 0.472 |
| Ghost | `47d352b2…` | 7.599 | 0.398 [0.384, 0.416] | 0.022 | 0.780 | 0.502 |
| Nén hai lần | `abf1b4a3…` | 6.840 | 0.503 [0.486, 0.519] | 0.165 | 0.705 | 0.500 |

Mức pixel, trung bình theo ảnh:

| Phương pháp | Ảnh đánh giá | IoU | F1 | MCC | AUC pixel, trung vị |
|---|---|---|---|---|---|
| ELA | 1.644 | 0.059 | 0.096 | 0.041 | 0.590 |
| Ghost | 1.644 | 0.094 | 0.148 | 0.075 | 0.579 |
| Nén hai lần | 1.502 | 0.178 | 0.239 | 0.182 | 0.703 |
| Đối chứng: tô kín cả ảnh | 1.644 | | 0.172 | 0 | 0.5 |

Cách đọc:

- **Chỉ nén hai lần định vị được vùng ghép.** MCC trên test bằng đúng mức trên validation (0.182), nên ngưỡng không bị khớp quá mức. F1 của ELA và Ghost còn thấp hơn việc tô kín cả ảnh.
- **Không phương pháp nào phân loại được ảnh thật/giả.** Accuracy 0.780 của Ghost không phải thành tích: 78% tập test là ảnh thật, và Ghost gần như luôn trả lời "thật" (chỉ phát hiện 1,2% ảnh giả).
- Trên test, 5.332 / 5.950 ảnh thật (90%) cũng có dấu nén hai lần, nên "đã nén lại" không phải bằng chứng sửa ảnh.
- Đối chứng lối tắt trên test: chỉ dùng loại bảng lượng tử đạt AUC 0.949, chỉ dùng quality ước lượng đạt 0.907. Module không dùng các lối tắt này.

### Kết quả khảo sát trước khi chốt split

Lệnh chạy cũ (từ thư mục `Aletheia`):

```sh
python -m aletheia.analyzers.jpeg_struct.experiment --dataset casia2 --data-root data/raw_jpeg --output-dir outputs
```

Run `e4766aac5a494b37897dbd5c4f055350`, CASIA v2.0 tập JPEG: 7.437 ảnh thật, 2.064 ảnh giả, 2.056 mask. Ngưỡng 0.5 mặc định, **chưa chọn trên validation** vì nhóm chưa chốt tập chia.

| Phương pháp | Số ảnh chấm | AUC ảnh | AUC ảnh, chỉ ảnh bảng không chuẩn | F1 pixel @0.5 | MCC pixel @0.5 | AUC pixel (không ngưỡng), trung vị |
|---|---|---|---|---|---|---|
| ELA | 9.501 / 9.501 | 0.418 | 0.525 | 0.056 | 0.047 | 0.606 |
| Ghost | 9.499 / 9.501 | 0.392 | 0.472 | 0.076 | 0.043 | 0.571 |
| Nén hai lần | 8.469 / 9.501 | 0.506 | 0.453 | 0.252 | 0.163 | 0.703 |
| Chỉ dùng quality ước lượng (đối chứng) | | 0.901 | | | | |
| Chỉ hỏi "bảng có chuẩn không" (đối chứng) | | 0.945 | | | | |

AUC pixel không ngưỡng là xác suất một pixel trong vùng sửa sáng hơn một pixel ngoài vùng, tính trên từng ảnh có mask rồi lấy trung vị. Bằng 0.5 nghĩa là bản đồ không chứa thông tin.

Columbia (run `e6445cb747ce491ba6352edeaa785c24`): cả 363 ảnh TIFF đều bị từ chối chấm (`no_jpeg_bitstream`). Không chuyển sang JPEG để lấy điểm.

### Trả lời câu hỏi thực nghiệm

**Phương pháp nào định vị được vùng ghép?** Nén hai lần: trung vị AUC pixel 0.70, và trên 79% ảnh giả bản đồ xếp pixel vùng sửa cao hơn nền. ELA và Ghost chỉ nhỉnh hơn ngẫu nhiên (0.61 và 0.57).

**Phương pháp nào chỉ báo "đã nén lại"?** Không phương pháp nào phân biệt được ảnh thật với ảnh giả ở mức ảnh (AUC 0.39–0.51). Lý do: **89% ảnh thật trong CASIA cũng đã bị nén hai lần** (6.625 / 7.437), nên "đã nén lại" không phải bằng chứng sửa ảnh. Đây chính là lý do điểm của module chỉ dựa trên sự không nhất quán giữa các vùng.

**Vì sao điểm mức ảnh kém trong khi bản đồ có tín hiệu?** Điểm ảnh lấy phân vị 99 của bản đồ, tức là đo vùng nổi bật nhất. Ảnh thật có cạnh và hoa văn cũng tạo vùng nổi bật đó (thấy rõ ở ELA), nên điểm không tách được hai lớp. Đổi cách tính điểm phải làm trên tập validation, không chỉnh theo kết quả này.

**Vì sao không báo AUC 0.95?** Con số đó đạt được chỉ bằng cách hỏi file dùng bảng lượng tử nào, không phát hiện chỉnh sửa nào. Khi chỉ giữ ảnh có bảng không chuẩn (811 ảnh thật, 2.064 ảnh giả), AUC của ba phương pháp vẫn quanh 0.5, xác nhận module không ăn theo lối tắt này.

### Phân tích hai ca

Cả hai vùng ghép đều lấy từ `Au_nat_00095.jpg` (cồn cát dưới trời xanh, quality 80); hai ảnh nền khác nhau. Hình (chỉ giữ trên máy vì chứa ảnh CASIA): `case_dq_success.png`, `case_dq_failure.png`. "Số lần gặp" dưới đây là của hệ số (0,1), ở các mức `|k|` = 0, 1, 2, 3, 4, 5.

- **Thành công:** `Tp_D_NRN_M_N_nat10143_nat00095_12035.jpg`. Nền là thung lũng `Au_nat_10143.bmp`, vùng dán là bãi cát. Tuy là file BMP, ảnh nền vẫn mang dấu nén JPEG cũ: lưu thử ở các quality thì sai khác chạm đáy ở 65. Hệ số (0,1) của nền qua `q = 8` rồi `q = 4`, nên gần như chỉ có `k` chẵn: 1250, 1, 1143, 1, 515, 1. Bãi cát bị phóng to khoảng 1,65 lần khi ghép nên mất dấu quality 80, và có cả `k` lẻ: 216, 334, 182, 105, 74, 42. Nén hai lần khoanh đúng vùng cát (AUC pixel 1.00). ELA sáng ở hàng cây, tức là sáng theo hoa văn chứ không theo vùng sửa (0.41). Ghost không thấy vùng cát (0.19), phù hợp với việc vùng này không còn đáy sai khác ở quality cũ.
- **Thất bại:** `Tp_D_NRN_M_N_nat10107_nat00095_11485.jpg`. Nền là ngọn núi `Au_nat_10107.jpg`, vùng dán là bầu trời. Bản đồ nén hai lần bị đảo ngược (AUC pixel 0.004). Ảnh nền gốc dùng cùng bảng lượng tử với lần lưu cuối, nên nén lại không tạo ô trống: 71, 149, 122, 109, 99, 71. Chỉ 2 trong 12 tần số vượt ngưỡng, với chu kỳ 12 và 11, nhiều khả năng là nhiễu. Trời lại gần phẳng, chỉ 31% hệ số được xét khác 0 (núi: 84%), nên có ít dữ liệu để chấm. Ghost sáng đúng vùng trời (0.96), nhưng vùng này không có đáy sai khác ở quality 80 như ảnh nguồn, nên có thể chỉ là trùng hợp do độ phẳng chứ không phải "bóng ma" quality.

Bài học: nén hai lần mạnh khi nền có dấu nén hai lần rõ còn vùng dán thì không; nó mất chỗ dựa khi hai lần nén dùng cùng bảng lượng tử. ELA bị hoa văn chi phối. Đuôi file (như `.bmp`) không cho biết lịch sử nén.

## 8. Tài liệu gốc

- Krawetz, *A Picture's Worth...* (2007), nguồn của ELA: [bản PDF](https://www.blackhat.com/presentations/bh-usa-07/Krawetz/Whitepaper/bh-usa-07-krawetz-WP.pdf)
- Farid, *Exposing Digital Forgeries from JPEG Ghosts*, IEEE TIFS 4(1), 2009: [bản PDF](https://farid.berkeley.edu/downloads/publications/tifs09.pdf)
- Lin, He, Tang, Tang, *Fast, automatic and fine-grained tampered JPEG image detection via DCT coefficient analysis*, Pattern Recognition, 2009: [bản PDF](https://mmlab.ie.cuhk.edu.hk/2008/2009-PR-DCT.pdf)
- Về lệch định dạng trong CASIA v2.0: [arXiv 2607.06615](https://arxiv.org/pdf/2607.06615)
