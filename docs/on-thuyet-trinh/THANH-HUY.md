# Thành Huy · Tìm mảng sao chép và dấu máy ảnh

[Lịch cả nhóm](README.md) · [Slide](../../slides/aletheia.pdf) · **06:30–11:30** từ đầu buổi, lịch có demo · Nhận từ Khánh Vi, chuyển cho Hưng Hoàng. **Câu móc:** Cùng dịch → thử hàng xóm → xoay theo mốc → so độ hạt → xem nhịp màu.

## Nói trên lớp

### Slide 9 · 06:30–07:30 · Block-DCT: cả mảng cùng dịch

*Đón câu hỏi của Vi. Rê tay theo ba mũi tên ngang giữa hai mảng đường, rồi chỉ bức tường bên phải.*

> Nếu người sửa lấy nền ngay trong ảnh như Vi vừa hỏi, em sẽ tìm xem có vết nứt nào trên mặt đường xuất hiện hai lần không. Giả sử họ chép một mảng đường bên trái sang phải để che chiếc xe. Cả vết nứt lẫn những hạt đá cạnh nó sẽ đi cùng nhau.
>
> Chúng em trượt một ô nhỏ trên ảnh. Vẫn là phép DCT Vi vừa giới thiệu, nhưng lần này chúng em dùng nó để mô tả cách sáng tối thay đổi trong ô, rồi tìm ô giống nó ở xa. Ba mũi tên này cùng hướng và dài bằng nhau. Đó là dấu hiệu cả mảng đã dịch đi. Nhưng nhìn sang phải, một bức tường xây đều cũng có thể cho những mũi tên như thế.

### Slide 10 · 07:30–08:30 · PatchMatch: thử ô bên cạnh

*Đi theo cung từ A đến B, chỉ hai chấm ở ô kế bên rồi hai nét chéo phía dưới. Đối chiếu cụm mũi tên rời rạc bên phải.*

> Giờ em có một cách tìm khác. Giả sử đã tìm được ô B khá giống ô A. Muốn biết chấm đá ngay bên phải A có bản sao ở đâu, em sẽ thử ngay bên phải B trước. Nếu đúng, em có thêm gợi ý để tìm tiếp. Đó là cách PatchMatch tận dụng kết quả của ô hàng xóm.
>
> Để so hai ô, chúng em dùng một cách mô tả hình dạng gọi là Zernike. Mình đo xem từng kiểu hoa văn quanh tâm mạnh đến đâu, thay vì chỉ nhớ nó quay về hướng nào. Nhờ vậy khi mảng đường xoay, ta vẫn có cơ hội nhận ra nó. Rồi chúng em kiểm tra xem cả cụm có theo một quy luật chung không. Nếu mỗi ô chỉ một hướng như hình bên phải, em chưa tin cặp A và B.

### Slide 11 · 08:30–09:30 · SIFT và RANSAC: xoay theo điểm mốc

*Chỉ đầu mũi tên trên hai biển, lần theo hai cặp góc màu xanh, dừng ở dấu × trên đường đứt màu cam.*

> Nếu người sửa xoay cả miếng dán, các mũi tên nối hai vùng không còn song song. Mình nhìn hai biển chỉ đường này. Dù biển bên phải đã nghiêng, ta vẫn nhận ra đầu mũi tên và hai góc bên trái. SIFT cũng tìm những điểm dễ nhận lại như vậy, ở nhiều mức phóng to hay thu nhỏ.
>
> Nhưng nối nhầm góc trên bên này với góc dưới bên kia thì sao? RANSAC thử xoay, đổi cỡ và dịch một biển, rồi đếm xem bao nhiêu cặp điểm chồng khít. Đường màu cam không theo phép biến đổi ấy nên bị loại. Chúng em còn chồng hai vùng để so cả nét lẫn màu. Nếu chỉ chép một mảng đường trơn, có khi ngay từ đầu đã thiếu mốc để thử.

### Slide 12 · 09:30–10:30 · DWT: hai mảng sáng như nhau, hạt khác nhau

*So hai hàng “Có hạt” và “Trơn” ở cột giữa trước, rồi che cột giữa bằng tay và chỉ hai ô “Dao động nhỏ”.*

> Thế nếu chẳng có điểm mốc nào thì còn nhìn được gì? Em quay lại mảng đường che xe. Người sửa có thể làm mờ miếng dán để giấu đường viền. Nhìn từ xa, hai mảng đường vẫn sáng như nhau. Nhìn kỹ, một bên còn lấm tấm, một bên lại mịn hơn hẳn.
>
> Phép biến đổi wavelet, gọi tắt là DWT, giúp chúng em tách phần thay đổi rất nhỏ ở cột bên phải. Chúng em so độ mạnh của phần này giữa các vùng. Cả vùng quá mịn lẫn vùng quá nhiều hạt đều đáng xem lại. Nhưng cỏ và trời trong ảnh thật cũng khác độ hạt. Ngược lại, nếu chỉ bê nguyên mảng đường sang, độ hạt có thể chẳng đổi chút nào.

### Slide 13 · 10:30–11:30 · CFA: nhịp màu của cảm biến

*Chỉ ô R viền đậm bên trái, lần theo bốn mũi tên G vào ô G? ở giữa. Dừng ở dòng cuối trước khi mời Hoàng.*

> Còn một dấu nữa đến từ cách máy ảnh ghi màu. Trên cảm biến kiểu Bayer này, ô giữa chỉ đo màu đỏ. Vậy màu lục ở đó từ đâu ra? Máy ảnh ước lượng nó từ các ô lân cận. Cứ thế, những chỗ đo trực tiếp và những chỗ được điền màu lục xen kẽ như bàn cờ.
>
> Nếu nhịp ấy còn rõ trên nền nhưng lệch ở miếng đường che xe, chúng em sẽ xem kỹ chỗ đó. Còn nếu cả ảnh đã bị thu nhỏ đến mức mất nhịp, bộ dò CFA không cho điểm. Như vậy là thiếu dấu để so, chứ không phải ảnh thật.
>
> Nếu mặt đường được vẽ mới thì có thể chẳng có bản sao nào để tìm. Em mời Hưng Hoàng trình bày cách nhóm xử lý trường hợp này.

## Hiểu sâu để trả lời

### Một ảnh đi qua hai nhóm phép thử

Chỉ đưa **một ảnh RGB** vào bộ phân tích. Không đưa ảnh trước khi sửa hay mặt nạ đáp án vào để tìm cặp. Ba cách đầu đều tự so ảnh với chính nó; hai cách sau tìm chỗ lạc nhịp so với nền, không cần tìm bản sao.

```text
Ảnh RGB ┬─ Block-DCT / PatchMatch / SIFT → kiểm tra cặp vùng → lấy lớn nhất ┐
        └─ DWT / CFA → so từng vùng với nền → lấy trung bình phần có điểm ┘
                 ↓ gộp trong copymove_noise: điểm ảnh toàn cục + bản đồ vùng
                 ↓ chỉ chuyển điểm toàn cục sang fusion cùng JPEG và AI
```

**Đừng đọc mũi tên như thứ tự thời gian.** A và B ở slide 10 là hai ô trong cùng một ảnh, không phải hai ảnh ở slide 1. Khớp hai chiều có thể tô cả hai vùng. Chỉ từ cặp khớp chưa biết vùng nào được dán, ai dán hay bên dưới từng có xe.

### Từ ô giống nhau đến một cặp vùng đáng tin

- **Block-DCT — tìm phép dịch.** Dùng độ sáng, cửa sổ chồng nhau 8×8, bước 2 pixel. Loại ô ít biến thiên hoặc ít chi tiết; mặc định lúc chọn ô cần phương sai ≥ 35 và năng lượng Laplacian ≥ 2. Giữ 16 trong 64 hệ số theo thứ tự zigzag từ tần số thấp, làm tròn để sắp xếp; mỗi ô chỉ so với tối đa 10 hàng kế tiếp trong danh sách, không phải 10 ô sát nó trên ảnh. Nhanh hơn vét hết cặp nhưng có thể bỏ sót. Kiểm tra thêm màu và khoảng cách không gian tối thiểu 20 pixel.
- **Tính tay theo tọa độ (x; y).** Từ (20; 40) sang (100; 40) và từ (22; 46) sang (102; 46) đều dịch (+80; 0). Đảo thứ tự cặp cho (−80; 0); quy về cùng dấu để không tách phiếu. Gom các dịch chuyển gần nhau, cần ít nhất 10 cặp qua bước kiểm tra khối cho một cụm; ba mũi tên trên slide chỉ minh họa. Có thử bù lệch ±1 pixel. Đổi góc hoặc kích thước khiến một phép dịch duy nhất khó giải thích cả cụm.
- **PatchMatch — tìm gần đúng trên lưới.** Bước 3 pixel, cửa sổ 13×13. Lấy độ lớn các mô-men Zernike trên đĩa tròn, ghép thêm sắc độ trung bình Cb, Cr. Khi xoay lý tưởng quanh đúng tâm, pha của mô-men đổi nhưng độ lớn giữ nguyên. Lấy mẫu trên lưới, nội suy và đổi tỷ lệ có thể phá tính chất này. Khởi tạo ngẫu nhiên, quét 6 lượt với hạt giống 0; thử gợi ý từ hàng xóm, xen tìm ngẫu nhiên ở bán kính giảm một nửa dần. Mỗi ứng viên phải được so lại, không tự động nhận.
- **Kiểm hình học dày đặc (DLF).** Lọc trung vị 3×3 trên độ dịch để bớt mũi tên lạc. Trong cửa sổ 5×5, thử tìm một phép affine, tức một quy tắc tuyến tính cộng độ dịch, biến vị trí nguồn thành vị trí khớp. Ví dụ ba ô nguồn liên tiếp theo hàng ngang có thể sang ba ô đích theo hàng dọc khi xoay 90°. Hai đích đầu là (8; 4), (8; 5) thì thử đích tiếp (8; 6). Giữ cụm có ít nhất 9 ô đạt các điều kiện, ước lượng lại phép biến đổi cho cả cụm, tinh chỉnh dịch trong ±2 pixel.
- **SIFT — đi từ mốc thưa.** Trừ hai mức làm mờ Gaussian để tìm điểm nổi ở nhiều tỷ lệ, loại mốc dễ trượt dọc cạnh. Mô tả theo hướng nổi trội bằng RootSIFT 128 chiều. Tự ghép bằng g2NN, bỏ cặp gần nhau dưới 20 pixel. RANSAC lấy 2 cặp để thử phép đồng dạng (xoay, đổi cỡ đều, dịch; có lượt thử phản chiếu), gom cặp lệch tối đa 4 pixel, rồi tinh chỉnh affine nếu đủ điều kiện. Cần ít nhất 4 cặp phù hợp và phân bố không suy biến. **Bản chạy dùng SIFT, không có kết quả AKAZE**; phân công nêu hai lựa chọn, không phải hai thí nghiệm đã chạy.

**Kiểm lại bằng pixel cho cả ba cách.** Chồng ảnh theo phép biến đổi và phép ngược. So tương quan sáng tối đã trừ trung bình (NCC, cửa sổ 11×11) và trung bình độ lệch tuyệt đối RGB (9×9); đòi hỏi có chi tiết, đủ dịch chuyển và vùng liền chạm lân cận mốc. Chẳng hạn nhánh SIFT cần NCC ≥ 0,80, lệch RGB ≤ 12, mỗi thành phần giữ lại ít nhất 48 pixel và số pixel xác nhận cộng hai chiều ≥ 140. Đây là **điều kiện xác minh cặp**, không phải ngưỡng kết luận ảnh sửa. Mốc 0,80 của NCC tình cờ trùng ngưỡng ảnh SIFT trong lần chạy riêng.

**Hai nghĩa của độ phủ.** Trong một ảnh, tỷ phần pixel có giá trị bản đồ trên 0,15 sau làm mượt và chuẩn hóa dùng để cảnh báo hoa văn lặp. Block-DCT cần vừa có ít nhất 5 cụm dịch mạnh vừa phủ trên 30%; PatchMatch xét trên 45%, SIFT trên 55%. Khi bật cờ, giảm cả điểm lẫn bản đồ; không tự gán ảnh thật. Ở bảng thực nghiệm, độ phủ lại là **số ảnh có điểm / tổng ảnh**. Không dùng hai tỷ lệ này thay nhau.

### Hạt và nhịp màu đo hai việc khác nhau

**DWT.** Lọc thông cao Daubechies-4 theo cả hai chiều trên độ sáng, lấy cách mẫu 2 lần theo mỗi trục để có dải chi tiết chéo HH1. Ảnh 512×512 cho HH1 256×256, chia thành 16×16 khối, mỗi khối 16×16 hệ số. Trung vị độ lớn hệ số bằng 1,349 thì mức nhiễu ước lượng khoảng 1,349 / 0,6745 = 2. Hằng số này đến từ trung vị trị tuyệt đối của nhiễu Gauss chuẩn; dùng trung vị để vài cạnh mạnh ít chi phối hơn. So độ lệch hai phía của log(mức nhiễu + 0,25) quanh trung vị toàn ảnh, làm mượt, bỏ phần dưới 1,5 đơn vị lệch chuẩn bền. Điểm ảnh lấy từ phân vị 98 của phần vượt, không phải một hạt sáng nhất. HH1 vẫn chứa kết cấu cảnh.

**CFA.** Mô hình dự đoán đơn giản, không khẳng định máy ảnh nào cũng nội suy đúng như vậy. Bốn láng giềng lục 96, 100, 104, 100 cho dự đoán 100. Nếu giá trị thực trong ảnh là 103 thì sai số là +3. Giảm trọng số cạnh sắc; trong mỗi khối 16×16 so năng lượng sai số của hai nhóm chẵn/lẻ theo tổng tọa độ bằng log tỷ số, cộng 0,05 vào cả tử và mẫu. Nếu dưới 20% khối đủ tín hiệu hoặc trị tuyệt đối trung vị log tỷ số trên khối đủ tín hiệu dưới 0,15 thì **không có điểm, không có bản đồ CFA**. Khi có nền tham chiếu mới xét độ lệch cục bộ. Dịch ngang 1 pixel đảo chẵn/lẻ, dịch ngang 2 pixel thì không; đây là ví dụ về pha, không bảo đảm phát hiện được một lần dịch cụ thể.

### Gộp trong module khác gộp toàn hệ thống

Ví dụ tự tính: ba điểm khớp là 0,10; 0,80; 0,30. Nhóm sao chép lấy **lớn nhất = 0,80** vì một nhánh có thể bắt được vùng xoay mà hai nhánh khác bỏ qua. DWT cho 0,20, CFA thiếu điểm thì nhóm nhiễu có **trung bình = 0,20**, không chia hai. Điểm module là **0,95 × 0,80 + 0,05 × 0,20 = 0,77**. Bản đồ làm tương tự tại từng pixel, nên các vùng khác nhau có thể do các nhánh khác nhau đóng góp. Chỉ còn một nhóm thì dùng nguyên nhóm ấy; cả hai thiếu thì không chấm. Trọng số cố định ưu tiên cặp sao chép, không phải xác suất hay kết quả học trọng số.

Nếu JPEG thiếu và AI cho 0,43, fusion có AI nhận **(0,77 + 0,43) / 2 = 0,60**. JPEG mà thật sự cho **0** thì kết quả lại là **1,20 / 3 = 0,40**. Fusion không nhận năm điểm con, không tổng hợp bản đồ.

### Hai lần đo CoMoFoD: nhớ đúng bảng, đúng mẫu số

**Lần riêng của Thành Huy, sau sửa PatchMatch** (`6cd00c1`, bản gộp `2b0dfc82…`). CoMoFoD Small v2, 40 cặp validation = 80 ảnh để khóa ngưỡng; 160 cặp test = 160 ảnh gốc `_O` + 160 ảnh sửa `_F`. Cùng mã nguồn ảnh ở cùng tập. `_B` là đáp án vùng sửa cho ảnh `_F`, không tính thêm vào số ảnh. Kiểm đúng tập ID theo danh sách đã chốt. Chọn riêng F1 ảnh và trung bình F1 pixel theo ảnh trên lưới 0,05 đến 0,95, bước 0,05; duyệt tăng dần, bằng điểm thì giữ ngưỡng gặp trước.

- Block-DCT, PatchMatch và SIFT lần lượt đạt **AUC ảnh 0,588 / 0,660 / 0,700** và **IoU trung bình 0,119 / 0,241 / 0,322**. Ngưỡng ảnh tương ứng **0,05 / 0,05 / 0,80**; ngưỡng pixel đều 0,05. DWT có AUC 0,524. Bốn nhánh này mỗi nhánh chấm 320/320 ảnh. CFA chấm **0/320**, không chọn được ngưỡng; chỉ số thiếu chứ không bằng 0.
- Bản gộp nội bộ khóa **ảnh 0,35; pixel 0,05**. Có điểm **320/320**, AUC **0,683**, F1 ảnh **0,769**. Trên **160 ảnh có cả mask và bản đồ**, IoU trung bình **0,393**, F1 pixel trung bình **0,459**. Ví dụ tính IoU một ảnh: khoanh 80 pixel, đáp án 100, trùng 60 thì hợp là 120, IoU = 60/120 = 0,50. Lấy trung bình các IoU từng ảnh, không gọi 0,393 là tỷ lệ ảnh phát hiện đúng.
- Ca sai từ bản ghi lần riêng: `055_F.png` bị bỏ sót với điểm khoảng 0,00665 và IoU 0; `002_O.png` là ảnh gốc bị báo nhầm với điểm khoảng 0,918. Điểm cho biết quyết định sai, chưa chứng minh nguyên nhân. Không lấy bảng chia nhóm phép biến đổi hay ca ảnh của lần chạy lịch sử trước sửa PatchMatch để giải thích lần này.

**Khi thầy chỉ slide 19, dùng benchmark chung e009** (`13218d2`, ảnh gốc, chỉ cấp ảnh). Trên 320 PNG, JPEG không chấm ảnh nào. Vì vậy cả 320 điểm fusion không AI chỉ đến từ `copymove_noise`; hai hàng còn có cùng ngưỡng khoảng **0,415886**, nên cùng AUC **0,684** và F1 **0,762**. Fusion có AI nhận hai điểm mỗi ảnh, ngưỡng khoảng **0,487551**, AUC **0,709**, F1 **0,741**. Ngưỡng này do lần chạy chung chọn trên validation, tối đa F1 và ưu tiên ngưỡng cao hơn khi hòa. Không thay bằng 0,35 của lần riêng. Khác ngưỡng có thể đổi F1, **không đổi AUC nếu giữ nguyên điểm**. Hai lần khác phiên bản và quy trình; chưa đối chiếu từng điểm thì không quy chênh AUC cho một sửa đổi cụ thể. CoMoFoD từng được xem trước, không gọi là ngoại kiểm hoàn toàn độc lập.

## Thầy hỏi, em đáp

### 01 · Vừa · Vi vừa bảo PNG không có điểm JPEG, sao em vẫn làm DCT được?

**Em:** Em tính DCT mới từ các ô sáng tối của ảnh đã đọc ra. Em cần so nội dung hai ô chứ không cần bảng lượng tử của lần lưu JPEG. PNG vẫn có pixel để làm việc đó; em không suy ngược lịch sử nén từ các hệ số vừa tính.

### 02 · Vừa · Hai mảng đường khớp gần như tuyệt đối, em chỉ được chỗ chiếc xe từng đứng chưa?

**Em:** Chưa ạ. Đổi chiều ghép thì hai vùng vẫn khớp. Bộ dò còn kiểm tra cả phép thuận lẫn phép ngược và có thể tô cả hai. Em chỉ đề nghị kiểm tra cặp vùng đó, chưa biết đâu là chỗ dán, càng chưa biết nó từng che vật gì.

### 03 · Vừa · Tường gạch thật cho cả trăm cặp khớp, máy của em sẽ tin hết à?

**Em:** Không ạ. Tường đều có thể lặp sau một viên, hai viên, cả một hàng. Block-DCT giảm điểm khi có ít nhất 5 cụm dịch mạnh và vùng nổi phủ trên 30% ảnh. Nhưng hàng gạch chỉ nằm trong một góc có thể lọt qua điều kiện này, nên vẫn có báo nhầm.

### 04 · Vừa · PatchMatch cứ truyền cặp sai cho hàng xóm thì cả vùng sai theo sao?

**Em:** Cặp trước chỉ gợi ý nơi thử. Ô sau vẫn tự so đặc trưng và giữ ứng viên tốt hơn; còn có bước tìm ngẫu nhiên và kiểm tra hình học cả cụm. Một hoa văn lặp có thể nhất quán cả cụm, nên các bước đó giảm rủi ro chứ không bảo đảm đúng.

### 05 · Vừa · Hai mảng cùng độ sáng trung bình, dựa vào đâu em bảo một mảng mịn hơn?

**Em:** Ví dụ 98, 102, 98, 102 và bốn số 100 đều có trung bình 100 nhưng mức dao động khác nhau. DWT đo chi tiết nhỏ trên ảnh hai chiều theo ý đó. Em không gọi mọi dao động là nhiễu cảm biến vì cỏ thật cũng có nhiều chi tiết hơn trời.

### 06 · Khá · Nếu người sửa xoay miếng dán 90° thì hình mũi tên song song ở slide 9 sai rồi còn gì?

**Em:** Đúng là không thể bắt mọi điểm dịch cùng một đoạn nữa. Khi đi sang phải một ô ở nguồn, ta có thể phải đi xuống một ô ở đích. PatchMatch thử bước theo nhiều hướng rồi kiểm tra quan hệ affine; SIFT tìm mốc theo hướng cục bộ. Vùng quá nhỏ hoặc quá trơn thì cả hai vẫn có thể bỏ sót.

### 07 · Khá · Phân công có AKAZE, thế số nào chứng minh SIFT hơn AKAZE?

**Em:** Không có so sánh ấy ạ. Nhánh chạy thực tế là SIFT với mô tả RootSIFT, tự khớp g2NN rồi RANSAC. AUC 0,700 là của cả nhánh đó trong thí nghiệm riêng. Muốn kết luận hơn AKAZE phải có nhánh đối chứng chạy cùng ảnh và quy tắc đánh giá.

### 08 · Khá · Hình chỉ có ba cặp xanh, sao em nói máy đủ điểm để chấp nhận phép xoay?

**Em:** Hình giải thích cặp sai, không minh họa đủ số lượng. Hai cặp có thể khởi tạo một giả thuyết đồng dạng, nhưng bản chạy cần ít nhất bốn cặp phù hợp trong sai số 4 pixel, còn kiểm tra độ trải của mốc và vùng pixel sau khi chồng. Chỉ ba cặp như hình thì chưa qua.

### 09 · Khá · Người ta chỉnh sáng cả miếng dán, tương quan vẫn cao, em có bỏ qua màu không?

**Em:** Không ạ. Tương quan đã trừ trung bình có thể vẫn cao khi cộng đều một lượng sáng. Nhánh SIFT còn yêu cầu độ lệch tuyệt đối RGB trung bình không quá 12. Nếu cả ba kênh cùng tăng 20 và không bị cắt ngọn thì cửa sổ ấy không qua, dù đúng là bản sao. Đó là cái giá của việc lọc khớp nhầm.

### 10 · Khá · CFA chấm được 0 trên 320 ảnh, vậy độ chính xác của nó là 0% hay 100%?

**Em:** Cả hai đều sai. Độ phủ là 0%; không có quyết định nào để tính độ chính xác. Ảnh thu nhỏ có thể mất nhịp Bayer toàn cục. Muốn đánh giá riêng CFA, em cần thêm ảnh còn dấu nền, kèm đối chứng phá dấu cục bộ; 320 ảnh này không cho biết nó phân loại tốt đến đâu.

### 11 · Khó · Hai bản sao gần bằng nhau làm phép thử láng giềng gần nhất thất bại, nhánh điểm mốc xử lý được không?

**Em:** Có thể ạ. Giả sử các khoảng cách mô tả đã sắp là 0,15; 0,16; 0,60. Tỷ số đầu khoảng 0,94, không nhỏ hơn 0,62. g2NN thử tiếp 0,16 / 0,60 ≈ 0,27 nên giữ cả hai ứng viên đầu. Đó mới là cặp đề xuất, chưa phải hai vùng đã xác minh.

**Nếu thầy vặn thêm:** Còn phải loại mốc cách nhau dưới 20 pixel, kiểm tra khoảng cách mô tả không quá 0,72 cho nhóm nhận, rồi qua RANSAC. Nếu mọi khoảng cách đều gần bằng nhau, không có bước nhảy đủ lớn thì phép thử vẫn từ chối.

### 12 · Khó · Cả cửa sổ cùng trỏ về một điểm thì sai số khớp affine bằng 0, sao không tính là bản sao hoàn hảo?

**Em:** Vì mặt phẳng đã bị ép thành một điểm. Một phép hằng cho sai số bằng 0 nhưng không bảo toàn một vùng hai chiều nào. DLF kiểm tra thêm trị tuyệt đối định thức của phần tuyến tính cục bộ, phải từ 0,35 đến 3. Trỏ hết vào một điểm cho định thức 0 nên bị loại.

**Nếu thầy vặn thêm:** Xoay thuần có định thức 1, phản chiếu có thể là −1 nên xét trị tuyệt đối. Phóng đều gấp đôi cho định thức 4, đã vượt cửa lọc cục bộ. Khoảng 0,25 đến 4 là kiểm tra khác, ở bước khớp lại cả thành phần, không thay thế cửa lọc trước.

### 13 · Khó · DWT rất chắc, cho 1, còn ba bộ tìm bản sao đều cho 0, module có bật cảnh báo ở ngưỡng 0,35 không?

**Em:** Không ạ. Giả sử CFA thiếu điểm, nhóm nhiễu bằng 1, nhóm sao chép vẫn có điểm bằng 0. Tổng là 0,95 × 0 + 0,05 × 1 = 0,05. Ở ngưỡng ảnh 0,35 của lần riêng, nhiễu một mình không kéo được ca này qua ngưỡng.

**Nếu thầy vặn thêm:** Nếu cả nhóm sao chép thật sự thiếu kết quả chứ không phải cho 0, bộ gộp dùng nguyên nhóm còn lại. Với hai nhóm cùng có điểm, lấy lớn nhất cũng có giá: một nhánh khớp nhầm mạnh có thể lấn hai nhánh đúng. Chưa có đối chứng ở đây chứng minh trọng số 95/5 là tối ưu.

### 14 · Khó · Bảng riêng F1 là 0,769, slide 19 là 0,762, có phải em thử lại ngưỡng trên test để lấy số đẹp hơn?

**Em:** Không ạ. Lần riêng chọn trên 80 ảnh validation bằng lưới bước 0,05 rồi khóa ngưỡng ảnh 0,35. Lần e009 cũng chọn trên validation nhưng dùng quy tắc ưu tiên ngưỡng cao khi hòa, khóa khoảng 0,415886. Em dùng 0,762 khi nói slide 19, không chọn số lớn hơn giữa hai lần.

**Nếu thầy vặn thêm:** Hai lần ghi nhận AUC 0,683 và 0,684. Chỉ dời ngưỡng trên cùng dãy điểm thì không thể đổi thứ hạng. Em sẽ đối chiếu phiên bản, đầu vào và điểm theo từng ID trước khi nói nguyên nhân. Khóa ngưỡng cũng không xóa được việc nhóm từng xem CoMoFoD trước đó.

### 15 · Khó · Thêm AI bắt thêm ảnh sửa, tại sao F1 trên CoMoFoD lại giảm, em tính ngay được không?

**Em:** Được ạ. Ở e009, không AI bắt đúng 138 ảnh sửa, báo nhầm 64 ảnh thật, bỏ sót 22. F1 bằng 2 × 138 / (2 × 138 + 64 + 22) ≈ 0,762. Có AI thì các số là 143, 83, 17, nên F1 bằng 286 / 386 ≈ 0,741. Bắt đúng tăng ròng 5 ảnh nhưng báo nhầm tăng ròng 19 ảnh.

**Nếu thầy vặn thêm:** Mẫu số của tỷ lệ báo nhầm là 160 ảnh thật: từ 64/160 = 40% lên 83/160 ≈ 51,9%. AUC lại đo thứ tự, không dùng hai ngưỡng ấy. Khoảng 95% cho chênh AUC là [−0,003; +0,054], chứa 0 nên em không khẳng định lợi ích xếp hạng ổn định.

## Đối chiếu

- [Hình thật slide 9–13 và đầu phần của Hoàng](../../slides/traces.tex) · [Lịch có demo và câu chuyển](../fusion-e009/THUYET-TRINH.md) · [Phạm vi phân công](../../PHANCONG.md).
- [Chọn ô, bỏ phiếu và xác minh Block-DCT](../../src/aletheia/analyzers/copymove_noise/block_dct.py#L187) · [Mô tả Zernike](../../src/aletheia/analyzers/copymove_noise/patchmatch.py#L68) · [DLF và lọc ứng viên](../../src/aletheia/analyzers/copymove_noise/patchmatch.py#L349).
- [Ghép g2NN](../../src/aletheia/analyzers/copymove_noise/keypoint_ransac.py#L258) · [RANSAC và kiểm tra điểm mốc](../../src/aletheia/analyzers/copymove_noise/keypoint_ransac.py#L368) · [Kiểm tra pixel hai chiều](../../src/aletheia/analyzers/copymove_noise/common.py#L176).
- [DWT và ước lượng nhiễu](../../src/aletheia/analyzers/copymove_noise/dwt_noise.py) · [CFA và điều kiện không chấm](../../src/aletheia/analyzers/copymove_noise/cfa.py) · [Quy tắc gộp nội bộ](../../src/aletheia/analyzers/copymove_noise/analyzer.py#L67).
- [Danh sách cặp CoMoFoD](../../data/splits/comofod.csv) · [Chọn ngưỡng lần riêng](../../src/aletheia/analyzers/copymove_noise/experiment.py#L253) · [Bảng sau khi sửa PatchMatch, mục 7](../copymove_noise.md#kết-quả-sau-khi-sửa-patchmatch). Hai ví dụ `055_F` và `002_O` lấy từ bản ghi từng ảnh của lần riêng, không phải bảng lịch sử.
- [Slide 19](../../slides/benchmark.tex) · [Phiên bản e009](../fusion-e009/provenance.json) · [Ngưỡng và độ phủ CoMoFoD](../fusion-e009/baseline.csv#L12-L16) · [Đếm đúng, sai](../fusion-e009/confusion.csv#L72-L76) · [Khoảng bất định và giới hạn](../fusion-e009/RESULTS.md).
