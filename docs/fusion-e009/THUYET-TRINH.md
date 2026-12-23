# Aletheia — Nếu một chiếc xe bị xóa khỏi ảnh, ta tìm dấu vết ở đâu?

**Tập nói theo vai:** [Bốn sổ tay và 60 câu phản biện có đáp án](../on-thuyet-trinh/README.md) dùng lịch 30 phút **có demo**. Mỗi người có lời nói theo slide, hình cần chỉ và phần kiến thức để trả lời thầy.

**Kịch bản 22 slide · 27 phút trình bày + 3 phút hỏi đáp = 30 phút.** Mốc giờ tính từ lúc bắt đầu. Slide 1 cũng là trang bìa; không thêm slide mục lục hay cảm ơn. Phần in đậm đầu mỗi slide là tiêu đề có thể đưa thẳng vào PowerPoint. “Chiếu” là nội dung trên màn hình; “Nói” là lời dẫn, không chép cả đoạn lên slide.

| Mốc | Slide | Người nói gợi ý | Câu hỏi khán giả cần trả lời được |
|---|---|---|---|
| 00:00–04:00 | 1–4 | Gia Huy | Máy kiểm tra dữ liệu ảnh hay kiểm tra sự thật của câu chuyện? |
| 04:00–08:15 | 5–8 | Khánh Vi | Lưu ảnh JPEG có thể để lại dấu gì? |
| 08:15–14:30 | 9–13 | Thành Huy | Có mảng nào lặp lại, hoặc có dấu máy ảnh không giống phần còn lại? |
| 14:30–17:00 | 14–15 | Hưng Hoàng | Nếu vùng thay thế do AI vẽ mới thì tìm gì? |
| 17:00–27:00 | 16–22 | Gia Huy | Gộp bằng chứng ra sao, và thực tế có tốt hơn không? |
| 27:00–30:00 | Giữ slide 22 | Cả nhóm | Hỏi đáp |

**Phương án có demo trực tiếp, vẫn đủ 30 phút:** dùng 03:00 cho slide 1–4, 03:30 cho 5–8, 05:00 cho 9–13, 02:15 cho 14–15 và 01:00 cho slide 16. Chuyển sang [demo web 5 phút](../../app/README.md#kịch-bản-demo-5-phút) lúc **14:45–19:45**. Quay lại slide 17–22 lúc **19:45–27:00**, sau đó hỏi đáp **27:00–30:00**. Các mốc trên tiêu đề từng slide bên dưới là lịch *không demo*.

## I. Đặt vấn đề → image forensics là gì?

### 1 · 00:00–01:00 · Chiếc xe đã biến mất hay chưa từng ở đó?
**Chiếu:** Hai hình minh họa cùng một bãi xe, A có xe đỏ, B không có. Ghi nhỏ “tình huống minh họa, không thuộc benchmark”. Chờ vài giây trước khi nói tiếp.

**Nói:** “Nếu phòng bảo hiểm chỉ nhận được ảnh B, chúng ta có thể khẳng định ở đó chưa từng có chiếc xe không?” Che ảnh A. “Khi hai ảnh đặt cạnh nhau, ai cũng nhìn ra khác biệt. Bài toán của nhóm khó hơn: hệ thống chỉ được xem **một tệp ảnh**, không được xem phiên bản trước khi sửa.”

### 2 · 01:00–02:00 · Cùng một bãi xe trống, ba cách tạo ra nó
**Chiếu:** Ba hình vẽ: lấy nền đường từ **ảnh khác** để dán vào; sao chép nền từ **chính ảnh này**; nhờ AI **vẽ mới** vùng nền. Gắn thuật ngữ dưới hình: *splicing*, *copy–move*, *inpainting*.

**Nói:** “Mắt ta thấy cùng một kết quả: bãi trống. Nhưng ba cách làm không để lại cùng một dấu. Nếu nhóm chỉ đi tìm vùng lặp lại, có hai cách sửa mà ta có thể bỏ qua.”

### 3 · 02:00–03:00 · Giám định ảnh số là đọc dấu vết của quá trình tạo ảnh
**Chiếu:** `Cảm biến ghi → phần mềm xử lý → tệp được lưu`. Bên dưới: “Ảnh có dấu hiệu sửa?” khác “Câu chuyện đi kèm có thật?”.

**Nói:** “Giống như đọc vết tẩy trên giấy: ta tìm chỗ giấy có dấu khác thường, chứ không từ đó biết ai đã tẩy hay vì sao. Một bức ảnh thật đi kèm chú thích sai vẫn có thể không để lại dấu sửa nào trong tệp.”

### 4 · 03:00–04:00 · Một điểm cho cả ảnh, một bản đồ cho từng vùng
**Chiếu:** Một ảnh minh họa cạnh hai đầu ra: **điểm nghi ngờ** và **bản đồ vùng cần xem lại**. Bản đồ dùng đồ họa minh họa, không giả làm đầu ra thực nghiệm.

**Nói:** “Điểm để xếp ảnh nào nên xem trước; bản đồ trả lời nên nhìn vào đâu. Điểm 0,8 không mặc nhiên có nghĩa ‘80% là giả’. Trong bài này, fusion chỉ gộp **điểm của cả ảnh**, không vẽ bản đồ mới.” **Chuyển cho Vi:** “Dấu đầu tiên đôi khi nằm ngay trong cách tệp được lưu.”

## II. Khánh Vi — dấu nén JPEG

### 5 · 04:00–05:00 · JPEG giữ ảnh nhỏ bằng cách làm tròn
**Chiếu:** Phóng một ô 8×8. Vẽ hai mẫu “màu thay đổi chậm” và “sọc thay đổi nhanh”; sau đó là một thước chia vạch. Ghi nhỏ: *DCT = tách các kiểu biến thiên; lượng tử hóa = làm tròn*.

**Nói:** “JPEG chia ảnh thành ô nhỏ và mô tả mỗi ô bằng các kiểu biến thiên từ thô đến mịn. Để tốn ít chỗ, nó làm tròn các con số. Trong đầu tệp còn có bảng ghi các bước làm tròn của lần lưu cuối. Bảng đó cho biết **tệp được lưu thế nào**, không tự chứng minh ai đã sửa hay sửa vùng nào.”

### 6 · 05:00–06:00 · ELA: lưu thử một lần rồi nhìn phần chênh lệch
**Chiếu:** `Ảnh → nén thử → so với ảnh ban đầu`. Vẽ hai vùng: mặt đường phẳng và vạch sơn sắc nét. Tô phần thay đổi, không tô nhãn “vùng giả”.

**Nói:** “Ta lưu thử cả ảnh ở cùng một mức rồi hỏi vùng nào thay đổi nhiều hơn xung quanh. Giống như photocopy một trang rồi chồng hai bản lên nhau. Cần cẩn thận: mép vạch sơn thật cũng có thể sáng trên bản chênh lệch. **Sáng nghĩa là thay đổi nhiều, không có nghĩa là giả.**”

### 7 · 06:00–07:00 · JPEG Ghost: thử nhiều mức thay vì đo một lần
**Chiếu:** Hai đường minh họa sai khác theo chất lượng nén. Đánh dấu hai điểm thấp nhất; không dùng trục số giả làm số đo.

**Nói:** “ELA giống thử một chìa khóa. Ghost thử một chùm chìa: ở mức nén nào vùng này đổi ít nhất? Nếu nền và miếng dán có mức khớp khác nhau, đó là một manh mối về lịch sử nén. Nếu hai vùng từng được lưu giống nhau, phép thử có thể không phân biệt được.”

### 8 · 07:00–08:15 · Nén hai lần: tìm những nấc số bị bỏ trống
**Chiếu:** Ví dụ đồ chơi: lần đầu chỉ giữ các bội `0, 10, 20, 30`; lần sau chia theo bước 5, các chỉ số thu được là `0, 2, 4, 6`. Khoanh những nấc lẻ vắng mặt.

**Nói:** “Hai lần làm tròn có thể để lại một nhịp trống trong bảng đếm. Thuật toán tìm nhịp ấy và xem nó có nhất quán giữa các vùng không. Mạng xã hội cũng có thể nén lại **toàn ảnh** mà không thay đổi nội dung. Và khi tệp là PNG, bộ đọc JPEG không có bằng chứng để chấm — đó không phải một phiếu ‘ảnh thật’.” **Chuyển cho Thành Huy:** “Nếu người sửa lấy nền ngay trong cùng tấm ảnh thì sao?”

## III. Thành Huy — tìm mảng sao chép và dấu máy ảnh

### 9 · 08:15–09:30 · Block-DCT: nhiều mảnh cùng chỉ về một hướng
**Chiếu:** Hai mảng nhựa đường, mỗi mảng chia ô; nối các cặp giống nhau bằng mũi tên. Đặt cạnh ví dụ hàng gạch lặp tự nhiên.

**Nói:** “Mỗi ô được rút thành một mô tả ngắn về sáng tối. Một ô giống ô khác chưa nói lên nhiều. Nhưng nếu nhiều ô liền nhau đều có bản giống hệt cách sang phải cùng một khoảng, ta thấy cả mảng như được nhấc đi rồi đặt xuống. Tường gạch thật cũng lặp, nên không thể chỉ đếm số ô giống nhau.”

### 10 · 09:30–10:45 · PatchMatch: một cặp khớp gợi ý cho ô hàng xóm
**Chiếu:** Ô A tìm được ô B có hình gần giống. Lần lượt làm hiện ba cặp hàng xóm; đặt cạnh một ví dụ có mũi tên chỉ lung tung.

**Nói:** “Như ghép tranh: khi tìm được góc của một mảnh, ta thử luôn các mảnh bên cạnh thay vì tìm lại từ đầu. Nhóm tóm tắt hình dạng quanh mỗi ô theo cách ít nhạy với xoay, rồi kiểm tra cả cụm có cùng di chuyển hợp lý không. Một mảng nhỏ hoặc bị co giãn mạnh vẫn có thể lọt.” Ghi tên *Zernike* và *kiểm tra hình học* nhỏ dưới hình; không cần đọc công thức.

### 11 · 10:45–12:00 · SIFT + RANSAC: dùng điểm mốc để khớp hai vùng xoay khác nhau
**Chiếu:** Hai hình cùng một biển báo, một hình xoay nhẹ. Nối góc chữ hoặc ốc vít; gạch bỏ một đường nối sai.

**Nói:** “Thay vì so mọi ô, SIFT tìm những điểm dễ nhận lại, như góc chữ trên biển báo. RANSAC thử một phép xoay và dịch rồi hỏi có bao nhiêu cặp điểm đồng ý. Cuối cùng chồng hai vùng theo phép đó để kiểm tra xem chúng có thực sự giống nhau. Cách này hợp với biển báo có nhiều nét, kém hữu ích trên một bức tường trắng.”

### 12 · 12:00–13:15 · DWT: phần hạt mịn có đều với nền không?
**Chiếu:** Hai miếng tô cùng độ sáng, một miếng có hạt mịn, miếng kia trơn. Tách hình thành “nét lớn” và “dao động nhỏ”.

**Nói:** “Hai mảng cùng màu vẫn có thể có độ hạt khác nhau. Phép wavelet, viết tắt DWT, tách phần thay đổi rất nhỏ rồi so độ mạnh của nó giữa các vùng. Một miếng dán quá mịn giữa nền có hạt đáng để xem lại. Nhưng cỏ và bầu trời trong ảnh thật vốn đã khác nhau; độ hạt chỉ là một dấu, không phải kết luận.”

### 13 · 13:15–14:30 · CFA: máy ảnh đã điền những màu nào?
**Chiếu:** Lưới ô đỏ, lục, lam của cảm biến kiểu Bayer. Chọn một ô rồi minh họa cách ước lượng màu còn thiếu từ ô bên cạnh.

**Nói:** “Hình ta xem có đủ ba màu ở mỗi điểm, nhưng ở loại cảm biến này, một ô chỉ đo trực tiếp một màu. Máy ảnh điền các màu còn lại theo quy luật. Nếu nhịp đó còn rõ trên nền mà lệch ở một vùng, ta có lý do xem kỹ. Nếu toàn ảnh đã thu nhỏ và nhịp biến mất, câu trả lời đúng là **không đủ dấu để chấm**.” **Chuyển cho Hưng Hoàng:** “Còn khi phần đường được máy vẽ mới, có thể chẳng có bản sao nào để tìm.”

## IV. Hưng Hoàng — AI đọc ảnh theo hai cách

### 14 · 14:30–15:45 · RGB và SRM: một ảnh, hai góc nhìn
**Chiếu:** Cùng một hình minh họa ở hai cột: ảnh màu và phần dư làm nổi các biến thiên cục bộ. Ghi “không phải mặt nạ vùng giả” dưới cột SRM.

**Nói:** “Một nhánh nhìn ảnh màu như mình nhìn: vật thể, đường biên và bối cảnh. Nhánh kia dùng bộ lọc cố định để giảm phần nền thay đổi chậm, làm nổi các chênh lệch nhỏ. Đó là SRM. Nó cũng làm nổi cạnh của vật thật, nên ta không gọi nơi sáng là nơi bị sửa. Mạng phải học xem dấu đó có ý nghĩa gì trong bối cảnh.”

### 15 · 15:45–17:00 · Mạng học từ đáp án vùng sửa, rồi tạo một điểm cho ảnh
**Chiếu:** `Ảnh + mặt nạ mẫu khi học → mạng hai nhánh → bản đồ khi kiểm tra → điểm ảnh toàn cục`. Minh họa khoanh một vùng nhỏ trên bản đồ.

**Nói:** “Lúc học, mạng có mẫu đáp án chỉ vùng nào đã sửa. Lúc kiểm tra không có đáp án. Hai nhánh gộp đặc trưng để vẽ **một** bản đồ. Nhóm lấy trung bình 1% vị trí có điểm cao nhất: một miếng dán nhỏ sẽ không bị cả bãi xe lấn át. Điều đó không có nghĩa đúng 1% ảnh bị sửa. Mô hình từng học trên một loại ảnh cũng có thể sang bộ khác thì kém đi.” **Chuyển cho Gia Huy:** “Bây giờ ta có ba loại điểm; làm sao đi đến một quyết định?”

## V. Gia Huy — gộp bằng chứng → benchmark → trả lời câu hỏi đầu bài

### 16 · 17:00–18:15 · Fusion: lấy trung bình điểm, không bỏ phiếu
**Chiếu:** Ca A1 thật từ AutoSplice: `JPEG 0,552 + copy–move 0,00004 + AI 0,905 → trung bình 0,486`. Đánh dấu ngưỡng fusion `0,488`. Nếu không có điểm JPEG, chỉ chia cho hai.

**Nói:** “Đây là ảnh đã sửa. AI riêng vượt ngưỡng của nó, nhưng trung bình ba điểm lại nằm ngay dưới ngưỡng fusion, nên fusion bỏ sót. Số gần 0 vẫn là một điểm; thiếu điểm thì mới bỏ ra khỏi phép tính. Không học trọng số, không biểu quyết và cũng không có quy luật cứ thêm một bộ dò là quyết định đúng hơn.” [Nguồn ca A1](CASES.md).

### 17 · 18:15–19:30 · Phép thử công bằng: giữ nguyên ảnh và ngưỡng
**Chiếu:** CASIA **7.601**, AutoSplice **876**, CoMoFoD **320**, CocoGlide **1.024**. Một hàng biểu tượng: gốc, JPEG Q75, resize, chụp màn hình mô phỏng, nhiễu, mờ, chỉnh màu.

**Nói:** “Chúng em so năm phương án: ba bộ dò riêng và hai fusion, có hoặc không AI. Cùng 9.821 ảnh, mỗi ảnh thử bảy điều kiện độc lập: 68.747 lượt chấm, không phải từng ấy ảnh khác nhau. Ngưỡng đã khóa trước khi chấm test và giữ nguyên sau biến đổi. CocoGlide dùng ngưỡng AutoSplice.”

### 18 · 19:30–21:00 · Xếp ảnh đúng thứ tự khác với bật cảnh báo đúng lúc
**Chiếu:** Ba thẻ ảnh trên một trục điểm, kèm một vạch ngưỡng có thể trượt. Bên dưới chỉ ghi `AUC: thứ tự` và `F1: cảnh báo ở ngưỡng đã chọn`.

**Nói:** “Lấy ngẫu nhiên một ảnh sửa và một ảnh thật: bộ dò có thường cho ảnh sửa điểm cao hơn không? AUC đo đúng ý này; 0,5 tương đương xếp ngẫu nhiên, không phải ‘phát hiện đúng nửa số ảnh’. Đặt thêm vạch để báo động, ta có hai câu hỏi mới: trong các báo động, bao nhiêu cái đúng; trong các ảnh sửa, ta bắt được bao nhiêu? F1 cân bằng hai câu đó. Dịch vạch có thể đổi F1 dù thứ tự không đổi.”

### 19 · 21:00–22:30 · Thêm AI giúp xếp hạng tốt hơn trên cả bốn tập gốc
**Chiếu:** [Hình AUC/F1 đã đối chiếu](baseline-metrics.svg). Chỉ làm nổi hai hàng fusion và cột AUC. Đọc một cặp: **AutoSplice 0,542 → 0,659**; chỉ tay vào ba cặp còn lại thay vì đọc hết bảng.

**Nói:** “Đây là so fusion có AI với **chính fusion không AI**, không phải so với AI chạy riêng. Ước lượng AUC đều tăng. Nhưng hãy nhìn CoMoFoD: AUC từ 0,684 lên 0,709, còn F1 từ 0,762 **xuống** 0,741. Khoảng bất định của mức tăng AUC trên tập này còn bao gồm 0. Vì vậy không thể kết luận ‘thêm AI luôn phát hiện tốt hơn’.”

### 20 · 22:30–24:00 · AutoSplice: bắt thêm ảnh sửa, đổi lại báo nhầm bao nhiêu?
**Chiếu:** Hai hàng, hai cột. **AI riêng:** bỏ sót `138/535`, báo nhầm `61/341`. **Fusion có AI:** bỏ sót `18/535`, báo nhầm `265/341`. Dùng cùng một màu cho cùng một loại lỗi ở cả hai hàng.

**Nói:** “Với đúng 535 ảnh sửa và 341 ảnh thật này, fusion bỏ sót ít hơn 120 ảnh nhưng cảnh báo nhầm thêm 204 ảnh thật ở ngưỡng đã khóa của từng phương pháp. Nếu nhân viên phải kiểm từng cảnh báo thì cái giá ấy rất cụ thể. AI riêng đạt AUC 0,860, cao hơn 0,659 của fusion có AI. Hai câu ‘AI giúp fusion’ và ‘AI riêng tốt hơn fusion trên AutoSplice’ không hề mâu thuẫn.”

### 21 · 24:00–25:30 · Sau resize hoặc làm mờ, kết luận còn đứng vững không?
**Chiếu:** [Hình thay đổi AUC](robustness-delta.svg). Khoanh **AutoSplice × resize: −0,108** và **CocoGlide × blur: −0,036**. Giải thích đây là chênh lệch điểm AUC, không phải tỷ lệ ảnh sai.

**Nói:** “Cùng ảnh AutoSplice, fusion có AI từ AUC 0,659 xuống 0,551 sau thu nhỏ rồi phóng lại. Trên CocoGlide, làm mờ đưa AUC về 0,504, gần xếp ngẫu nhiên. Không phải phép xử lý nào cũng làm giảm điểm trên mọi tập. Với đầu vào JPEG, các phép xử lý này còn lưu lại tệp nên không thể tách toàn bộ tác động cho riêng resize hay blur.”

### 22 · 25:30–27:00 · Trở lại bãi xe: ta có thể khẳng định điều gì?
**Chiếu:** Hình B ở slide 1 và hai dòng: **“Có dấu để kiểm tra thêm”** / **“Chưa đủ bằng chứng để kết luận”**. Cuối slide để liên kết [báo cáo và phụ lục số liệu](RESULTS.md). Giữ nguyên slide khi hỏi đáp.

**Nói:** “Ta không thể chỉ từ một tệp mà khẳng định chiếc xe từng ở đó. Ta có thể chỉ ra dấu nén, dấu sao chép hoặc vùng có tín hiệu lạ để người giám định kiểm tra tiếp. Trong phép thử của nhóm, **thêm AI giúp fusion xếp ảnh sửa cao hơn ảnh thật trên cả bốn tập gốc; không có phương án thắng mọi tập và mọi chỉ số**. Đây là kết quả cấp ảnh. Epoch 9 từng được chọn sau khi xem CocoGlide; CASIA và CoMoFoD cũng đã được xem trong công việc trước. Không gọi những kết quả đó là kiểm chứng hoàn toàn độc lập.”

**27:00–30:00 — Hỏi đáp, không mở slide mới.** Nếu bị hỏi “Vì sao không chỉ dùng AI?”, quay lại slide 19–20: AI riêng mạnh trên AutoSplice; ở CoMoFoD, copy–move riêng có F1 **0,762** so với **0,568** của AI. Nếu bị hỏi “JPEG không chấm PNG nghĩa là ảnh thật?”, quay lại slide 8 và 16: không có bằng chứng của phương pháp này, không phải điểm 0.

**Khi tập nói:** nếu đến slide 17 sau phút 18:15, bỏ phần đọc số chi tiết ở slide 19, không cắt ca đánh đổi ở slide 20 hay giới hạn ở slide 22. Dùng hình tự vẽ cho ví dụ bãi xe; không trình bày chúng như ảnh benchmark. [JPEG](../jpeg_struct.md) · [Copy–move và nhiễu](../copymove_noise.md) · [AI hai nhánh](../ai_deep.md).
