# Hưng Hoàng · Tìm dấu vùng vẽ lại bằng RGB và SRM

[Lịch cả nhóm](README.md) · [Slide](../../slides/aletheia.pdf) · **11:30–13:45** theo lịch có demo · Nhận từ Thành Huy, chuyển cho Gia Huy. **Câu móc:** Hai cách nhìn, một bản đồ, hai cách đọc.

## Nói trên lớp

### Slide 14 · 11:30–12:30 · Một mặt đường, hai góc nhìn

*Chỉ vạch sơn giữa hình màu bên trái, rê sang đúng cạnh vạch ấy bên phải, rồi chỉ vết nứt nhỏ bên cạnh.*

> Như Thành Huy vừa nói, nếu máy vẽ lại đoạn đường để che chiếc xe, có thể chẳng có mảng nào giống hệt để tìm. Vậy chỉ với ảnh bãi xe trống, chúng em nhìn vào đâu?
>
> Bên trái là ảnh màu. Mỗi điểm có ba thành phần đỏ, lục và lam, gọi tắt là RGB. Nhìn cả cảnh, mình thấy vạch sơn trắng trên mặt đường và bãi cỏ phía sau.
>
> Bên phải vẫn là đoạn đường ấy. Chúng em dùng các bộ lọc cố định gọi là SRM. Ở chỗ đều màu, bộ lọc cho kết quả gần bằng không. Chỗ các điểm gần nhau chênh lệch mạnh thì nổi lên. Phần còn lại gọi là phần dư.
>
> Thầy và các bạn để ý, cả vết nứt lẫn cạnh vạch sơn thật đều nổi lên. Nếu cứ thấy sáng là khoanh, mình sẽ khoanh nhầm cả vạch sơn.

### Slide 15 · 12:30–13:45 · Từ vùng sửa đến điểm cả ảnh

*Chỉ dòng “Khi học”, rồi lần theo hai mũi tên từ ô “Ảnh” tới “Ghép đặc trưng”. Dừng ở vòng nét đứt trước khi chỉ ô “Điểm cả ảnh”.*

> Để học cách phân biệt, mạng được xem nhiều ảnh có đáp án. Đáp án là một mặt nạ đánh dấu chỗ đã sửa. Chúng em đo xem mạng đoán sai ở từng điểm thế nào và vùng khoanh trùng với đáp án đến đâu. Từ hai loại sai số ấy, mạng điều chỉnh dần.
>
> Khi kiểm tra, mạng chỉ nhận ảnh. Hai nhánh rút ra những nét đáng chú ý từ màu và phần dư. Mạng ghép các nét ấy rồi vẽ một bản đồ duy nhất. Chỗ nào đạt ngưỡng thì được khoanh để xem lại.
>
> Nếu lấy trung bình cả bãi xe, một mảng đường nhỏ đáng ngờ dễ bị chìm đi. Vì vậy, chúng em lấy trung bình một phần trăm vị trí có điểm cao nhất trên bản đồ. Đó là điểm nghi ngờ của cả ảnh, không có nghĩa một phần trăm ảnh đã bị sửa.
>
> Em mời Gia Huy giải thích cách gộp điểm này với hai nguồn còn lại.

## Hiểu sâu để trả lời

### Nhìn lại vạch sơn bằng một phép tính

Hình bãi xe là **minh họa**, không phải ảnh thử nghiệm hay bản đồ đo được. Inpainting là điền nội dung mới vào một vùng, nên không cần có mảng nguồn trong cùng ảnh. Mạng học khoanh **vùng bị sửa**; nó không dựng lại chiếc xe, cũng không xác định công cụ đã xóa xe.

SRM ở đây dùng ba bộ lọc không gian cố định thuộc họ Spatial Rich Model. Lấy trung bình ba kênh RGB tại từng vị trí để ra ảnh xám, lặp giá trị biên để đệm hai ô rồi lọc bằng ba nhân 5×5 có tổng hệ số bằng 0. Nhân đầu chỉ có ba hệ số khác 0 trên hàng giữa: `[1, −2, 1] / 2`.

- Đường phẳng có ba mức xám `0,2; 0,2; 0,2` → phần dư `(0,2 − 2 × 0,2 + 0,2) / 2 = 0`.
- Qua một nét sơn sáng `0,2; 0,8; 0,2` → phần dư `−0,6`. Độ lớn tăng dù đó là sơn thật. Phần dư có dấu, không phải xác suất. Bộ lọc không học; **mạng đọc phần dư có học**.

### Vẽ lại mạng khi thầy đưa phấn

Đọc kích thước là **số kênh × cao × rộng**, bỏ chiều số ảnh trong lô. Một kênh đặc trưng là một lưới số cho biết một mẫu tín hiệu xuất hiện mạnh ở đâu. Đầu vào được co hoặc giãn về 256×256 bằng nội suy song tuyến tính, không giữ tỷ lệ, rồi chia 255. Cả hai nhánh dùng đúng ảnh này.

```text
RGB 3×256×256 ──→ bộ mã hóa màu    → 12×256×256 → 24×128×128
 └→ xám → SRM ──→ bộ mã hóa phần dư → 12×256×256 → 24×128×128
                     ghép theo kênh → 24×256×256   48×128×128
                                      đường tắt A    đường tắt B
```

Hai bộ mã hóa có cấu trúc giống nhau nhưng trọng số riêng. Mỗi khối lặp hai lần: tích chập 3×3 → chuẩn hóa theo 4 nhóm kênh → ReLU. Lấy cực đại từng ô 2×2 để giảm một nửa mỗi chiều. **Một bộ giải mã chung** dùng cả hai đường tắt để lấy lại thông tin vị trí:

| Chặng | Tính số kênh ở từng độ phân giải |
|---|---|
| Đáy mạng | Giảm lưới B xuống 64×64, qua khối giữa được 48 kênh. |
| Lên 128×128 | Tích chập chuyển vị cho 24 kênh, nối với 48 kênh của B → 72, xử lý còn 24. |
| Lên 256×256 | Nâng lên 12 kênh, nối với 24 kênh của A → 36, xử lý còn 12. |
| Đầu ra | Tích chập 1×1 đưa 12 kênh về 1 điểm thô (logit) mỗi vị trí. Sigmoid đổi thành bản đồ điểm từ 0 đến 1. |

Ghép là **nối kênh tại cùng tọa độ**, không nối hai ảnh cạnh nhau, không trung bình hai mặt nạ. Mô hình đôi có 92.617 tham số học được; mỗi mô hình đơn có 66.229. Fusion của Gia Huy nằm **sau** mạng, chỉ nhận điểm cấp ảnh từ nhánh AI.

### Học trọng số, chọn bản lưu, đặt hai ngưỡng

- **Học:** AutoSplice JPEG-75 chia theo nhóm ảnh nguồn để ảnh gốc và các bản sửa liên quan không lọt sang tập khác. Tập học có 4.123 ảnh, tập chọn cấu hình (validation) có 895 ảnh. Ảnh gốc có mục tiêu toàn nền khi học; ảnh sửa thiếu mặt nạ bị bỏ qua, không coi là ảnh thật. Đổi cỡ mặt nạ bằng láng giềng gần nhất để nhãn vẫn là 0 hoặc 1.
- **Sai số:** BCE dùng điểm thô và nhãn từng pixel của cả lô. Cộng thêm Dice loss mềm, đo phần không trùng giữa bản đồ sau sigmoid và đáp án, lấy trung bình chỉ trên ảnh có vùng sửa. Không cắt ngưỡng trước khi học. Adam cập nhật hai bộ mã hóa và bộ giải mã từ đầu. Lượt khảo sát RGB+SRM 256 dùng tốc độ học 0,001, lô 32, seed 42, tối đa 100 vòng qua tập học (epoch). Đây là lượt theo mốc, không phải cấu hình YAML chạy ngắn để bàn giao.
- **Chọn ngưỡng khoanh vùng và bản lưu:** mỗi epoch thử 0,1 đến 0,9, bước 0,1 trên lưới validation. Lấy trung bình của **IoU trên ảnh sửa** và **tỷ lệ pixel không bị tô nhầm trên ảnh thật**. Ví dụ IoU 54%, tô nhầm 4% cho điểm chọn `(0,54 + 0,96) / 2 = 0,75`. Hòa thì lấy ngưỡng cao hơn. Chỉ thay bản lưu tốt nhất khi điểm tăng; sau 10 epoch không vượt thì dừng.
- **Chọn ngưỡng báo động ảnh** riêng trên validation: tối đa hóa trung bình giữa tỷ lệ bắt đúng ảnh sửa và tỷ lệ nhận đúng ảnh thật. Không dùng AUC test hoặc F1 test để đặt ngưỡng. Bản lưu (checkpoint) giữ trọng số, biến thể, kích thước và cả hai ngưỡng.

### Đọc bản đồ theo hai đường độc lập

**Định vị:** nội suy song tuyến tính bản đồ điểm về chiều cao và rộng ban đầu, sau đó khoanh nơi có điểm **≥ 0,5** với e009. Phóng lại không phục hồi chi tiết đã mất. So với mặt nạ chuẩn bằng IoU = diện tích giao chia diện tích hợp. Ví dụ sửa 10 ô, khoanh 8 ô, đúng 6 ô thì hợp có `10 + 8 − 6 = 12` ô, IoU `6/12 = 50%`. Tính từng ảnh có đáp án rồi lấy trung bình đều theo ảnh, không cộng dồn mọi pixel.

**Phân loại:** lấy điểm liên tục **trước khi phóng và trước khi cắt ngưỡng**. Lưới 256×256 có 65.536 vị trí, lấy tròn lên 1% là **656** vị trí cao nhất, không bắt buộc liền nhau. Trung bình của chúng là điểm cả ảnh. AI e009 báo sửa nếu điểm này **≥ 0,887677…** (slide 16 làm tròn 0,888). Fusion nhận điểm liên tục, không nhận lá phiếu hay mặt nạ. Không có checkpoint thì bộ phân tích không cho điểm, không đoán bằng mạng ngẫu nhiên.

### Giữ đúng dòng số liệu khi trả lời

**Trên slide 19:** chỉ đọc hàng **AI riêng**, RGB+SRM **256×256 e009**, ảnh chưa áp thêm biến đổi. AUC đo thứ tự xếp hạng; F1 ảnh cân bằng độ chính xác của cảnh báo với tỷ lệ bắt được ảnh sửa. Hai cột định vị bên dưới lấy từ báo cáo module cùng checkpoint, **không phải kết quả fusion**.

| Tập test | AUC / F1 ảnh như slide 19 | Ảnh được chấm | Mặt nạ chuẩn | IoU / F1 pixel trung bình |
|---|---:|---:|---:|---:|
| AutoSplice JPEG-75 | 0,860 / 0,800 | 876/876 | 535 | 55,26% / 68,15% |
| CocoGlide | 0,586 / 0,550 | 1.024/1.024 | 512 | 26,43% / 37,34% |

**Vì sao e009:** cứ 10 epoch lưu bản tốt nhất tính đến lúc đó theo validation AutoSplice. Mốc 10 giữ epoch 9. Sau khi xem IoU **test CocoGlide** của các mốc, nhóm lấy e009 vì có IoU cao nhất quan sát được của mô hình đôi ở 256. Không học trọng số hay chỉnh ngưỡng bằng CocoGlide, nhưng **đã dùng kết quả đó để chọn bản bàn giao**. Đây là đối chiếu hồi cứu ngoài miền, không phải ngoại kiểm chưa từng xem.

**Chỉ khi thầy hỏi cách chọn khác:** cùng lượt 256, giữ bản tốt nhất theo validation AutoSplice đến lúc dừng ở epoch 54 thì được **e044**, ngưỡng ảnh khoảng 0,940593 và ngưỡng pixel 0,5. AI riêng trên AutoSplice đạt AUC/F1 ảnh **0,9279 / 0,8841**, IoU **58,71%**; trên CocoGlide **0,6271 / 0,4577**, IoU **17,30%**. Đây là mục 6.1 báo cáo module, không phải hàng AI của slide 19. Không ghép AUC e044 với IoU e009; loạt 384×384 là thí nghiệm khác nữa.

## Thầy hỏi, em đáp

### 01 · Vừa · Không có ảnh trước khi xóa xe, em lấy gì trừ để ra phần dư?

**Em:** Em không trừ hai ảnh. Em lấy một ảnh, chuyển sang xám rồi so từng điểm với lân cận bằng ba bộ lọc. Như dãy xám đều thì bộ lọc đầu trả 0, có nét sáng ở giữa thì khác 0. Từ đó em chưa biết trước đây có xe hay không.

### 02 · Vừa · Vết nứt bên phải nổi rất rõ, em khẳng định đó là chỗ AI vẽ được chưa?

**Em:** Chưa ạ. Mép sơn thật cũng làm bộ lọc phản ứng mạnh. Hình bên phải minh họa đầu vào của một nhánh, còn bản đồ dự đoán phải qua cả mạng. Kể cả mạng cho điểm cao, em cũng chỉ đề nghị kiểm tra vùng đó.

### 03 · Vừa · Nếu lúc học đã đưa đáp án vào, đi thi lấy đâu ra mặt nạ cho mạng đọc?

**Em:** Mạng chỉ đọc ảnh ngay cả lúc học. Đáp án đứng ngoài mạng để tính sai số sau khi mạng dự đoán. Khi gặp ảnh mới, em nạp trọng số đã học rồi suy luận từ ảnh; nếu có đáp án test thì chỉ dùng để chấm sau đó.

### 04 · Vừa · Bản đồ có chỗ đạt 0,8 mà chương trình vẫn nói ảnh thật, có lỗi không?

**Em:** Chưa thấy mâu thuẫn ạ. Điểm 0,8 trên bản đồ trả về đủ để tô chỗ ấy vì ngưỡng vùng là 0,5. Nhưng nếu trung bình nhóm điểm cao nhất cũng chỉ là 0,8 thì vẫn dưới ngưỡng ảnh e009 khoảng 0,888. Nhãn âm không bảo đảm ảnh thật.

### 05 · Vừa · Ảnh có 65.536 điểm, em luôn tô đỏ đúng 656 điểm phải không?

**Em:** Không ạ. Em làm tròn lên từ 655,36 thành 656 chỉ để tính một số trung bình. Nếu mọi điểm đều là 0,2, em vẫn tính được điểm ảnh toàn cục là 0,2 nhưng mặt nạ không tô điểm nào. Vùng khoanh không bị giới hạn ở 1%.

### 06 · Khá · Phân công có nhắc tần số, vậy phổ FFT đi vào mạng ở tầng nào?

**Em:** Không tầng nào ạ. FFT chỉ dùng ở lần validation đầu để khảo sát tỷ lệ công suất từ 0,25 chu kỳ mỗi pixel trở lên, bỏ thành phần một chiều. Ở cỡ 256, trung bình ảnh gốc là 2,0402%, ảnh sửa 1,5259%. Hai trung bình khác nhau chưa đủ đặt ngưỡng cho từng ảnh. Nhánh thứ hai nhận phần dư không gian SRM.

### 07 · Khá · Ghép hai nhánh tức là đưa sáu kênh vào một mạng rồi cộng hai dự đoán à?

**Em:** Không ạ. Mỗi bộ mã hóa nhận ba kênh riêng. Ở lưới 256, em nối 12 với 12 thành 24 kênh; ở lưới 128, nối 24 với 24 thành 48. Bộ giải mã dùng cả hai mức để tạo đúng một bản đồ. Chưa có dự đoán riêng nào ở chỗ ghép.

### 08 · Khá · Cả lô chỉ có ảnh thật, bỏ Dice thì mạng học được gì?

**Em:** Vẫn còn BCE trên toàn bộ pixel. Nếu mạng cho điểm cao ở vạch sơn trên ảnh thật, BCE phạt dự đoán đó. Phần Dice chỉ lấy ảnh có vùng sửa; khi không có ảnh nào như vậy, tử bằng 0 và mẫu được chặn tối thiểu là 1, nên phần này đóng góp 0.

### 09 · Khá · Sao không lấy điểm lớn nhất cho nhanh, hoặc lấy trung bình tất cả cho ổn định?

**Em:** Một điểm nhiễu có thể chi phối giá trị lớn nhất, còn cả nền đường có thể lấn át miếng vá khi lấy trung bình toàn ảnh. Chẳng hạn 1% điểm bằng 0,9 và phần còn lại bằng 0,1 thì trung bình chỉ là 0,108. Lấy nhóm cao nhất là cách dung hòa. Chúng em chưa so các tỷ lệ để nói 1% tối ưu.

### 10 · Khá · Em chỉ cho thầy một ca đã sửa mà mạng vẫn khoanh nhầm hoàn toàn sang chỗ khác được không?

**Em:** Có một ca thực tế trên CocoGlide, mã 579893. Ảnh này đã sửa ở biển báo bên phải, nhưng điểm cao nhất trong vùng sửa chỉ 0,4481. Mạng lại khoanh quanh tán cây và mép trời, thừa 2.457 pixel và bỏ cả 5.052 pixel cần tìm. IoU bằng 0. Em quan sát được vị trí sai, chưa xác định nguyên nhân.

### 11 · Khó · Từ đáy mạng đi lên, sao lại có tầng nhận 72 kênh khi không nhánh nào cho tới 72?

**Em:** Khối đáy có 48 kênh ở lưới 64. Tích chập chuyển vị nâng lên lưới 128 và cho 24 kênh. Đường tắt mang thêm 48 kênh đã ghép từ hai bộ mã hóa ở đúng lưới 128. Nối chúng theo chiều kênh mới ra 72, rồi khối giải mã rút xuống 24.

**Nếu thầy vặn thêm:** Tầng kế tiếp nâng 24 lên lưới 256 với 12 kênh, nối 24 kênh từ đường tắt nông thành 36, xử lý còn 12. Lớp 1×1 đưa về một kênh. Với lô 32 ảnh, đầu ra trước sigmoid có dạng `32 × 1 × 256 × 256`.

### 12 · Khó · Nếu đúng 100 vị trí đạt 1, còn lại bằng 0, mạng khoanh đúng hoàn toàn mà vẫn bỏ sót ảnh được không?

**Em:** Được ạ. Giả sử ảnh gốc cũng là 256×256 và 100 vị trí ấy trùng khít đáp án. Ở ngưỡng 0,5 thì IoU là 100%. Nhưng điểm cả ảnh là `100/656 ≈ 0,1524`, thấp hơn ngưỡng ảnh. Vùng quá nhỏ có thể bị pha loãng ngay trong nhóm cao nhất.

**Nếu thầy vặn thêm:** Trong ví dụ chỉ có 0 và 1, muốn đạt ngưỡng e009 cần ít nhất 583 điểm bằng 1, vì `656 × 0,887677… ≈ 582,32`. Đây không phải diện tích tối thiểu chung: bản đồ thật có điểm liên tục, ảnh gốc cũng có thể khác cỡ.

### 13 · Khó · Em bảo SRM giúp định vị, nhưng nếu chỉ vì mạng đôi có nhiều tham số hơn thì sao?

**Em:** Em chưa tách được hai tác động. Trên CocoGlide, bộ bàn giao 256 cho IoU 19,79% với RGB e068, 19,74% với SRM e020 và 26,43% với mạng đôi e009. Ba bản đều được chọn hồi cứu, khác cả epoch và số tham số giữa mạng đơn với mạng đôi. Trên AutoSplice, SRM đơn còn nhỉnh hơn mạng đôi, 55,68% so với 55,26%.

**Nếu thầy vặn thêm:** Em sẽ so với một mạng RGB có số tham số tương đương, giữ cùng nhóm nguồn, cỡ ảnh, cỡ lô, ngân sách học và quy tắc chọn bằng validation. Cần lặp nhiều seed và so chênh lệch trên cùng ảnh. Lượt hiện có dùng lô 64 cho RGB nhưng 32 cho hai cấu hình còn lại, chưa phải đối chứng cô lập SRM.

### 14 · Khó · Không dùng CocoGlide để cập nhật trọng số thì vì sao thầy vẫn có thể bác chữ “độc lập”?

**Em:** Vì chọn bản lưu cũng là một quyết định dựa trên dữ liệu. Tại mốc 10, epoch 9 là bản tốt nhất khi ấy theo validation AutoSplice. Nhưng để lấy nó thay vì những mốc sau làm bản bàn giao, nhóm đã xem IoU CocoGlide. Điểm 26,43% vì vậy có thể lạc quan khi dùng để dự báo cho bộ mới.

**Nếu thầy vặn thêm:** Em sẽ chốt kiến trúc, epoch, cách lấy điểm và ngưỡng chỉ bằng dữ liệu phát triển, sau đó chấm một lần trên bộ ngoài miền chưa xem, tách theo nguồn ảnh. Em báo riêng số ảnh và số mask. Đổi sang quy tắc chọn e044 giúp đối chiếu, không biến CocoGlide đã xem thành tập mới.

### 15 · Khó · Từ e009 sang e044, IoU CocoGlide giảm nhưng AUC lại tăng, vậy mạng đã học quá khớp chưa?

**Em:** Em chỉ kết luận khả năng khoanh vùng ngoài miền giảm trong lượt này. IoU CocoGlide giảm từ 26,43% xuống 17,30%, nhưng IoU validation AutoSplice tăng từ 53,71% lên 57,83%. AUC CocoGlide tăng từ 0,5860 lên 0,6271 chỉ nói thứ tự xếp ảnh tốt hơn, không đòi vùng khoanh phải đúng. Chưa đủ bằng chứng để khẳng định quá khớp cùng miền.

**Nếu thầy vặn thêm:** F1 ảnh CocoGlide còn giảm từ 55,03% xuống 45,77%. Hai bản dùng ngưỡng ảnh khác nhau, khoảng 0,888 và 0,941, nên chênh lệch F1 phản ánh cả điểm dự đoán lẫn ngưỡng. Cả hai vẫn dùng ngưỡng vùng 0,5. Em không thay ngưỡng theo test hay chọn mỗi tập một epoch để làm đẹp kết quả.

## Đối chiếu

- [Phân công và nguyên tắc chia dữ liệu](../../PHANCONG.md) · [Lịch có demo và lời nối giữa các phần](../fusion-e009/THUYET-TRINH.md) · [Hình Beamer 14–15](../../slides/traces.tex) · [Bảng và ca minh họa 16–22](../../slides/benchmark.tex).
- [Chuẩn hóa, lấy nhóm 1%, nhân SRM và đường đi hai nhánh](../../src/aletheia/analyzers/ai_deep/model.py#L21-L103) · [Dữ liệu, loss và hiệu chỉnh ngưỡng](../../src/aletheia/analyzers/ai_deep/train.py#L35-L185) · [Chọn checkpoint và lưu theo mốc](../../src/aletheia/analyzers/ai_deep/train.py#L224-L262).
- [Tính điểm trước khi đưa bản đồ về cỡ gốc](../../src/aletheia/analyzers/ai_deep/analyzer.py#L67) · [Tách mặt nạ và nhãn ảnh](../../src/aletheia/analyzers/ai_deep/infer.py#L33-L57).
- [Báo cáo AI-deep](../ai_deep.md): mục 2–3 về dữ liệu, FFT và cách học; 6.1–6.2 về e044 và các mốc; 6.3–6.4 về e009 và ca sai; 8.2 phân biệt cấu hình huấn luyện.
- [Điểm cấp ảnh dùng cho slide 19](../fusion-e009/baseline.csv) · [Ngưỡng đã khóa](../fusion-e009/locks.json) · [Giới hạn của kết quả e009](../fusion-e009/RESULTS.md).
