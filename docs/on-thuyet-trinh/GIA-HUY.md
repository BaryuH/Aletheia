# Gia Huy · Dẫn câu chuyện, nối ba nhánh và bảo vệ kết quả

[Lịch cả nhóm](README.md) · [Slide](../../slides/aletheia.pdf) · [Ôn cả ba nhánh](#hiểu-sâu-để-trả-lời) · [15 câu phản biện](#thầy-hỏi-em-đáp)

**Lượt 1: 00:00–03:00. Lượt 2: 13:45–27:00, gồm 5 phút demo.** Nhớ bốn câu: *Mình đang cầm tệp nào? Nó để lại dấu gì? Gộp các dấu đó có giúp không? Nếu báo sai, ai chịu chi phí?*

## Nói trên lớp

### Slide 1 · 00:00–00:45 · Chiếc xe đỏ đã đi đâu?

*Chỉ xe ở ảnh A, sau đó che A bằng tay và để khán giả nhìn B vài giây.*

> Thưa thầy và các bạn, giả sử mình đang xử lý một hồ sơ bảo hiểm. Có người nói lúc xảy ra sự việc, ở đây có một chiếc xe đỏ. Nhưng bức ảnh họ gửi tới lại là bức bên phải: chỗ đỗ trống trơn.
>
> Nếu chỉ được cầm bức bên phải, mình có cách nào biết chiếc xe chưa từng ở đó, hay có người vừa xóa nó đi? Hôm nay nhóm em sẽ thử trả lời, và có một phần của câu hỏi này mà máy không trả lời được.

### Slide 2 · 00:45–01:35 · Cùng một chỗ trống, ba cách tạo ra

*Đi từ trái qua phải. Mỗi cách đều quay về đúng ô đỗ lúc nãy.*

> Nếu muốn che chiếc xe, em có thể lấy một mảng đường từ bức ảnh khác, cắt ra rồi dán vào đây. Đó là ghép ảnh.
>
> Cách thứ hai, em không cần bức ảnh khác. Em lấy ngay phần đường ở ô bên cạnh, chép sang ô có xe. Cách này gọi là sao chép trong ảnh.
>
> Cách thứ ba, em khoanh chiếc xe rồi nhờ AI vẽ tiếp mặt đường. Nhìn bằng mắt thì cả ba đều có thể ra một ô trống. Nhưng một cách có thể để lại dấu nén khác, một cách để lại hai mảng giống nhau, còn cách cuối có thể chẳng có mảng nào để tìm bản sao.

### Slide 3 · 01:35–02:15 · Giám định ảnh số là gì?

*Lần theo đường từ cảm biến đến tệp được lưu. Ngừng một nhịp ở chữ “chú thích”.*

> Hồi viết bút chì, dù đã tẩy sạch chữ, nghiêng tờ giấy vẫn có thể thấy vết hằn. Ảnh số cũng có những dấu vết như vậy, từ lúc máy thu ánh sáng, xử lý màu cho đến lúc lưu ảnh.
>
> Giám định ảnh số, hay image forensics, là lần theo các dấu vết ấy để tìm điều bất thường. Giả sử bức ảnh hoàn toàn nguyên vẹn, nhưng người gửi ghi sai ngày xảy ra sự việc. Ba bộ dò của nhóm em không xác minh được câu chuyện đó.

### Slide 4 · 02:15–03:00 · Xem ảnh nào, nhìn chỗ nào?

*Chỉ chấm trên thước bên trái rồi vùng màu bên phải. Mời Khánh Vi lên trước khi chuyển slide.*

> Nếu có cả nghìn hồ sơ, câu hỏi đầu tiên là em nên mở ảnh nào trước. Bên trái là điểm để xếp thứ tự ấy. Điểm không phẩy tám không có nghĩa là tám mươi phần trăm chắc chắn ảnh giả.
>
> Khi đã mở một ảnh, em lại muốn biết nên phóng to chỗ nào. Bên phải là bản đồ giúp mình tìm chỗ để xem. Từng bộ dò có thể đưa ra bản đồ riêng, còn phép gộp cuối của nhóm chỉ cho một điểm chung.
>
> Bây giờ em mời Khánh Vi thử tìm dấu vết đầu tiên, ngay trong cách bức ảnh được lưu.

### Slide 16 · 13:45–14:45 · Vì sao AI phát hiện được mà cả hệ thống bỏ sót?

*Nhận lời từ Hưng Hoàng. Chỉ lần lượt ba số, mẫu số 3 và vạch 0,488. Không đọc hết chữ số sau dấu phẩy.*

> Cảm ơn Hoàng. Bây giờ em có ba điểm cho cùng một bức ảnh. Đây là một ảnh đã sửa, có đáp án để đối chiếu. AI cho khoảng không phẩy chín, trên ngưỡng riêng của nó. Nếu chỉ dùng AI thì mình bắt được ảnh này.
>
> Nhưng nhìn vào số ở giữa: bộ dò sao chép có chạy, và trả về điểm gần bằng không. Nhóm em cộng ba điểm rồi chia ba, ra khoảng không phẩy bốn tám sáu. Vạch cảnh báo của phép gộp là không phẩy bốn tám tám. Thiếu một chút thôi, nhưng theo đúng quy tắc đã chốt thì đây là một ca bỏ sót.
>
> Nếu máy không bật cảnh báo, trên ảnh có còn vùng nào đáng xem không? Em mở chính ca này trên web, sau khi quay lại bãi xe lúc đầu.

### Demo · 14:45–19:45 · Ba lần mở ảnh, ba điều cần thấy

*Xem [đường bấm theo giao diện](README.md#tổng-duyệt-demo-trước-khi-vào-lớp). Mỗi lần chỉ đưa một tệp vào phân tích. Đừng gọi ảnh đầu vào của ca đã sửa là ảnh thật. Đọc số từ màn hình; nếu thiếu AI, dùng phương án dự phòng thay vì đọc điểm như thể vừa chạy.*

**14:45–15:45 · Bãi xe.** *Chỉ ô đỗ bên trái và ô có xe. Cho lớp nhìn hai bản, phân tích bản đã chép nền, mở điểm tổng hợp.*

> Đây là ảnh minh họa nhóm tự tạo để biết chắc mình đã động vào đâu. Em lấy chính nền của ô bên trái, chép sang chỗ xe đỏ. Hai bản đặt cạnh nhau là để cả lớp thấy thao tác vừa rồi. Lúc chấm, máy chỉ nhận bản đã sửa, không được lấy hai ảnh trừ nhau.
>
> Đây là điểm chung và đây là ngưỡng tham chiếu. Muốn giải thích vì sao cần xem lại, em phải mở bằng chứng của từng bộ dò. Riêng con số này không nói được chỗ nào có xe.

**15:45–17:45 · Hổ giữa cây lá, A1.** *Mở `54541_1.jpg`. Cho người xem tự chỉ vùng đáng ngờ trước. Tắt rồi bật lớp vùng AI, dừng ở ranh giới màu hồng. Trở về điểm tổng hợp và đối chiếu slide 16.*

> Bây giờ là một ảnh trong tập đánh giá, không phải hình minh họa. Nếu chưa xem kết quả, thầy và các bạn sẽ phóng to chỗ nào trước?
>
> Khi em bật lớp này, vùng hồng là nơi điểm tại từng vị trí đạt vạch đã đặt cho AI. Tắt đi thì mình xem được chi tiết ảnh bên dưới. Con số diện tích trên màn hình trả lời “máy tô bao nhiêu”, còn muốn biết “máy tô đúng bao nhiêu” phải có vùng đáp án để đối chiếu.
>
> Em quay lại điểm tổng hợp. Đây đúng là ảnh bị bỏ sót ở slide vừa rồi. Ta vẫn thấy vùng hồng vì có ba việc riêng: chọn từng điểm ảnh để tô, chấm cả bức ảnh bằng AI, rồi gộp điểm AI với hai bộ dò còn lại. Ba việc này không dùng chung một vạch. Nếu chỉ hiện một chữ “thật” ở đây, người xem sẽ mất luôn manh mối mà AI vừa chỉ ra.

**17:45–19:00 · Sân lát gạch, CoMoFoD 002.** *Mở `002_F.png`, xem bản đồ sao chép rồi đổi sang vùng AI. Chỉ dòng JPEG không có điểm.*

> Với bức này, mình thử đi tìm phần lặp. Màu cam thể hiện chỗ bộ dò sao chép và nhiễu phản hồi mạnh. Sân lát gạch vốn đã có những viên giống nhau, nên sáng lên chưa đủ để kết tội. Khi em chuyển sang màu hồng, đó là dự đoán của một mô hình khác. Hai màu không phải hai mức chắc chắn trên cùng một thước.
>
> Còn một thay đổi nữa: ảnh này là PNG, nên bộ đọc JPEG không có dữ liệu nén JPEG để đọc. Nếu hai bộ dò còn lại có điểm, lần này mình chỉ chia hai. Khác hẳn số gần bằng không của ảnh hổ.

**19:00–19:45 · Giữ bằng chứng.** *Tải mặt nạ PNG và báo cáo JSON. Chuyển lại slide 17; không mở trình soạn thảo giữa buổi.*

> Tệp đen trắng lưu những chỗ AI đề nghị kiểm tra, còn báo cáo lưu điểm và ngưỡng để người sau xem lại quyết định. Web dùng ngưỡng tham chiếu từ AutoSplice, kể cả khi em vừa đưa một ảnh ở bộ khác vào. Vì thế em chỉ dùng nó để giải thích cách làm.
>
> Vài tấm em chọn để kể chuyện không nói được hệ thống sai thường xuyên đến đâu. Muốn biết điều đó, mình phải chấm cả những ảnh mà nhóm không chọn để đem lên đây.

### Slide 17 · 19:45–20:50 · So thế nào cho công bằng?

*Chỉ bốn số lượng một lần, rồi lấy ngón tay làm một ảnh tách thành bảy nhánh.*

> Nhóm em có chín nghìn tám trăm hai mươi mốt ảnh test trên bốn bộ. Với mỗi ảnh, nhóm giữ một bản không đụng gì và tạo sáu bản từ chính tệp ban đầu: nén JPEG, thu nhỏ rồi phóng lại, mô phỏng chụp màn hình, thêm nhiễu, làm mờ và chỉnh màu. Không phải làm mờ xong mới thêm nhiễu. Cũng không có ai cầm điện thoại chụp màn hình trong phép thử này.
>
> Cùng một bản được chấm bằng từng bộ dò, rồi gộp không AI và có AI. Ngưỡng của mỗi cấu hình được chốt trước khi chấm test và giữ nguyên sau biến đổi. Nhân lên là hơn sáu mươi tám nghìn lượt, nhưng một tấm có bảy phiên bản vẫn chỉ là một cảnh trong so sánh đó.

### Slide 18 · 20:50–22:05 · Xếp hàng đúng vẫn có thể bỏ sót

*Chỉ đúng ba chấm trên hình. Nhờ lớp đếm có mấy chấm “sửa” qua vạch. Dùng tay dời vạch vào khoảng giữa chấm thứ nhất và thứ hai.*

> Nhìn từ trái qua phải, em có một ảnh thật rồi hai ảnh sửa. Nếu chọn một ảnh sửa bất kỳ ở đây, điểm của nó đều cao hơn ảnh thật. Thứ tự như vậy là hoàn hảo trên ví dụ ba chấm này. AUC đo chính việc xếp thứ tự đó trên rất nhiều cặp ảnh.
>
> Thế mà với vạch đang vẽ, máy chỉ báo một trong hai ảnh sửa. Trong các lần báo, có bao nhiêu lần báo đúng? Ở đây là một trên một. Trong số ảnh thật sự bị sửa, mình bắt được bao nhiêu? Chỉ một trên hai. F1 gộp hai tỷ lệ này, nên ví dụ này chỉ đạt khoảng hai phần ba.
>
> Giờ em dời tay sang trái một chút. Cả hai ảnh sửa đều qua vạch, ảnh thật vẫn ở ngoài. F1 tăng, nhưng em có đổi chỗ chấm nào đâu. Đó là lý do nhóm em phải báo cả hai chỉ số.

### Slide 19 · 22:05–23:15 · So đúng hai hàng trước khi kết luận

*Khoanh hai hàng cuối bằng tay. Chỉ cột CoMoFoD, rồi mới ngước lên hàng AI riêng ở cột AutoSplice.*

> Mỗi ô có hai số. Trước hết mình chỉ nhìn số đầu và chỉ nhìn hai hàng cuối: chưa thêm AI, rồi thêm AI. Ở cả bốn cột, số đầu đều tăng trên các tệp chưa biến đổi. Nghĩa là trong lần đo này, thêm AI giúp xếp hạng tốt hơn so với cách gộp cũ.
>
> Nhưng nhìn sang số thứ hai ở CoMoFoD: F1 lại giảm từ không phẩy bảy sáu hai xuống không phẩy bảy bốn một. Mức tăng AUC ở đây cũng chưa đủ chắc để nói lần khác nó vẫn sẽ tăng.
>
> Còn nếu hỏi có nên gộp hay cứ dùng AI riêng, mình phải đổi hàng so sánh. Trên AutoSplice, AI riêng xếp hạng tốt hơn hẳn. Vậy nhân viên kiểm tra hồ sơ sẽ thấy khác nhau thế nào?

### Slide 20 · 23:15–24:40 · Một người phải mở thêm bao nhiêu hồ sơ?

*Che bảng bên phải nếu cần. Đọc theo cột bỏ sót trước, rồi cột báo nhầm. Để lớp chọn ưu tiên trước khi nói chi phí.*

> Trong bộ này có năm trăm ba mươi lăm ảnh đã sửa. AI đứng riêng bỏ sót một trăm ba mươi tám ảnh. Khi gộp, con số còn mười tám. Tức là tổng số bỏ sót giảm một trăm hai mươi. Nếu mình sợ nhất là lọt mất một ca, nghe rất hấp dẫn.
>
> Nhưng đây mới là nửa câu chuyện. Trong ba trăm bốn mươi mốt ảnh thật, AI riêng báo nhầm sáu mươi mốt, còn bản gộp báo nhầm đến hai trăm sáu mươi lăm. Thêm hai trăm lẻ bốn lần báo nhầm.
>
> Nếu mọi cảnh báo đều cần một người mở hồ sơ, hàng chờ đi từ bốn trăm năm mươi tám lên bảy trăm tám mươi hai. Đội kiểm tra có xử lý nổi không? Câu trả lời phụ thuộc vào cái giá của một lần bỏ sót so với một lần báo nhầm. Đây là so sánh tại hai ngưỡng đã khóa, chưa phải so ở cùng một lượng công việc.

### Slide 21 · 24:40–25:55 · Gửi ảnh qua một bước xử lý nữa

*Chỉ tiêu đề ΔAUC, lần theo hàng resize đến AutoSplice rồi hàng làm mờ đến CocoGlide. Không đọc hết bảng.*

> Bảng này cho biết xếp hạng đổi bao nhiêu so với trước, trên cùng những ảnh có điểm ở cả hai lần. Số âm là xếp hạng kém đi, không phải phần trăm ảnh bị đoán sai.
>
> Nhìn AutoSplice: chỉ riêng điều kiện thu nhỏ rồi phóng lại, AUC của bản gộp có AI đi từ khoảng không phẩy sáu sáu xuống không phẩy năm năm. Ở CocoGlide, sau làm mờ, AUC còn không phẩy năm không bốn, gần mức xếp ngẫu nhiên.
>
> Làm mờ có thể xóa chi tiết nhỏ mà bộ dò dùng, nhưng bảng này chưa chứng minh cơ chế ấy. Với ảnh JPEG, khi lưu kết quả của một thao tác như thu nhỏ, nhóm em còn phải nén lại. Mình đang đo cả quy trình đó, chứ chưa tách được tác động của từng bước.

### Slide 22 · 25:55–27:00 · Trả lời người gửi hồ sơ

*Trở lại đúng ô trống trên ảnh B. Dừng ở kết luận, không chuyển sang màn hình đen khi mời hỏi.*

> Trở lại trường hợp đầu giờ: nếu em chỉ có ảnh B, em không thể xác nhận chiếc xe đỏ từng ở đó. Em có thể nói tệp nào đáng kiểm tra hơn, vùng nào một bộ dò thấy bất thường, rồi đề nghị lấy tệp ban đầu hoặc đối chiếu thêm camera khác.
>
> Trên bốn bộ ảnh chưa biến đổi, thêm AI giúp bản gộp xếp hạng tốt hơn bản gộp không AI. Nhưng không có phương pháp nào thắng ở mọi bộ và mọi chỉ số. Nhóm em cũng đã xem CASIA và CoMoFoD trước đây, và từng dùng kết quả CocoGlide khi chọn phiên bản AI đang trình bày. Vì vậy chúng em không gọi đây là kiểm chứng hoàn toàn độc lập.
>
> Em cảm ơn thầy và các bạn. Nhóm em xin nhận câu hỏi.

## Hiểu sâu để trả lời

### Vẽ lại hệ thống trên bảng trong 30 giây

```text
Một tệp ─┬─ byte JPEG + độ sáng → ELA, Ghost, DQ ───────────→ J hoặc thiếu
         ├─ điểm ảnh màu → tìm bản sao + kiểm tra nhiễu ───→ C hoặc thiếu
         └─ điểm ảnh màu → RGB và SRM → bản đồ AI → top 1% → A hoặc thiếu

Không AI: trung bình các số có trong (J, C)
Có AI:    trung bình các số có trong (J, C, A)
Không số nào: không kết luận. Có điểm: so với ngưỡng của cấu hình tương ứng.
```

Mỗi bộ dò nhận cùng tệp, **không nhận nhãn, mặt nạ chuẩn hay ảnh trước sửa để so**. Trong benchmark, `sample_id` ghép kết quả; nhãn chỉ dùng khi chọn ngưỡng trên validation và đo trên test. Có thể trả cả bản đồ và điểm, nhưng `fusion` chỉ nhận phần điểm. Đừng vẽ mũi tên từ bản đồ JPEG sang đầu vào AI.

### Nhánh 1 · Nói thay Khánh Vi nếu thầy gọi bất ngờ

**Câu nói nhanh:** “Em thử xem một vùng có phản ứng với việc lưu lại khác phần còn lại không. Nếu có, em xem kỹ vùng ấy; chưa thể kết luận nó được dán từ nơi khác.”

- **Đọc gì?** Byte tệp cho biết có cấu trúc JPEG không, bảng lượng tử DQT của lần lưu cuối và thông tin khung. EXIF là ngữ cảnh, không phải phiếu bầu. Trên kênh độ sáng, biến đổi cosin rời rạc (DCT) diễn tả mỗi ô 8×8 bằng mức nền và các kiểu biến thiên. Phép chia theo từng bước lượng tử rồi làm tròn mới làm mất chi tiết.
- **Ba phép thử:** ELA mô phỏng nén lại ở chất lượng 90, đo chênh lệch tuyệt đối. Ghost thử nhiều mức thấp hơn mức lưu cuối ước lượng, chuẩn hóa đường sai số từng khối rồi tìm mức mà khối khớp tốt bất thường so với khối điển hình. Hình hai đáy giúp hình dung, mã không chỉ trừ hai vị trí đáy. DQ tìm các nấc thưa/dày lặp định kỳ trong thống kê hệ số DCT rồi xét khối nào lệch quy luật đó.
- **Tính tay:** với lưới thẳng hàng và bỏ qua sai số, bước 10 đưa hệ số 18 về 20; lưu tiếp ở bước 5 được chỉ số 4. Các giá trị 0, 10, 20, 30 đi vào 0, 2, 4, 6. Phải thấy quy luật trên nhiều khối; riêng số 4 không chứng minh nén hai lần.
- **Đầu ra:** lấy trung bình các điểm phương pháp có bằng chứng. PNG không có luồng JPEG nên thiếu `J`. JPEG có thể cho điểm cao vì vạch sơn sắc nét. Trong [thử riêng trên CASIA](../jpeg_struct.md), **5.332/5.950 ảnh thật** cũng có dấu nén hai lần. Điểm của cả nhánh JPEG trên slide 19 không phải điểm DQ riêng.

### Nhánh 2 · Nói thay Thành Huy

**Câu nói nhanh:** “Chép cả mảng thì không chỉ hai vết nứt giống nhau. Những viên sỏi quanh chúng cũng phải khớp theo cùng một quy luật hình học.”

| Tín hiệu | Hiểu bằng bãi xe | Điều kiện làm khó |
|---|---|---|
| Block-DCT | Trượt ô 8×8 bước 2, lấy 16 hệ số đầu theo đường zigzag để gom mảnh gần giống. Nhiều cặp cùng dịch 40 px sang phải đáng xét hơn một cặp. Kiểm tra lại tương quan và sai khác màu. | Gạch thật lặp; xoay làm thay đổi mô tả. Không cần tệp JPEG để tính DCT trên pixel. |
| PatchMatch | Tìm gần đúng trên lưới. Dùng độ lớn mô-men Zernike và màu mô tả mảnh; thử gợi ý từ hàng xóm lẫn tìm kiếm ngẫu nhiên. Kiểm tra xem các vị trí khớp quanh nhau có theo cùng phép biến đổi cục bộ không. | Mảng quá nhỏ hoặc đổi tỷ lệ mạnh. Cả đám cùng khớp vào một chấm là nghiệm suy biến, phải loại. |
| SIFT + RANSAC | Tìm điểm mốc ở nhiều tỷ lệ, mô tả theo hướng chính, ghép các mốc trong ảnh. RANSAC thử phép biến đổi, giữ các cặp đồng thuận, tinh chỉnh affine rồi chồng ảnh kiểm tra tương quan vùng. | Đường phẳng thiếu mốc. Khớp được hai vùng chưa xác định được bên nào là nguồn. |
| DWT và CFA | DWT tách dao động nhỏ theo cả hai chiều, kiểm tra độ hạt lệch cao **hoặc** thấp. CFA so sai số ước lượng màu lục giữa hai nhóm ô xen kẽ trên lưới Bayer. | Cỏ và trời thật cũng khác độ hạt. Mất nhịp màu trên toàn ảnh thì riêng CFA từ chối chấm. |

**Gộp bên trong nhánh:** lấy điểm lớn nhất trong ba bộ dò sao chép; lấy trung bình các phép đo nhiễu hợp lệ. Có cả hai nhóm thì `C = 0,95 × sao chép + 0,05 × nhiễu`. Chỉ có một nhóm thì dùng nguyên nhóm đó. Ví dụ ba điểm sao chép 0,2; 0,8; 0,4, DWT 0,6, CFA thiếu: `C = 0,95 × 0,8 + 0,05 × 0,6 = 0,79`. Đây **không** phải trọng số của fusion bên ngoài. Xem [sổ tay Thành Huy](THANH-HUY.md).

### Nhánh 3 · Nói thay Hưng Hoàng

**Câu nói nhanh:** “Một nhánh học từ ảnh màu. Một nhánh nhìn phần còn lại sau khi các vùng đều màu bị triệt bớt. Mạng học cách đọc cả hai để khoanh vùng, kể cả khi không có mảnh nào được sao chép.”

1. **Đầu vào:** đưa ảnh về 256×256, chuẩn hóa RGB về 0–1. Nhánh SRM lấy trung bình ba kênh, dùng ba bộ lọc 5×5 cố định có tổng hệ số bằng 0. Trên một vùng hằng, đáp ứng bằng 0; cạnh thật cũng có thể đáp ứng mạnh. Đây là lọc không gian, không phải lấy phổ FFT làm đầu vào.
2. **Kiến trúc:** hai bộ mã hóa học riêng. Mỗi bên có 12 kênh ở 256×256 và 24 kênh ở 128×128. Ghép theo chiều kênh thành 24 và 48. Mức sâu đi qua khối nối ở 64×64; một bộ giải mã dùng cả đường truyền tắt để khôi phục vị trí. Đầu ra một kênh, qua sigmoid thành **một bản đồ**. Ghép đặc trưng trong mạng khác trung bình ba điểm sau mạng.
3. **Khi học:** dùng 4.123 ảnh train AutoSplice. BCE phạt sai từng vị trí, Dice bổ sung độ chồng khít cho ảnh có vùng sửa. Dữ liệu validation dùng đánh giá mô hình và chọn ngưỡng; khi suy luận không cần mặt nạ. Việc chọn **e009 để bàn giao** sau khi xem CocoGlide là một quyết định khác với chọn ngưỡng trong checkpoint.
4. **Khi chấm:** lấy trung bình `ceil(65.536 / 100) = 656` điểm lớn nhất **trước** khi đưa bản đồ về cỡ ảnh đầu vào. Bản đồ được nội suy về cỡ ảnh để tô vùng. Với e009, ngưỡng pixel **0,5**; ngưỡng AI cấp ảnh **0,887677**; ngưỡng fusion có AI tham chiếu AutoSplice **0,488436**. Không tráo ba số này.

**Bài tính chống nhầm:** dự đoán tô 30 ô, đáp án tô 20 ô, trùng 10 ô. Phần hợp có `30 + 20 − 10 = 40` ô, nên IoU là `10/40 = 0,25`. Nếu không có mặt nạ chuẩn thì chỉ tính được số ô đã tô. [Sổ tay Hưng Hoàng](HUNG-HOANG.md) giải thích lựa chọn epoch và thí nghiệm định vị riêng.

### Bảng giữ cạnh máy khi thầy hỏi số liệu

**Không đọc nguyên bảng.** Mỗi ô kết quả là **AUC / F1 cấp ảnh** của e009 hoặc đối chứng không dùng AI, trên cùng ảnh chưa biến đổi. Cột ngưỡng theo thứ tự không AI → có AI, đã làm tròn sáu chữ số; quyết định dùng số đầy đủ.

| Bộ test | Số ảnh | Ngưỡng fusion | Fusion không AI | Fusion có AI | AI riêng |
|---|---:|---:|---:|---:|---:|
| CASIA | 7.601 | 0,541240 → 0,651269 | 0,532 / 0,329 | 0,594 / 0,330 | 0,616 / 0,368 |
| AutoSplice | 876 | 0,245562 → 0,488436 | 0,542 / 0,758 | 0,659 / 0,785 | 0,860 / 0,800 |
| CoMoFoD | 320 | 0,415886 → 0,487551 | 0,684 / 0,762 | 0,709 / 0,741 | 0,493 / 0,568 |
| CocoGlide | 1.024 | 0,245562 → 0,488436 | 0,516 / 0,514 | 0,539 / 0,544 | 0,586 / 0,550 |

- **Vì sao bốn bộ?** CASIA JPEG có cả ảnh ghép và sao chép; CoMoFoD dùng các cặp gốc/sao chép; AutoSplice là miền học của mạng; CocoGlide kiểm tra việc chuyển sang ảnh điền vùng bằng GLIDE. Chia theo `source_group`: ảnh nguồn và các bản sửa liên quan đã biết đi cùng tập. Ví dụ 876 tệp AutoSplice test chỉ đến từ 341 nhóm. Tổng cộng `7.601 + 876 + 320 + 1.024 = 9.821` ID, nhân bảy là **68.747 lượt**, không nhân thêm năm phương pháp để đếm số ảnh.
- **Validation** dùng để chọn; **test** dùng để đo. Fusion tối đa F1 trên validation nguyên bản của từng bộ có validation (1.900 / 895 / 80 ảnh theo ba hàng đầu); nếu hòa lấy ngưỡng cao hơn. CocoGlide không có validation riêng. AI đơn giữ ngưỡng trong checkpoint, chọn theo balanced accuracy trên AutoSplice validation, không tìm lại theo F1 từng bộ.
- **AUC:** với mỗi cặp gồm một ảnh sửa và một ảnh thật, tính 1 nếu ảnh sửa xếp cao hơn, ½ nếu hòa, 0 nếu thấp hơn rồi lấy trung bình. Chỉ một lớp thì không xác định. **F1 = 2TP / (2TP + FP + FN)**. TP là bắt đúng ảnh sửa, FP là báo nhầm ảnh thật, FN là bỏ sót ảnh sửa. **Độ phủ** là số có điểm trên tổng số; không tính ảnh thiếu điểm thành dự đoán đúng.
- **Hai phép so khác nhau:** slide 19 hỏi *thêm AI vào trung bình có ích không*; slide 20 hỏi *dùng trung bình có AI thay cho AI riêng thì đổi loại lỗi nào*. Ở AutoSplice, cả hai nhận định “thêm AI có ích” và “AI riêng xếp tốt hơn” cùng đúng.

## Thầy hỏi, em đáp

### 01 · Vừa · Tôi chỉ đưa em ảnh B. Không có ảnh gốc thì cơ sở nào để em bảo chiếc xe bị xóa?

**Em:** Em không có cơ sở để khẳng định từng có xe. Em có thể so một vùng với các vùng khác ngay trong tệp, hoặc dùng quy luật mạng đã học từ trước để tìm dấu bất thường. Hai hình A và B trên slide giúp lớp hiểu tình huống. Muốn xác nhận chiếc xe phải có chứng cứ khác, chẳng hạn camera thứ hai.

### 02 · Vừa · Tôi mở một JPEG rồi lưu các điểm ảnh ấy thành PNG. Nhìn y hệt nhau, sao máy em có thể đổi quyết định?

**Em:** Nếu các giá trị RGB giống hệt nhau thì bộ dò sao chép và AI vẫn nhận cùng dữ liệu, nhưng lần này không có luồng JPEG để Vi đọc. Ví dụ hai điểm kia là 0,6 và 0,4, còn JPEG trước đó cho 0,2. Trung bình từ 0,4 khi chia ba thành 0,5 khi chia hai, đủ đổi phía so với ngưỡng tham chiếu 0,488. Đây là ví dụ tính tay. Lưu sang PNG không khôi phục chi tiết đã mất khi nén JPEG.

### 03 · Vừa · Nếu ảnh đã bị ứng dụng nhắn tin nén lại hai lần, em có báo khách hàng gian lận không?

**Em:** Không ạ. Lưu lại cả tệp có thể tạo dấu nén hai lần dù cảnh không đổi. Em tìm vùng khác quy luật chung và kiểm tra thêm cạnh, kết cấu hay cách xử lý tệp. Ở thử nghiệm JPEG trên CASIA, ngay cả 5.332 trong 5.950 ảnh thật cũng có dấu nén hai lần.

### 04 · Vừa · Cả ba bản đồ cùng sáng ở một góc. Em ghi vào biên bản đây là vùng do AI tạo được chưa?

**Em:** Chưa ạ. Vạch sơn sắc nét lặp đều có thể làm nổi sai khác nén, tạo cặp mảnh giống nhau và khiến bộ lọc phần dư phản ứng. Các dấu đó có thể cùng xuất phát từ một chi tiết thật. Mạng được học để khoanh vùng nghi sửa, không xác định công cụ gây ra nó. Em ghi vùng cần đối chiếu và từng dấu quan sát được, không gọi đó là ba chứng cứ độc lập.

### 05 · Vừa · Em đã gộp RGB với SRM rồi, sao lại còn gộp lần nữa? Có tính AI hai lần không?

**Em:** Không. Lần đầu là ghép các đặc trưng theo kênh ở hai độ phân giải để một bộ giải mã tạo một bản đồ. Từ đó chỉ rút ra một điểm AI. Lần sau mới lấy điểm AI ấy cùng điểm JPEG và điểm sao chép–nhiễu. Không có ba phiếu RGB, SRM và RGB+SRM.

### 06 · Khá · Trên ảnh hổ, nếu từng bộ dò đều báo sửa thì tại sao em vẫn dám ghi fusion bỏ sót?

**Em:** Vì đây là trung bình điểm, không phải bỏ phiếu. Ở A1, JPEG 0,552134 vượt 0,461531; sao chép 0,000039 vẫn đạt ngưỡng riêng bằng 0; AI 0,905433 vượt 0,887677. Nhưng trung bình là 0,485869, thấp hơn ngưỡng fusion 0,488436. Ba quyết định riêng không đi vào phép tính đó. Ngưỡng 0 của sao chép còn cho thấy kết luận riêng trên tập này rất dễ gây hiểu nhầm.

### 07 · Khá · Bỏ số gần 0 của A1 đi thì được kết quả đúng. Tại sao không bỏ? Khi nào thực sự phải chia hai?

**Em:** Vì bộ dò vừa đưa ra bằng chứng yếu chứ không từ chối chấm. Bỏ đi chỉ vì nó làm sai ca đã biết nhãn là sửa quy tắc sau khi xem đáp án. Trên ảnh mèo C2 là PNG, JPEG thực sự thiếu; sao chép cho đúng 0, AI cho 0,900050. Khi đó trung bình là 0,450025. Bỏ cả số 0 sẽ biến nó thành 0,900050, một phép tính khác hẳn. Nếu tất cả đều thiếu thì không trả phán đoán.

### 08 · Khá · Ảnh hổ sát ngưỡng đến thế, nếu tôi hạ vạch tô màu hồng để AI khoanh rộng hơn thì fusion có bắt được không?

**Em:** Không, nếu chỉ đổi ngưỡng tô vùng. Điểm AI đã lấy từ 656 vị trí cao nhất trên lưới 256×256 trước khi đưa bản đồ về cỡ ảnh và trước khi cắt ngưỡng pixel. Hạ vạch tô có thể tăng diện tích mặt nạ nhưng không đổi điểm AI đưa vào fusion. Muốn đổi quyết định bằng cách hạ ngưỡng fusion lại là thay quy tắc đánh giá sau khi biết đáp án.

### 09 · Khá · Trên CoMoFoD, AI riêng có AUC chỉ 0,493. Một bộ dò gần ngẫu nhiên làm sao giúp AUC tăng được?

**Em:** AUC riêng không cho biết hai bộ dò sai trên cùng cặp ảnh hay khác cặp. Ví dụ có một ảnh sửa và hai ảnh thật. Theo thứ tự ấy, bộ thứ nhất cho `0,6; 0,7; 0,1`, bộ thứ hai cho `0,5; 0,1; 0,65`. Mỗi bộ chỉ xếp đúng một trong hai cặp. Trung bình lại được `0,55; 0,40; 0,375`, xếp đúng cả hai. Ví dụ chứng minh điều này có thể xảy ra. Muốn biết ở CoMoFoD những cặp nào thật sự đảo thứ tự, phải đối chiếu từng điểm; bảng tổng hợp chưa cho biết.

### 10 · Khá · Trên CocoGlide, JPEG vắng nên fusion không AI chỉ còn sao chép. Cùng điểm, sao F1 một bên 0,667, một bên 0,514?

**Em:** Hai hàng cùng AUC 0,516 vì đúng là cùng thứ tự. Nhưng ngưỡng chuyển từ AutoSplice của bộ sao chép là 0, còn ngưỡng fusion không AI là 0,245562. Với quy tắc lớn hơn hoặc bằng, ngưỡng 0 báo sửa hết: 512 đúng, 512 báo nhầm. F1 vẫn là 2/3 dù không lọc được ảnh thật nào. Em phải đọc cả ngưỡng và số báo nhầm, không xếp hạng bằng mỗi F1.

### 11 · Khó · Sáu mươi tám nghìn lượt mà em còn không chắc AUC trên CoMoFoD tăng thật. Em đã tính độ tin cậy ra sao?

**Em:** Con số đó gộp bốn bộ và bảy phiên bản, không phải số quan sát độc lập cho một phép so. Ở CoMoFoD chưa biến đổi chỉ có 320 ảnh thuộc 46 nhóm nguồn. Nhóm em lấy mẫu lại theo nhóm 2.000 lần, mỗi lần dùng cùng các nhóm và số lần lặp cho hai cấu hình rồi trừ AUC. Chênh lệch khoảng +0,026 nhưng khoảng 95% từ −0,003 đến +0,054 chứa 0. Em chỉ báo mức tăng quan sát được.

**Nếu thầy vặn thêm:** Làm tròn từng AUC rồi trừ có thể lệch 0,001. Khoảng lấy từ các phân vị 2,5% và 97,5% của chênh lệch chưa làm tròn. Nó phản ánh bất định trên tập đang có, không chữa được việc từng xem test hay đảm bảo kết quả trên máy ảnh mới.

### 12 · Khó · Sau khi nén Q75, JPEG bỗng chấm được 320 ảnh CoMoFoD. Tôi ghi độ chính xác tăng từ 0 lên 50% được không?

**Em:** Không ạ. Trước đó là 0 trên 320 ảnh **có điểm**, nên accuracy chưa xác định, không phải 0%. Sau khi tạo JPEG thì 320 ảnh có điểm và accuracy là 50%. Với riêng bộ dò JPEG, giao hai tập có điểm là rỗng nên không có chênh lệch accuracy ghép cặp. Ngay cả fusion cũng cần nói rõ số bộ dò tham gia đã đổi.

**Nếu thầy vặn thêm:** Với đầu vào JPEG ở các điều kiện xử lý pixel, nhóm còn lưu Q95. Để tách riêng tác động làm mờ, em sẽ thêm đối chứng cũng giải mã và lưu Q95 nhưng không làm mờ, cùng ID và cùng bộ mã hóa. Đây là thí nghiệm đề xuất, không phải hàng có sẵn trong bảng.

### 13 · Khó · Em chọn epoch 9 sau khi xem CocoGlide, rồi lại đem CocoGlide ra chứng minh. Có phải đã dùng đáp án test không?

**Em:** Có sử dụng kết quả test trong quyết định chọn bộ trọng số bàn giao. Dù không cập nhật trọng số hay dò lại ngưỡng trên CocoGlide, lựa chọn đó vẫn làm mất tính độc lập khi đánh giá e009. Em gọi đây là kết quả hồi cứu. CASIA và CoMoFoD cũng từng được xem. Chia theo nguồn giúp tránh trộn các bản của cùng một ảnh, nhưng không xóa được lịch sử chọn mô hình.

**Nếu thầy vặn thêm:** e044 là mốc chọn theo validation AutoSplice. Trong [lượt đối chiếu e044](https://www.kaggle.com/code/baryuh/aletheia-e044-paired-benchmark), trên AutoSplice chưa biến đổi, AI riêng đạt AUC/F1 **0,928 / 0,884**, fusion **0,775 / 0,824**. Trên CoMoFoD, fusion e044 **0,661 / 0,673** thấp hơn e009. Mỗi mốc có ngưỡng riêng; đây là kết quả cấp ảnh, không phải phép đo IoU mới. Muốn kiểm chứng độc lập, khóa trước một cấu hình rồi dùng tập mới chưa từng tham gia lựa chọn.

### 14 · Khó · Một bộ dò có AUC dưới 0,5, thang điểm lại chưa hiệu chuẩn. Lấy trung bình ngang nhau có cơ sở gì? Sao không đảo điểm hoặc học trọng số?

**Em:** Em chọn trung bình làm mốc đối chứng đơn giản, có thể tính lại từng ca, chứ chưa chứng minh đó là quy tắc tối ưu. Cùng nằm trong khoảng 0 đến 1 không có nghĩa điểm của các bộ dò mang cùng độ tin cậy. Đảo chiều sau khi xem AUC test hay chọn bộ thắng riêng cho mỗi tập đều dùng đáp án để sửa hệ thống. Nếu phát triển tiếp, em sẽ học cách hiệu chuẩn và gộp trên dữ liệu phát triển tách theo nguồn, rồi đánh giá trên tập mới.

**Nếu thầy vặn thêm:** Nhóm có so trung bình với trung vị trên validation, dùng năm phần theo nhóm nguồn để chọn và kiểm tra ngưỡng ngoài phần đã dùng chọn. F1 ngoài phần chọn ngưỡng trên AutoSplice là 0,787 so với 0,766; CASIA 0,495 so với 0,492; CoMoFoD bằng nhau vì chỉ có hai điểm. Đây không phải huấn luyện lại mạng trong mỗi phần và cũng không loại trừ quy tắc khác tốt hơn.

### 15 · Khó · Tôi thuê em kiểm tra bảo hiểm. Một lần bỏ sót phải đắt gấp mấy lần một lần báo nhầm thì bản gộp đáng dùng hơn AI riêng?

**Em:** Nếu chỉ tính hai loại lỗi, giá mỗi lỗi cùng loại như nhau và giữ đúng 876 hồ sơ AutoSplice này, bản gộp giảm 120 lần bỏ sót nhưng thêm 204 lần báo nhầm. Muốn tổng chi phí thấp hơn phải có `120 × giá bỏ sót > 204 × giá báo nhầm`. Vậy một lần bỏ sót phải đắt **hơn 1,7 lần** một lần báo nhầm. Bằng 1,7 thì hòa.

**Nếu thầy vặn thêm:** Phần chênh là số đếm ròng, không khẳng định 120 ảnh cụ thể đều được cứu mà không mất ảnh nào khác. Nếu mọi cảnh báo đều tốn giờ đọc, hàng chờ tăng từ `397 + 61 = 458` lên `517 + 265 = 782`, thêm 324 lượt chứ không chỉ 204. Khi triển khai em cần tỷ lệ ca thật ngoài thực tế, chi phí đọc và so hai hệ thống tại cùng giới hạn số hồ sơ được kiểm tra, không áp thẳng tỷ số 1,7.

## Đối chiếu

- Đường đi một tệp: [JPEG](../../src/aletheia/analyzers/jpeg_struct/analyzer.py) · [Sao chép và nhiễu](../../src/aletheia/analyzers/copymove_noise/analyzer.py) · [RGB+SRM và top 1%](../../src/aletheia/analyzers/ai_deep/model.py) · [Suy luận](../../src/aletheia/analyzers/ai_deep/analyzer.py) · [Fusion](../../src/aletheia/fusion/engine.py).
- Demo và số theo ảnh: [Hướng dẫn](../../app/README.md) · [A1, A2, C1, C2](../fusion-e009/CASES.md) · [Thí nghiệm AI theo epoch](../ai_deep.md).
- Bằng chứng thực nghiệm: [Split](../../data/README.md#frozen-benchmark-splits) · [Quy trình chấm](../../benchmarks/fusion_robustness.py) · [Cách tính chỉ số](../../src/aletheia/core/metrics.py) · [Ngưỡng](../fusion-e009/locks.json) · [Ảnh chưa biến đổi](../fusion-e009/baseline.csv) · [Ma trận nhầm lẫn](../fusion-e009/confusion.csv) · [Khoảng 95%](../fusion-e009/baseline-paired-ci.csv) · [So trung vị](../fusion-e009/validation-sensitivity.csv) · [Độ bền](../fusion-e009/robustness.csv) · [Định nghĩa sáu biến đổi](../robustness-profiles.md).
