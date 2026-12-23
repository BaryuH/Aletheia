# Khánh Vi · Dấu nén JPEG ở bãi xe trống

[Lịch cả nhóm](README.md) · [Slide](../../slides/aletheia.pdf) · **03:00–06:30** từ đầu buổi, nhận từ Gia Huy, chuyển cho Thành Huy. **Câu móc:** Nhìn nấc làm tròn → thử một mức → thử nhiều mức → đếm nấc trống.

## Nói trên lớp

### Slide 5 · 03:00–03:50 · JPEG làm tròn những gì?

*Nhận lời từ Gia Huy. Chỉ ô 8×8 bên trái, lướt qua hai mẫu Chậm và Nhanh, dừng ở mũi tên đỏ trên thước.*

> Em xin tiếp lời Gia Huy. Giờ mình chỉ có ảnh B, bãi xe trống. Giả sử đây là ảnh JPEG. Em lấy một ô tám nhân tám điểm ảnh ở mặt đường. Trong ô ấy, ánh sáng có thể thay đổi từ từ, hoặc đổi rất nhanh ngay mép vạch sơn. Phép biến đổi DCT tách các kiểu thay đổi đó và cho biết mỗi kiểu mạnh đến đâu.
>
> Để tệp nhẹ hơn, JPEG làm tròn các con số ấy về từng nấc như trên thước. Trong tệp có bảng ghi bước làm tròn của lần lưu cuối. Bảng này chưa cho em biết chỗ nào từng có xe.

### Slide 6 · 03:50–04:40 · ELA: mép sáng nói lên điều gì?

*Chỉ lần lượt vạch trắng ở hai hình đầu, rồi lần ngón tay theo mép sáng trên nền xanh đậm ở hình Chênh lệch.*

> Vậy muốn tìm một vùng khác thường thì làm thế nào? Hình bên trái ghi “Ảnh ban đầu”. Đó vẫn là ảnh B mình nhận được, chứ em không có ảnh A để so. Em tự tạo bản ở giữa bằng cách nén thử cả ảnh B ở cùng một mức chất lượng. Rồi em đo xem độ sáng ở mỗi điểm thay đổi bao nhiêu. Đó là cách làm của ELA.
>
> Nhìn sang phải, mép vạch sơn nổi lên rất rõ. Ngay cả vạch sơn thật cũng có thể như vậy vì hai bên mép chênh sáng mạnh. Chỗ sáng là chỗ đổi nhiều khi nén thử, chưa chắc là chỗ bị ghép.

### Slide 7 · 04:40–05:30 · Ghost: so hai đường sai khác

*Rê ngang theo trục chất lượng, chỉ đáy đường xanh liền và đáy đường cam đứt, rồi dóng theo hai nét chấm xuống trục ngang.*

> Nếu một lần thử chưa phân biệt được thì sao? JPEG Ghost thử nhiều mức chất lượng. Càng sang phải, chất lượng thử càng cao. Đường càng thấp thì vùng ấy càng ít thay đổi.
>
> Đây là hình minh họa, không phải số đo. Nền đường khớp nhất ở đây, còn vùng mình đang xét lại khớp nhất ở phía bên phải. Nếu ai lấy một mảng đường từ ảnh khác để che xe, hai vùng có thể từng được nén khác nhau như thế. Em sẽ xem kỹ vùng đó. Nhưng nếu cả hai từng được lưu giống nhau, mình có thể chẳng thấy hai đáy tách ra.

### Slide 8 · 05:30–06:30 · DQ: vì sao thiếu những nấc lẻ?

*Đi theo mũi tên từ 10 xuống 2 và từ 20 xuống 4. Chỉ ba vòng nét đứt 1, 3, 5 rồi hạ tay về dòng PNG; quay sang Thành Huy ở câu cuối.*

> Còn một cách nữa là đếm. Mình lấy cùng một kiểu biến thiên ở nhiều ô. Lần đầu làm tròn theo bước mười nên ta có hàng trên: không, mười, hai mươi, ba mươi. Lần sau chia cho năm thì ra các chỉ số không, hai, bốn, sáu. Các số lẻ đi đâu mất? Ngay từ lần đầu, mình đã không giữ những giá trị ở giữa.
>
> Nếu nền có nhịp trống như vậy mà một mảng đường lại hay rơi vào các nấc ấy, em sẽ chú ý. Nén lại cả ảnh khi đăng lên mạng thì chưa nói lên chuyện xóa xe. Với tệp PNG, bộ đọc JPEG không cho điểm, chứ không xác nhận ảnh thật.
>
> Nếu người sửa chép mặt đường ngay bên cạnh để che xe thì sao? Em mời Thành Huy trình bày tiếp.

## Hiểu sâu để trả lời

**Giữ đúng vai của ba thứ:** ảnh B là đầu vào duy nhất; bản nén thử do mình tạo trong bộ nhớ; mặt nạ đáp án chỉ dùng khi đánh giá định vị. Hình bãi xe, mép vạch sơn và hai đường cong đều là minh họa. Không nói nhóm đã phát hiện miếng dán trên ảnh B.

### Từ một tệp đến hai loại thông tin

```text
Một tệp B
├─ Byte gốc → marker → bảng DQT, khung ảnh, EXIF nếu có
└─ Điểm ảnh RGB → độ sáng Y → các khối 8×8
   ├─ ELA   ← bảng chuẩn ở chất lượng 90
   ├─ Ghost ← dải thử giới hạn bởi chất lượng ước lượng từ DQT
   └─ DQ    ← bảng lượng tử độ sáng đọc từ tệp
         ↓ chỉ giữ các phép có điểm
   Điểm JPEG + bản đồ JPEG + chi tiết giải thích
         ↓ chỉ chuyển điểm sang phép gộp cấp ảnh của nhóm
```

**Đọc tệp.** Marker là dấu báo một đoạn dữ liệu. Kiểm tra `FF D8 FF` ở đầu thay vì nhìn đuôi tên. `SOF` cho biết kích thước, thành phần và mã bảng cần dùng; bộ đọc lấy bảng của thành phần đầu làm bảng độ sáng. `DQT` có thể chứa nhiều bảng; mỗi bảng có 64 bước lượng tử lưu theo thứ tự zigzag, phải đặt lại đúng vị trí tần số. `APP1` có thể chứa EXIF như dòng máy, phần mềm, thời gian. Ảnh giải mã thành mảng RGB không còn cho biết chính xác các đoạn byte này.

**Không nhầm hai chữ “bước”.** `q` là số chia cho **một hệ số**. Chất lượng `Q` là mức của bộ mã hóa dùng để sinh **cả bảng**; với bảng chuẩn, Q cao thường cho bước nhỏ hơn. Chương trình thử 100 bảng chuẩn libjpeg từ Q1 đến Q100, lấy bảng có sai số tuyệt đối trung bình nhỏ nhất so với bảng đọc được. Nếu bảng riêng của máy ảnh không khớp, Q chỉ là xấp xỉ. Tên phần mềm và cờ bảng chuẩn không được cộng điểm nghi ngờ.

**Tính tay một ô.** Module chỉ mô phỏng trên kênh sáng Y, không mã hóa lại đủ ba kênh màu. Trừ 128 rồi biến đổi cosin rời rạc (DCT). Trong 64 hệ số, DC biểu diễn mức sáng chung, 63 hệ số AC mô tả các kiểu biến thiên. Với ô đều có Y = 130, mỗi điểm còn 2; DC theo chuẩn hóa đang dùng là `64 × 2 / 8 = 16`, các AC bằng 0. DCT tự nó có phép đảo. Nếu bước của DC là 10, chỉ số lưu là `làm tròn(16 / 10) = 2`. Dựng lại được `2 × 10 = 20`, không còn biết chính xác con số 16. Đây là chỗ mất thông tin trong ví dụ.

### Ba cách hỏi trên cùng lưới khối

**ELA — chỗ nào đổi nhiều?** Mô phỏng lưu ở Q90 và mở lại. Một điểm từ 118 xuống 113 tạo sai khác tuyệt đối 5, không phải −5. Lấy trung bình trong ô 8×8 rồi làm trơn trên 3×3 ô. Nét chữ, sỏi đá, lá cây cũng có thể nổi. Không lấy một điểm sáng đơn lẻ để vẽ ranh giới vùng giả.

**Ghost — ở mức nào một khối khớp tốt hơn hẳn phần còn lại?** Thử Q40, Q45, …, tối đa bằng Q cuối ước lượng trừ 5; với Q cuối 93 thì mức cuối trên lưới thử là 85. Mỗi mức dùng sai khác **bình phương**, lấy trung bình theo khối và làm trơn. Co đường sai khác của từng khối về khoảng 0–1 để giảm ảnh hưởng của hoa văn. Tại mỗi mức, lấy trung vị toàn ảnh trừ giá trị của khối; giữ chênh lệch lớn nhất. Hai đáy ở slide 7 giúp hình dung lịch sử khác nhau, không phải thuật toán đo khoảng cách giữa hai đáy.

**DQ — ở đâu có chỉ số hiếm so với nhịp của nền?** Không giải mã trực tiếp hệ số Huffman. Từ Y đã giải mã, tính lại DCT và lượng tử theo bảng trong tệp nên có thể có sai số. Lấy trị tuyệt đối của chỉ số, lập bảng đếm riêng cho từng tần số trong 12 AC đầu theo zigzag. Bỏ qua tần số có dưới 200 hệ số khác 0, bỏ đuôi trên phân vị 99 của các giá trị khác 0. Tìm chu kỳ từ 2 đến tối đa 12 nếu bảng đếm đủ dài; chỉ giữ dấu có độ sâu ít nhất 0,6. Không có chu kỳ đạt yêu cầu thì riêng DQ không chấm.

Ở slide 8, **hàng trên là giá trị dựng lại, hàng dưới là chỉ số**, nên `20 / 5 = 4`. Đây là ví dụ lý tưởng khi lưới khớp. Ngoài đời, nếu nền đã lưu hai lần còn vùng dán chỉ qua lần cuối, vài nấc gần trống của nền có thể nhận số từ vùng dán. Với số đếm `h` ở nấc đang xét và trung bình `m` trong một chu kỳ quanh nó, điểm đóng góp là `m / (m + h)`. Lấy trung bình các đóng góp dùng được trong khối, lấp khối thiếu thông tin bằng trung vị các khối có dữ liệu rồi làm trơn. Không diễn giải điểm này là xác suất ảnh giả đã hiệu chuẩn.

### Hai lần gộp dễ nói nhầm

- **Trong JPEG:** ELA và Ghost đo độ lệch so với trung vị, dùng thang đo bền dựa trên độ lệch tuyệt đối trung vị. Với độ lệch chuẩn hóa `z` dương, đổi thành `z / (z + 3)`; chẳng hạn `z = 3` cho `0,5`. Giá trị âm về 0. Điểm ảnh toàn cục của mỗi phép này dùng phân vị 99 của `z` rồi mới đổi thang. DQ lấy phân vị 99 của bản đồ đã làm trơn. Đây không phải trung bình 1% cao nhất của nhánh AI.
- **Ví dụ giả định:** ELA cho `0,6`, Ghost cho `0,2`, DQ thiếu điểm. Điểm JPEG là `(0,6 + 0,2) / 2 = 0,4`. Bản đồ JPEG lấy trung bình hai bản đồ **tại từng ô**, sau đó trải mỗi ô lên 8×8 điểm ảnh. Không lấy phân vị của bản đồ gộp để thay điểm trên. Phần lẻ ở mép phải hoặc dưới không đủ ô được gán giá trị ô gần nhất khi hiển thị.
- **Trong fusion của nhóm:** `0,4` là **một** điểm đầu vào, ngang vai với điểm của Thành Huy và Hưng Hoàng. Fusion không nhận ba phiếu JPEG và không tạo bản đồ mới. Nếu không có luồng JPEG, cấu trúc không đọc được, cạnh ngắn dưới 32 điểm ảnh hoặc không phép nào có bằng chứng thì JPEG không đóng góp điểm. Điểm 0 vẫn được tính.

### CASIA: thuộc mẫu số trước khi nhớ điểm

**Thử riêng của Vi.** CASIA v2.0 chỉ lấy JPEG; 1.900 ảnh validation để chọn ngưỡng, 7.601 ảnh test gồm 5.950 thật và 1.651 sửa, có 1.644 mặt nạ. Dùng đúng danh sách ID của từng tập. Ba phép được đưa cùng danh sách test nhưng không phải phép nào cũng chấm được mọi ảnh. Đây là đánh giá hồi cứu: cả 9.501 JPEG đã được khảo sát trước khi chốt cách chia.

| Phép chạy riêng | Ngưỡng ảnh / pixel | Có điểm ảnh toàn cục / 7.601 | AUC ảnh | Có bản đồ và mặt nạ / 1.644 | F1 pixel trung bình |
|---|---|---|---|---|---|
| ELA | 0,37 / 0,32 | 7.601 | 0,410 | 1.644 | 0,096 |
| Ghost | 0,91 / 0,29 | 7.599 | 0,398 | 1.644 | 0,148 |
| DQ | 0,65 / 0,53 | 6.840 | 0,503 | 1.502 | 0,239 |

Ngưỡng ảnh tối đa hóa trung bình tỷ lệ đúng của từng lớp; ngưỡng pixel tối đa hóa MCC trung bình theo ảnh trên validation. MCC đo mức khớp có tính cả hai loại đúng và sai. Sau đó khóa ngưỡng. DQ có MCC pixel trung bình **0,182** và AUC pixel trung vị **0,703** trên 1.502 ảnh đánh giá được. DQ có tín hiệu định vị nhưng không xếp hạng tốt ảnh sửa so với ảnh thật. Đừng nói DQ thắng trên mọi ảnh: thiếu 761 điểm ảnh toàn cục và thiếu bản đồ trên 142 ảnh có mặt nạ.

**Slide 19 của nhóm, e009.** Dòng JPEG trên CASIA gốc là `jpeg_struct` gộp các điểm có sẵn **cho từng ảnh**, chấm 7.601/7.601, **AUC ảnh 0,350 / F1 ảnh 0,357**. Ngưỡng ảnh khoảng 0,382 được chọn để tối đa F1 trên validation, hòa thì lấy ngưỡng cao hơn. Ngưỡng ảnh hưởng F1, không tạo ra chênh lệch AUC. Không lấy trung bình ba AUC trong bảng trên, không dùng F1 pixel của DQ thay F1 ảnh và không gọi dòng JPEG là fusion có AI.

**Hai ca để kể nếu thầy muốn nghe ví dụ thật.** Trong phần khảo sát của module, hai ảnh ghép dùng chung nền `Au_nat_00095.jpg`. Ca đuôi `12035` ghép cát từ BMP chưa nén JPEG vào nền từng lưu Q80 rồi lưu chung Q93: DQ đạt AUC pixel 1,00, ELA lại nổi ở hàng cây. Ca `11485` ghép trời từ JPEG Q93: vùng trời phẳng, ít AC khác 0, DQ cho AUC pixel 0,004. Ghost đạt 0,96 ở ca này nhưng độ phẳng cũng có thể làm đường sai khác nổi bật. Đây là hai ca minh họa, không phải kết quả trung bình của split test.

## Thầy hỏi, em đáp

### 01 · Vừa · Trên slide 6 rõ ràng có hai ảnh, vậy em đã lấy ảnh trước khi xóa xe ở đâu?

**Em:** Em không có ảnh trước khi xóa xe. Em lấy chính ảnh B nhận được, mô phỏng lưu lại ở Q90 rồi so với B. Hai hình là hai phiên bản của cùng đầu vào. Mặt nạ chuẩn chỉ được dùng sau khi có bản đồ để đo xem em khoanh đúng đến đâu.

### 02 · Vừa · Nếu DCT làm mất chi tiết thì sao em còn biến đổi ngược được?

**Em:** Trong phép tính lý tưởng em đảo được DCT. Mất mát ở ví dụ này là do chia rồi làm tròn: cả 16 và 23 chia cho 10 đều làm tròn thành 2. Nhân lại đều ra 20, nên không biết trước đó là 16 hay 23.

### 03 · Vừa · EXIF ghi Photoshop mà em vẫn không báo ảnh ghép sao?

**Em:** Dạ, người dùng có thể chỉ chỉnh sáng rồi xuất lại. Em đọc trường phần mềm trong EXIF để giải thích bối cảnh, không cộng điểm vì tên phần mềm. Ngược lại, nền tảng có thể xóa EXIF nên thiếu trường ấy cũng không xác nhận ảnh nguyên vẹn.

### 04 · Vừa · Mép sơn sáng nhất trên bản đồ ELA thì em khoanh luôn chỗ đó được chứ?

**Em:** Em chỉ đánh dấu để xem lại. Một bên là sơn trắng, một bên là đường tối, nên ngay mép thật cũng có thể thay đổi nhiều khi nén. Em sẽ so với các mép sơn tương tự trong ảnh và xem những phép khác có chỉ ra cả một mảng bất thường không. Riêng độ sáng ELA chưa phân biệt được hai khả năng.

### 05 · Vừa · Đổi tên ảnh PNG thành đuôi JPG có lấp được hai ô trống ở slide 19 không?

**Em:** Không ạ. Bộ đọc nhìn byte đầu chứ không nhìn đuôi. Trên bản gốc, JPEG chấm được 0/320 ảnh CoMoFoD và 0/1.024 ảnh CocoGlide. Nếu thật sự chuyển định dạng, em vừa tạo thêm một lần nén; khi đó em đang thử tệp mới. Dấu gạch ở bảng nghĩa là không có điểm, không phải điểm bằng 0.

### 06 · Khá · Đang đọc dữ liệu nén mà gặp byte FF thì có phải đã sang đoạn mới không?

**Em:** Chưa chắc ạ. Sau phần đầu `SOS`, dữ liệu nén không có sẵn độ dài cả luồng. `FF 00` biểu diễn byte dữ liệu `FF`; `FF D0` đến `FF D7` là các dấu khởi động lại, vẫn trong luồng. Bộ đọc bỏ qua các trường hợp ấy rồi mới tìm dấu tiếp theo. Nếu đọc nhầm, em có thể bỏ sót phần sau của tệp.

### 07 · Khá · Máy báo chất lượng cuối 93 thì sao Ghost không thử luôn 93, và nếu mức cuối chỉ là 45 thì sao?

**Em:** Con số 93 là ước lượng từ bảng chứ không phải nhật ký lưu ảnh. Gần mức lưu cuối, nhiều vùng cùng khớp nên khó tách lịch sử cũ. Bản của em quét từ 40, tăng 5, chỉ giữ mức không quá 88, tức dừng ở 85. Nếu mức cuối là 45 thì chỉ còn 40, không đủ hai mức để so; Ghost không chấm. ELA vẫn có thể cho điểm.

### 08 · Khá · Hai vùng có đáy cùng vị trí thì chương trình bắt buộc cho điểm Ghost giống nhau à?

**Em:** Không ạ. Em so cả đường sau chuẩn hóa với trung vị của ảnh ở từng mức. Ví dụ ở một mức, trung vị là 0,7, hai khối lần lượt là 0,1 và 0,5 thì mức khớp vượt phần còn lại là 0,6 và 0,2. Mỗi khối giữ chênh lệch lớn nhất qua các mức, có thể khác nhau dù cùng vị trí đáy. Đây mới là số trung gian, chưa phải điểm ảnh cuối.

### 09 · Khá · Nếu bước đầu và bước sau đều bằng 10, nén hai lần còn làm mất các nấc lẻ như slide 8 không?

**Em:** Không theo ví dụ lý tưởng ấy ạ. Lấy 0, 10, 20, 30 chia lại cho 10 thì được 0, 1, 2, 3. Không còn nhịp khuyết số lẻ. Ngoài ra, cắt ảnh lệch lưới 8×8 cũng khiến một ô mới trộn nhiều ô cũ. Vì vậy không tìm thấy chu kỳ không có nghĩa ảnh chỉ được lưu một lần.

### 10 · Khá · Ghost đúng 78% trên CASIA, sao em bảo phân loại kém?

**Em:** Ngay cả khi luôn trả lời “thật” trên cả tập test, em cũng đúng `5.950 / 7.601`, khoảng 78,3%. Ghost có điểm cho 7.599 ảnh, accuracy 0,780 nhưng chỉ bắt được khoảng 1,2% ảnh sửa. Lấy trung bình tỷ lệ đúng của hai lớp thì chỉ còn 0,502. Con số 78% không cho thấy khả năng tìm ảnh sửa tốt.

### 11 · Khó · Nếu một nấc hoàn toàn trống thì làm gì có khối ở đó để em phát hiện?

**Em:** Đúng ạ, một nấc thật sự trống trong bảng đếm toàn ảnh thì không có khối nào ở đó để chấm. “Đáng lẽ trống” là xét theo nhịp của nền. Miếng dán có thể làm nấc đó từ trống thành thưa. Khối rơi vào nấc thưa mới là khối em đánh giá được.

**Nếu thầy vặn thêm:** Nếu trung bình quanh nấc là 20 mà nấc đó chỉ có 2 lượt, đóng góp là `20 / (20 + 2) ≈ 0,909`. Nấc có 40 lượt chỉ được `20 / (20 + 40) ≈ 0,333`. Đó là một tần số của một khối; còn phải gộp các tần số dùng được và làm trơn, không kết luận ảnh giả 90,9%.

### 12 · Khó · DQ có AUC pixel 0,703 mà AUC ảnh chỉ 0,503, hai kết quả có mâu thuẫn không?

**Em:** Không ạ. Số đầu là trung vị của phép xếp hạng pixel trong và ngoài vùng sửa trên từng ảnh có bản đồ và mặt nạ. Số sau so điểm giữa ảnh sửa và ảnh thật. Một bản đồ có thể làm nổi đúng miếng dán nhưng một ảnh thật khác cũng có vùng nổi mạnh. Lấy phân vị 99 không bảo đảm tách được hai lớp ảnh.

**Nếu thầy vặn thêm:** AUC pixel dựa trên 1.502 ảnh, AUC ảnh dựa trên 6.840 ảnh có điểm. Riêng 5.332/5.950 ảnh thật đã có dấu nén hai lần. Vì thế em ghi nhận dấu này trong phần giải thích, không tự động lấy nó làm nhãn giả.

### 13 · Khó · DQ có F1 pixel 0,239, cứ trừ 0,172 của cách tô kín là biết mức cải thiện đúng không?

**Em:** Chưa đúng vì mẫu số khác nhau. Tô kín đạt 0,172 trên 1.644 mặt nạ, còn DQ chỉ có kết quả trên 1.502. Khi giới hạn cách tô kín vào đúng 1.502 ảnh DQ chấm được, số đối chiếu trong bản tổng hợp log của nhóm là 0,175. Chênh lệch trên tập con ấy khoảng 0,064 điểm F1.

**Nếu thầy vặn thêm:** Có `1.644 − 1.502 = 142` ảnh có đáp án nhưng thiếu bản đồ DQ. Em không biết DQ sẽ làm tốt đến đâu trên các ảnh ấy. Muốn so ba phép công bằng hơn, em sẽ tính lại trên giao các ID có bản đồ và báo kèm độ phủ từng phép, không tự gán kết quả cho ảnh thiếu.

### 14 · Khó · Cùng CASIA mà cả ba AUC riêng đều cao hơn 0,350, có phải nhóm tính sai dòng JPEG ở slide 19 không?

**Em:** Không thể kết luận sai từ ba số đó. Nhóm lấy trung bình các **điểm có sẵn của từng ảnh** rồi mới xếp hạng 7.601 ảnh. Ba AUC riêng dùng ba tập ảnh có điểm không hoàn toàn trùng nhau. Hơn nữa, lấy trung bình điểm có thể đổi thứ tự các cặp ảnh. Đổi ngưỡng không giải thích được khác biệt AUC.

**Nếu thầy vặn thêm:** Giả sử hai phép cùng cho một ảnh sửa 0,6. Hai ảnh thật có cặp điểm lần lượt là `(0,5; 0,9)` và `(0,9; 0,5)`. Mỗi phép xếp ảnh sửa trên một trong hai ảnh thật, AUC 0,5. Khi gộp, cả hai ảnh thật đều được 0,7, cao hơn 0,6 nên AUC còn 0. Đây là phản ví dụ tính tay, không phải dữ liệu CASIA.

### 15 · Khó · Chỉ nhìn loại bảng lượng tử đã đạt AUC 0,949, sao không chọn cách ấy rồi công bố kết quả tốt hơn?

**Em:** Vì phép đối chứng đó có thể nhận ra cách bộ dữ liệu được xuất tệp thay vì nhận ra vùng ghép. Trong khảo sát JPEG của CASIA, phần lớn ảnh thật dùng bảng chuẩn libjpeg, còn ảnh sửa không dùng bảng chuẩn ấy. Em vẫn cần DQT để tính lại hệ số và giới hạn dải Ghost, nhưng không dùng cờ bảng chuẩn hay tên phần mềm làm phiếu kết tội.

**Nếu thầy vặn thêm:** Em cũng không nói bỏ cờ là hết thiên lệch. Mức nén cuối vẫn có thể ảnh hưởng ELA. Muốn tách tác động, em sẽ so các ảnh thật và sửa có đặc tính nén tương đương, xem cả định vị theo mặt nạ và kiểm tra trên nguồn mới. CASIA đã được xem trước khi chia 1.900/7.601 nên kết quả hiện tại là hồi cứu, không chứng minh khả năng tổng quát sang nguồn mới.

## Đối chiếu

- [Bốn hình Beamer 5–8](../../slides/jpeg.tex) · [Bảng của slide 19](../../slides/benchmark.tex) · [Lịch có demo và câu chuyển](../fusion-e009/THUYET-TRINH.md) · [Phạm vi Khánh Vi và quy tắc giữ tệp gốc](../../PHANCONG.md).
- [Đọc marker, khôi phục DQT và ước lượng chất lượng](../../src/aletheia/analyzers/jpeg_struct/bitstream.py) · [Đọc APP1/EXIF](../../src/aletheia/analyzers/jpeg_struct/exif.py) · [Kênh Y, DCT, lượng tử và nén thử](../../src/aletheia/analyzers/jpeg_struct/dct.py).
- [ELA](../../src/aletheia/analyzers/jpeg_struct/ela.py) · [Ghost](../../src/aletheia/analyzers/jpeg_struct/ghost.py) · [DQ: tìm chu kỳ và tính điểm khối](../../src/aletheia/analyzers/jpeg_struct/double_quant.py) · [Chuẩn hóa và trải bản đồ](../../src/aletheia/analyzers/jpeg_struct/maps.py) · [Điều kiện không chấm và hai phép trung bình nội bộ](../../src/aletheia/analyzers/jpeg_struct/analyzer.py).
- [Tách ba phép và tính chỉ số khi có mặt nạ](../../src/aletheia/analyzers/jpeg_struct/experiment.py) · [Danh sách chia CASIA](../../data/splits/casia2.csv) · [Bảng kết quả riêng, bẫy dữ liệu và hai ca ghép cát/trời, mục 5 và 7](../jpeg_struct.md).
- [Dòng CASIA gốc của `jpeg_struct` trong e009](../fusion-e009/baseline.csv#L2) · [Báo cáo mức ảnh và giới hạn kiểm chứng](../fusion-e009/RESULTS.md).
