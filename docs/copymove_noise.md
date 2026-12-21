# copymove_noise: tài liệu bản chất thuật toán, bản đồ code và quy trình thực nghiệm CoMoFoD

Câu hỏi module này trả lời: **ảnh có hai vùng nội dung bị sao chép–dán từ chính nó không, và nhiễu cảm biến / dấu vết CFA có bất nhất cục bộ không?**

Toàn bộ 5 thuật toán trong `src/aletheia/analyzers/copymove_noise/` được viết **thuần NumPy từ đầu (scratch code)**, không phụ thuộc OpenCV hay SciPy, để mỗi bước toán học đều kiểm tra và giải thích tường minh được khi vấn đáp.

---

## 1. Tổng quan 5 nguồn bằng chứng

| Thuật toán | Loại bằng chứng | Cách làm cốt lõi | Vì sao hoạt động | Khi nào thất bại |
|---|---|---|---|---|
| **Block-DCT** (Fridrich 2003) | Copy-move (khối) | Cắt khối 8×8 theo bước `stride=2`, biến đổi DCT, lấy 16 hệ số zigzag đầu, lượng tử hóa, `lexsort`, bầu chọn vector dịch chuyển (Hough). | Hai vùng giống hệt nhau bị dịch chuyển có vector DCT tần số thấp gần bằng nhau và cùng chung một vector dịch chuyển `(dy, dx)`. | **Xoay** hoặc **đổi tỷ lệ** làm xoay/biến dạng lưới 8×8; **hoa văn lặp tự nhiên** tạo ra hàng chục đỉnh dịch chuyển giả. |
| **PatchMatch + Zernike + DLF** (Barnes 2009, Cozzolino 2015) | Copy-move (dày đặc) | Trích mô-men **Zernike** bất biến xoay `\|Z_{n,m}\|` + màu `Cb, Cr`; chạy PatchMatch tìm trường láng giềng gần nhất (NNF) với lan truyền affine bậc 1; lọc trung vị + **Dense Linear Fitting (DLF)**. | Trường tọa độ khớp `NNF(y, x)` trong vùng sao chép biến thiên **tuyến tính (affine)** mượt mà, còn nền tự nhiên nhảy hỗn loạn. | Tỷ lệ co giãn lớn (bán kính đĩa Zernike cố định); vùng sao chép quá nhỏ hơn cửa sổ DLF; góc xoay lẻ kèm nội suy mạnh trên lưới thô. |
| **Scratch SIFT + g2NN + RANSAC + Warped NCC** (Lowe 2004, Amerini 2011) | Copy-move (điểm đặc trưng) | Xây tháp Gaussian/DoG tìm cực trị đa tỷ lệ, lọc cạnh Hessian, gán hướng chủ đạo, tạo mô tả 128 chiều RootSIFT; tự khớp bằng **g2NN**; ước lượng biến đổi Similarity→Affine bằng **RANSAC**; biến đổi ảnh & kiểm chứng **Warped NCC**. | Tháp DoG bất biến tỷ lệ, hướng chủ đạo bất biến xoay, mô hình Similarity/Affine mô tả chính xác phép xoay + co giãn + lật; NCC dày đặc khôi phục mặt nạ pixel chính xác. | Vùng sao chép **trơn, ít kết cấu** (bầu trời, tường trắng, mặt nước phẳng) không có đủ điểm đặc trưng SIFT (`< 5` inliers). |
| **Nhiễu DWT HH1** (Mahdian & Saic 2009) | Bất nhất nhiễu cảm biến | Biến đổi wavelet 2D **Daubechies-4 (8-tap)** lấy băng con chéo **HH1**; ước lượng độ lệch chuẩn nhiễu từng khối bằng bộ ước lượng bền **Donoho MAD**; tính z-score hai phía trên $\log\hat{\sigma}_b$. | Nhiễu cảm biến tập trung ở tần số cao nhất; vùng bị ghép từ nguồn khác, làm mờ (blur) hoặc AI inpaint có mức nhiễu lệch rõ so với phần còn lại của ảnh. | Ảnh thật có vùng phẳng/kết cấu quá tương phản vẫn rò rỉ một phần vào HH1; copy-move nguyên bản (không hậu xử lý) có **cùng mức nhiễu** với nền nên DWT không thấy. |
| **Dấu vết CFA** (Ferrara et al. 2012) | Bất nhất nội suy Bayer | Tính sai số dự đoán song tuyến tính trên kênh **Green**, so sánh tỷ số log phương sai giữa hai tập con bàn cờ chẵn/lẻ `(y+x)%2` trên từng khối 16×16. | Cảm biến Bayer đo trực tiếp một nửa pixel Green và nội suy nửa còn lại, nên phương sai sai số dự đoán giữa hai tập bàn cờ luôn lệch đều trên ảnh máy ảnh gốc. Sửa/xoay/co giãn/dán lệch pha làm lệch hoặc triệt tiêu tỷ số này. | Ảnh đã bị **resize** (như CoMoFoD small 512×512), nén JPEG mạnh, hoặc ảnh tổng hợp **không còn dấu CFA toàn cục** → module **từ chối chấm (`score=None`)** thay vì đoán bừa. |

---

## 2. Bản chất toán học & câu hỏi "WHY?" cho từng component

### 2.1. Block-DCT (`block_dct.py`)

1. **Tại sao chỉ giữ 16 hệ số zigzag đầu thay vì cả 64?**
   - Năng lượng cấu trúc ảnh tập trung ở góc tần số thấp; 48 hệ số tần số cao chủ yếu là nhiễu cảm biến và dễ thay đổi sau nén JPEG/làm mượt. Giữ 16 hệ số vừa giảm chiều từ 64→16 vừa tăng khả năng chịu nhiễu.
2. **Tại sao phải làm mượt nhẹ (`sigma=0.7`) và dùng `stride=2` thay vì `stride=4`?**
   - Trong ảnh giả thực tế, vùng dán có thể lệch pha bất kỳ (ví dụ dịch 142 pixel). Nếu dùng `stride=4`, sai lệch lưới có thể lên tới 2 pixel khiến khối 8×8 lệch pha nặng. Dùng `stride=2` giới hạn sai lệch tối đa còn ≤1 pixel, và làm mượt nhẹ `sigma=0.7` hấp thụ trọn sai lệch ±1 pixel này.
3. **Tại sao phải loại khối có phương sai thấp (`min_variance=25`) trước khi sắp xếp?**
   - Mọi khối trời xanh hay tường trắng đều có hệ số AC ≈ 0; nếu không loại, hàng ngàn khối phẳng sẽ khớp chéo khắp ảnh và tạo đỉnh dịch chuyển giả.
4. **Tại sao dùng lượng tử hóa + `np.lexsort` + cửa sổ so sánh `W=10` thay vì so sánh mọi cặp?**
   - Với $N \approx 64{,}000$ khối trên ảnh 512×512, so sánh mọi cặp tốn $O(N^2) \approx 4\times 10^9$ phép tính. Sắp xếp từ điển đưa các khối giống nhau đứng cạnh nhau chỉ mất $O(N \log N)$, sau đó chỉ cần so với $W=10$ láng giềng kế tiếp.
5. **Tại sao cần chuẩn hóa dấu vector dịch chuyển (`flip` sao cho `dy > 0` hoặc `dy == 0, dx > 0`)?**
   - Cặp $(A, B)$ tạo vector $B - A$, còn cặp $(B, A)$ tạo vector $A - B = -(B - A)$. Chuẩn hóa dấu đảm bảo cả hai chiều đều bầu vào **cùng một ô** trong bảng Hough.
6. **Tại sao nhận diện được hoa văn lặp tự nhiên?**
   - Một vụ copy-move thật tạo **1 (hoặc 2–3)** đỉnh dịch chuyển chiếm ưu thế. Ngược lại, tường gạch / ô cửa sổ / sàn gạch men lặp tuần hoàn với chu kỳ $P$ tạo ra **rất nhiều** đỉnh mạnh đồng thời $(P, 0), (2P, 0), (0, P), (P, P), \dots$ (`strong_shifts >= 5`). Khi cờ `repetitive_pattern_suspected=True` bật, điểm số bị giảm mạnh **sau hàm `squash`** (tránh bão hòa về ~1) và ghi rõ cảnh báo vào `details`.

### 2.2. PatchMatch + Zernike + Dense Linear Fitting (`patchmatch.py`)

1. **Tại sao dùng mô-men Zernike $|Z_{n,m}|$ thay vì so sánh trực tiếp pixel RGB của patch?**
   - Trên đĩa đơn vị $(\rho \le 1)$, đa thức phức Zernike có dạng $V_{n,m}(\rho, \theta) = R_{n,m}(\rho)e^{jm\theta}$. Khi xoay patch một góc $\alpha$, mô-men biến đổi thành $Z'_{n,m} = Z_{n,m} e^{-jm\alpha}$, do đó **biên độ $|Z_{n,m}|$ bất biến tuyệt đối với phép xoay**. Kết hợp thêm trung bình sắc độ `Cb, Cr` trên đĩa (cũng bất biến xoay) giúp tránh khớp nhầm hai vùng cùng độ xám nhưng khác màu.
2. **Tại sao PatchMatch chạy nhanh $O(N \cdot I)$ thay vì tìm láng giềng chính xác $O(N^2)$?**
   - Dựa trên **tính liên tục không gian**: chỉ cần 1 ô trong vùng sao chép tìm trúng đích (nhờ khởi tạo ngẫu nhiên hoặc tìm kiếm ngẫu nhiên bán kính thu hẹp theo lũy thừa $R, R/2, \dots, 1$), bước **lan truyền (propagation)** sẽ kéo toàn bộ vùng lân cận khớp theo ngay trong 1 lượt quét.
   - Code vector hóa theo từng hàng (dọc) và từng cột (ngang), giảm từ $H \times W$ vòng lặp Python xuống chỉ $H + W$ phép toán NumPy.
3. **Tại sao phải dùng bộ dự đoán affine bậc 1 `2*f(y-1) - f(y-2)` kết hợp bước 4 hướng?**
   - Công thức truyền gốc của Barnes (`f(y-1) + (1, 0)`) chỉ đúng cho **tịnh tiến thuần**. Nếu vùng bị xoay $90^\circ$, đi `+1` theo trục $y$ ở nguồn phải đi theo trục $x$ ở đích!
   - Với **mọi phép biến đổi affine** $T(y, x) = A\begin{pmatrix}y\\x\end{pmatrix} + b$ (tịnh tiến, xoay, tỷ lệ, lật), ta có đồng nhất thức chính xác:
     $$2T(y-1, x) - T(y-2, x) = T(y, x)$$
   - Bốn bước đơn vị `(±1, 0), (0, ±1)` giúp mồi cặp ô đầu tiên của vùng xoay, rồi bộ dự đoán bậc 1 lập tức khóa đúng hướng xoay và quét toàn vùng.
4. **Tại sao phải lọc trung vị 3×3 lên trường độ lệch TRƯỚC bước Dense Linear Fitting (DLF)?**
   - Trong cửa sổ $7\times 7$ (49 ô), chỉ cần 1–2 ô bị khớp ngẫu nhiên xa 60 ô thì sai số bình phương trung bình OLS nổ từ $\approx 0.5$ lên $> 500$. Lọc trung vị 3×3 (`_median_filter_offset`, đúng bước III-B của Cozzolino 2015) triệt tiêu các điểm nhảy cô lập mà vẫn bảo toàn nguyên vẹn mặt phẳng tuyến tính của vùng sao chép.
5. **Tại sao Dense Linear Fitting giải được bằng công thức đóng mà không cần `np.linalg.inv` cho từng pixel?**
   - Vì tọa độ cục bộ $(\Delta y, \Delta x) \in \{-r, \dots, r\}^2$ đối xứng qua 0 nên $\sum \Delta y = \sum \Delta x = \sum \Delta y\Delta x = 0$. Ma trận hệ phương trình chuẩn $X^TX$ trở thành **ma trận đường chéo**, nên hệ số hồi quy tối ưu tính thẳng bằng:
     $$\hat{a}_0 = \bar{u}, \qquad \hat{a}_y = \frac{\sum \Delta y\, u}{\sum \Delta y^2}, \qquad \hat{a}_x = \frac{\sum \Delta x\, u}{\sum \Delta x^2}$$
6. **Tại sao phải kiểm tra định thức Jacobian $|\det J| \in [0.25, 4.0]$?**
   - Vùng phẳng hoặc cạnh thẳng 1D có thể hội tụ toàn bộ `NNF` vào 1 điểm duy nhất hoặc 1 đường thẳng → sai số tuyến tính bằng 0 nhưng biến đổi bị **suy biến** ($\det J \approx 0$). Ràng buộc $0.25 \le |\det J| \le 4.0$ giữ lại tịnh tiến ($\det=1$), xoay ($\det=1$), lật ($\det=-1$), tỷ lệ $0.5\times$–$2\times$, và loại sạch suy biến.

### 2.3. Scratch SIFT + g2NN + RANSAC + Warped NCC (`keypoint_ransac.py`)

1. **Tại sao dùng DoG (hiệu hai ảnh Gaussian) thay vì LoG ($\sigma^2\nabla^2 G$)?**
   - Theo phương trình nhiệt, $G(x, y, k\sigma) - G(x, y, \sigma) \approx (k - 1)\sigma^2\nabla^2 G$: tính được cực trị đa tỷ lệ chỉ bằng phép trừ hai tầng mờ Gaussian mà không cần đạo hàm bậc hai tốn kém.
2. **Tại sao lọc điểm trên cạnh bằng ma trận Hessian 2×2?**
   - Trên một cạnh thẳng, độ cong vuông góc cạnh rất lớn còn độ cong dọc cạnh rất nhỏ → điểm bị trượt dọc cạnh, vị trí không ổn định. Tỷ số $\frac{\text{Tr}(H)^2}{\det(H)} = \frac{(r+1)^2}{r}$ (với $r=10$) đo tỷ số 2 trị riêng mà **không cần giải phương trình bậc hai tìm trị riêng**.
3. **Tại sao gán hướng chủ đạo (36 bin + nội suy parabol) và chuẩn hóa 0.2 + RootSIFT?**
   - Xoay lưới lấy mẫu $16\times 16$ theo hướng chủ đạo $-\theta$ khiến vector 128 chiều bất biến với phép xoay.
   - Chuẩn hóa L2 triệt tiêu biến đổi tuyến tính độ tương phản; cắt ngưỡng `0.2` rồi chuẩn hóa lại chống bão hòa ánh sáng phi tuyến; biến đổi **RootSIFT** ($\sqrt{d / \|d\|_1}$, Arandjelovic 2012) biến khoảng cách Euclid thành khoảng cách Hellinger cho độ chính xác khớp cao hơn rõ rệt.
4. **Tại sao dùng g2NN (Amerini 2011) thay vì 2NN gốc của Lowe?**
   - Giả sử một vật thể bị dán **2 lần** (3 bản giống nhau). Điểm trên bản gốc có 2 láng giềng rất gần $d_0 \approx 0.15, d_1 \approx 0.16$ và nền $d_2 = 0.60$.
   - Lowe 2NN kiểm tra $d_0 / d_1 = 0.94 \ge 0.55$ → **loại nhầm cả hai!**
   - **g2NN** quét tìm chỉ số $k \le 5$ đầu tiên thỏa $d_{k-1} / d_k < 0.55$: ở $k=2$ có $d_1/d_2 = 0.27 < 0.55$ → **chấp nhận cả 2 cặp khớp**! Trong khi ở hoa văn lặp dày đặc ($d_0 \approx d_1 \approx \dots \approx d_5$), không có bước nhảy nào `< 0.55` nên bị loại.
5. **Tại sao RANSAC lấy mẫu 2 cặp (Similarity 4-DOF) rồi mới tinh chỉnh 6-DOF Affine?**
   - Nếu tỷ lệ inlier là $p = 0.2$, xác suất rút trúng 2 cặp inlier là $p^2 = 0.04$, cao gấp **5 lần** xác suất rút trúng 3 cặp inlier cho Affine trực tiếp ($p^3 = 0.008$). Do đó lấy mẫu Similarity 2 cặp (có kiểm tra thêm 20% mẫu phản xạ/lật) hội tụ nhanh và ổn định hơn nhiều; sau khi gom toàn bộ inliers mới giải bình phương tối thiểu Affine 6-DOF để ôm sát cả biến dạng nghiêng nhẹ.
6. **Tại sao cần bước Warped NCC nối thành phần liên thông từ inliers (`dense_ncc_mask`)?**
   - SIFT+RANSAC bản chất chỉ trả về tập điểm thưa (IoU pixel rất thấp nếu chỉ vẽ chấm tròn). Khi đã có ma trận biến đổi $T$ chính xác, ta biến đổi ảnh $I \circ T$, tính tương quan chéo chuẩn hóa cục bộ **NCC** bằng bộ lọc hộp $O(HW)$, và chỉ giữ các thành phần liên thông có $\text{NCC} \ge 0.65$ **chạm vào tập inlier RANSAC**. Kết quả là mặt nạ pixel cực sắc nét cho cả vùng nguồn lẫn vùng đích (trên thử nghiệm tổng hợp xoay+tỷ lệ đạt IoU > 0.90, F1 > 0.95!). Nếu diện tích phủ > 55% toàn ảnh → cờ `repetitive_pattern_suspected=True`.

### 2.4. Nhiễu DWT HH1 (`dwt_noise.py`)

1. **Tại sao dùng Daubechies-4 (`db4`, 8-tap) mà không dùng Haar (2-tap)?**
   - Haar chỉ có **1 vanishing moment** (chỉ triệt được vùng hằng), nên độ dốc ánh sáng trên bầu trời/tường vẫn lọt mạnh vào `HH1`. `db4` có **4 vanishing moments** ($\sum_k h_1[k] k^p = 0$ với $p=0,1,2,3$), triệt tiêu được đa thức bậc 0→3 của ảnh tự nhiên và giữ lại nhiễu cảm biến sạch hơn hẳn.
2. **Tại sao bộ ước lượng Donoho MAD chia cho `0.6745`?**
   - Với nhiễu Gauss chuẩn $Z \sim \mathcal{N}(0, 1)$, ta có $P(|Z| \le 0.67449) = 0.5 \Rightarrow \text{median}(|\sigma Z|) = 0.67449\,\sigma$. Dùng `median` thay cho `std` giúp ước lượng nhiễu **không bị phá hỏng** bởi một vài đường biên sắc nét đi qua khối.
3. **Tại sao tính z-score hai phía trên $\log(\hat{\sigma}_b + 0.25)$?**
   - Vùng giả có thể **nhiều nhiễu hơn** nền (ghép từ máy ảnh ISO cao, làm sắc nét) HOẶC **ít nhiễu hơn** nền (bị làm mờ, xoay nội suy song tuyến tính, AI inpaint). Không gian $\log\sigma$ đối xứng hóa tỷ lệ nhân (nhiễu gấp 2 lần và nhiễu giảm 2 lần có cùng độ lệch tuyệt đối).

### 2.5. Dấu vết CFA (`cfa.py`)

1. **Vì sao kênh Green nhạy nhất với dấu vết Bayer?**
   - Trên lưới Bayer chuẩn (RGGB/BGGR/GRBG/GBRG), kênh Green chiếm **50% pixel** theo kiểu bàn cờ quincunx (đều nhất, mật độ gấp đôi R và B). Mỗi pixel Green nội suy là trung bình của 4 pixel Green thật xung quanh, nên sai số dự đoán $e(y,x)$ trên tập nội suy có phương sai nhỏ hơn rõ rệt so với tập đo trực tiếp.
2. **Tại sao có trọng số triệt cạnh $w = 1 / (1 + (\nabla G / 15)^2)$?**
   - Tại biên vật thể tương phản cao, sai số nội suy song tuyến tính lớn gấp nhiều lần sai số nhiễu CFA, làm sai lệch phương sai khối. Trọng số $w$ giảm đóng góp của các pixel nằm trên biên sắc.
3. **Tại sao phải từ chối chấm (`score=None`) khi `global_cfa_strength < 0.15`?**
   - Quy tắc cốt lõi của Aletheia: *thiếu bằng chứng phải trả `None`, tuyệt đối không trả `0` (giả vờ là ảnh thật) hay bịa ra heatmap từ nhiễu ngẫu nhiên*. Các ảnh CoMoFoD small (512×512) đã qua thu nhỏ từ ảnh máy ảnh độ phân giải cao nên dấu CFA gốc thường bị phá hủy toàn ảnh — báo `cfa_present=False, score=None` là kết quả trung thực về mặt khoa học pháp y ảnh.

---

## 3. Bản đồ code ("Thầy hỏi: chỗ nào trong code làm việc này?")

Đường dẫn tính từ `src/aletheia/analyzers/copymove_noise/`:

| Thầy hỏi "chỗ nào làm việc này?" | File & hàm chính xác |
|---|---|
| Đổi RGB sang Y và YCbCr chuẩn BT.601 | `common.py` → `to_luma`, `to_ycbcr` |
| Lọc Gaussian tách 1D đối xứng (không cần OpenCV/SciPy) | `common.py` → `gaussian_kernel1d`, `convolve1d_reflect`, `gaussian_blur` |
| Bộ lọc trung bình hộp $O(HW)$ bằng ảnh tích phân (Summed-Area Table) | `common.py` → `box_mean` |
| Chuẩn hóa z-score bền (MAD) và nén về `[0, 1]` | `common.py` → `robust_z`, `squash` |
| Lọc thành phần liên thông 8 hướng & năng lượng Laplacian ($\nabla^2 I$) khử nền mượt | `common.py` → `filter_small_components`, `laplacian_energy` |
| Biến đổi affine song tuyến tính + kiểm chứng chung Warped Zero-mean NCC + RGB MAD | `common.py` → `warp_bilinear`, `local_ncc`, `keep_seeded_components`, `verify_affine_pair_ncc` |
| Ma trận DCT-II trực chuẩn & thứ tự zigzag 16 hệ số | `block_dct.py` → `dct_matrix`, `zigzag_indices` |
| Loại khối phẳng + lượng tử hóa + sắp xếp từ điển (`lexsort`) | `block_dct.py` → `extract_dct_features`, `block_dct_detect` |
| Chuẩn hóa dấu vector dịch chuyển + Hough voting + cảnh báo hoa văn lặp | `block_dct.py` → `block_dct_detect` |
| Đa thức phức Zernike $V_{n,m}(\rho,\theta)$ bậc ≤ 4 trên đĩa đơn vị | `patchmatch.py` → `zernike_basis`, `extract_zernike_grid` |
| PatchMatch: khởi tạo ngẫu nhiên + lan truyền affine bậc 1 `2f(y-1)-f(y-2)` + random search | `patchmatch.py` → `run_patchmatch`, `_update_candidates` |
| Lọc trung vị 3×3 + Dense Linear Fitting (`5×5`) + khớp affine thành phần + tinh chỉnh `[-2..+2] px` | `patchmatch.py` → `_median_filter_offset`, `dense_linear_fitting`, `_fit_component_affine`, `_refine_affine_translation` |
| Kiểm chứng Warped RGB+NCC cho từng thành phần PatchMatch | `patchmatch.py` → `patchmatch_detect` (gọi `verify_affine_pair_ncc`) |
| Xây tháp Gaussian & Difference-of-Gaussians (DoG) | `keypoint_ransac.py` → `build_dog_pyramid` |
| Cực trị 3×3×3 đa tỷ lệ + lọc cạnh Hessian 2×2 + phân bổ đều lưới `8×8` (spatial bucketing) | `keypoint_ransac.py` → `detect_keypoints` |
| Gán hướng chủ đạo + đỉnh hướng phụ `≥ 0.8×peak` + mô tả 128-D RootSIFT | `keypoint_ransac.py` → `compute_sift_features` |
| Tự khớp g2NN (Amerini 2011) kèm bán kính loại trừ không gian | `keypoint_ransac.py` → `match_g2nn` |
| Similarity RANSAC 2 cặp (có lật gương) + tinh chỉnh Affine 6-DOF OLS + lọc suy biến | `keypoint_ransac.py` → `_fit_similarity`, `_fit_affine_ols`, `ransac_verify` |
| Kiểm chứng Warped Zero-mean NCC + RGB MAD + Laplacian neo tại inlier RANSAC | `keypoint_ransac.py` → `keypoint_ransac_detect` (gọi `verify_affine_pair_ncc`) |
| Hệ số Daubechies-4 (8-tap, 4 vanishing moments) & tách băng con HH1 | `dwt_noise.py` → `DB4_LOW`, `DB4_HIGH`, `extract_hh1` |
| Ước lượng nhiễu cục bộ Donoho MAD (`/ 0.6745`) & z-score hai phía trên $\log\sigma$ | `dwt_noise.py` → `dwt_noise_detect` |
| Sai số dự đoán kênh Green + trọng số triệt cạnh | `cfa.py` → `green_prediction_residual` |
| Tỷ số log phương sai 2 tập bàn cờ Bayer & từ chối chấm khi không có CFA | `cfa.py` → `cfa_detect` |
| Ghép 5 phương pháp thành `ForensicResult`, chế độ chạy riêng từng biến thể | `analyzer.py` → `CopyMoveNoiseAnalyzer` |
| Stage dữ liệu CoMoFoD theo `comofod.csv`, kiểm tra tập ID, chọn ngưỡng trên validation | `experiment.py` → `stage_comofod_from_manifest`, `verify_dataset_ids`, `select_best_thresholds`, `main` |
| Kiểm thử toán học + ảnh giả tổng hợp (tịnh tiến, xoay, tỷ lệ, hoa văn lặp, DWT, CFA) | `tests/test_copymove_methods.py`, `tests/test_copymove_experiment.py` |

Thứ tự đọc code khuyến nghị khi ôn vấn đáp:
`common.py` → `block_dct.py` → `patchmatch.py` → `keypoint_ransac.py` → `dwt_noise.py` → `cfa.py` → `analyzer.py` → `experiment.py`.

---

## 4. Kết quả kiểm chứng trên bộ đối chứng tổng hợp (320×320, biết chính xác ground truth)

Kết quả đo trực tiếp từ bộ test tự động (`tests/test_copymove_methods.py`, 197/197 test toàn repo đều pass):

| Kịch bản kiểm thử | `block_dct` (score / pix IoU) | `patchmatch` (score / pix IoU) | `keypoint_ransac` (score / pix IoU) | Nhận xét bản chất |
|---|---|---|---|---|
| Ảnh thật kết cấu phong phú (không sửa) | `< 0.25` (0.00) | `< 0.25` (0.00) | `< 0.25` (0.00) | Không báo giả |
| Copy-move tịnh tiến (cả lệch lưới stride) | **0.959 / IoU 0.971** | **0.905 / IoU 0.599** | **0.783 / IoU 0.890** | Cả 3 đều định vị chính xác cả vùng nguồn và đích |
| Copy-move xoay $90^\circ$ | 0.000 / 0.000 | **0.891 / IoU 0.537** | **0.722 / IoU 0.902** | Block-DCT hỏng đúng lý thuyết; Zernike PatchMatch & SIFT+RANSAC bắt tốt |
| Copy-move xoay $35^\circ$ + phóng $1.25\times$ | 0.000 / 0.000 | 0.000 / 0.000 | **0.667 / IoU 0.907** | Chỉ SIFT đa tỷ lệ + Similarity/Affine RANSAC khôi phục đúng cả góc lẫn tỷ lệ |
| **Đối chứng hoa văn lặp tự nhiên** (gạch lát chu kỳ 40 px) | Bật cờ `repetitive=True`, giảm điểm | Giảm điểm nếu phủ rộng | Bật cờ `repetitive=True` (`coverage > 0.55`), giảm điểm | Phát hiện và cảnh báo rõ bản chất lưới tuần hoàn |
| Ghép vùng nhiễu khác mức (`dwt_noise`) | — | — | — | Heatmap trong vùng ghép sáng gấp >3× nền |
| Ảnh Bayer RGGB + dán vùng mất CFA (`cfa`) | — | — | — | Ảnh không có CFA → `score=None`; ảnh có CFA → định vị vùng phá CFA gấp >2.5× nền |

Tốc độ thực tế thuần NumPy trên CPU cho ảnh CoMoFoD kích thước **512×512**:
- `block_dct`: ~0.23s/ảnh · `keypoint_ransac`: ~0.76s/ảnh · `patchmatch`: ~1.30s/ảnh · `dwt_noise`: ~0.04s/ảnh · `cfa`: ~0.03s/ảnh.

---

## 5. Những đơn giản hóa & hạn chế cần nói thật khi bị hỏi

1. **PatchMatch dùng lưới `stride=3` với đĩa Zernike cố định 13×13:** giúp chạy trong ~1s thuần NumPy (thay vì vài phút ở mức từng pixel trong Python), nhưng đổi lại độ chính xác giảm ở các vùng sao chép nhỏ (< 35 px), co giãn tỷ lệ lớn, hoặc góc xoay lẻ kèm nội suy mạnh (vì lưới rời rạc 3 px tạo sai lệch căn tâm đĩa).
2. **Scratch SIFT không nội suy tọa độ dưới mức pixel (sub-pixel Taylor 3D) và lấy một hướng chủ đạo mỗi điểm:** đơn giản, rõ ràng để giải thích; đổi lại số keypoint khớp có thể ít hơn OpenCV SIFT một chút trên vùng mờ hoặc độ tương phản rất thấp.
3. **DWT & CFA không phải bộ phát hiện copy-move thuần túy:** nếu kẻ gian chỉ sao chép–dán tịnh tiến nguyên trạng mà không xoay/co giãn/làm mờ/lệch pha Bayer, vùng dán giữ nguyên nhiễu cảm biến của chính ảnh gốc nên DWT sẽ không báo (đây là bản chất vật lý, không phải lỗi code). Ngược lại, khi vùng copy-move bị **xoay, resize, làm mờ hậu xử lý** hoặc khi ảnh bị **splicing**, DWT/CFA cung cấp bằng chứng bổ trợ độc lập.
4. **CFA thường trả `None` trên CoMoFoD small (512×512):** bộ `CoMoFoD_small_v2` đã bị resize xuống 512×512 nên dấu Bayer gốc bị xóa ở mức toàn ảnh. Cần kiểm chứng CFA trên ảnh máy ảnh chưa resize (hoặc ảnh đối chứng có Bayer RGGB).
5. **Hoa văn lặp cục bộ (chỉ chiếm 10–20% ảnh, ví dụ hàng cột nhỏ trong góc):** vẫn là bài toán mở khó của mọi phương pháp copy-move cổ điển không có ngữ nghĩa học sâu — phải ghi nhận trong mục phân tích ca sai khi nộp báo cáo.

---

## 6. Quy trình chạy thực nghiệm CoMoFoD chuẩn theo `data/splits/comofod.csv`

Dùng một checkout sạch của nhánh `copymove-noise`, cài package từ chính checkout đó (`python -m pip install -e ".[dev]"`) và ghi lại kết quả `git rev-parse HEAD`. Dùng thư mục `outputs/validation` và `outputs/test` mới, không trộn với run cũ. Các lệnh dưới đây dùng Bash/Git Bash và chạy từ gốc repo. Không chia lại `data/splits/comofod.csv`.

### Bước 1: Chuẩn bị môi trường & xếp ảnh theo `data/splits/comofod.csv`

Tải `CoMoFoD_small_v2` từ [trang VCL](https://www.vcl.fer.hr/comofod/download.html), giải nén ra một thư mục (ví dụ `D:\datasets\CoMoFoD_small_v2`), **không mở rồi lưu lại ảnh**. Sau đó dùng lệnh sau để copy nguyên byte `_O.png`, `_F.png` và mask `_B.png` vào `data/raw/validation/comofod/` (80 ảnh + 40 mask) và `data/raw/test/comofod/` (320 ảnh + 160 mask) theo đúng `data/splits/comofod.csv`:

```sh
python -m aletheia.analyzers.copymove_noise.experiment \
    --stage-from /duong/dan/CoMoFoD_small_v2 \
    --manifest data/splits/comofod.csv \
    --stage-root data/raw
```

### Bước 2: Chạy Validation (80 ảnh) + tự kiểm tra ID + xuất file ngưỡng khóa

```sh
python -m aletheia.analyzers.copymove_noise.experiment \
    --dataset comofod \
    --data-root data/raw/validation \
    --manifest data/splits/comofod.csv \
    --split validation \
    --include-combined \
    --select-thresholds --require-clean \
    --save-heatmaps \
    --output-dir outputs/validation

aletheia-aggregate --output-dir outputs/validation > outputs/validation/summary.csv
```

Lệnh này tự động:
- Kiểm tra `set(staged_ids) == set(validation_ids_in_csv)` (thiếu hoặc thừa 1 ID sẽ báo lỗi dừng ngay).
- Chạy cả 5 phương pháp riêng (`cm_block_dct`, `cm_patchmatch`, `cm_keypoint_ransac`, `cm_dwt_noise`, `cm_cfa`) và bản gộp `copymove_noise` trên cùng thứ tự ảnh.
- Quét lưới ngưỡng `[0.05..0.95]` trên **validation** theo tiêu chí F1 tốt nhất và lưu từng file cấu hình khóa vào `outputs/validation/locked_configs/locked_<variant>.yaml`.

### Bước 3: Chạy Test (320 ảnh) với ngưỡng đã khóa (tuyệt đối không tinh chỉnh lại)

Chạy từng biến thể với đúng file `locked_<variant>.yaml` vừa xuất, không dùng YAML của run cũ. `--require-clean` kiểm tra commit sạch khi bắt đầu và kết thúc tính điểm; lúc test còn kiểm tra lock thuộc cùng commit sạch, dataset, manifest và phương pháp. Nguồn ngưỡng lấy từ lock, không khai báo bằng tay.

Ngưỡng mức ảnh và mức pixel được chọn độc lập. Nếu validation không có dữ liệu chấm được ở mức nào, `selected_thresholds` ghi `null` ở mức đó. Giá trị `0.5` chỉ giúp CLI chạy; báo cáo test và CSV đánh dấu `default_no_evidence`, không phải `validation`. Nếu CFA không chấm được ảnh nào, ghi “không chọn được ngưỡng”, `scored = 0`, chỉ số `null`.

```sh
for v in cm_block_dct cm_patchmatch cm_keypoint_ransac cm_dwt_noise cm_cfa copymove_noise; do
  python -m aletheia.analyzers.copymove_noise.experiment \
      --dataset comofod \
      --data-root data/raw/test \
      --manifest data/splits/comofod.csv \
      --split test \
      --variant "$v" \
      --config "outputs/validation/locked_configs/locked_${v}.yaml" \
      --require-clean \
      --save-heatmaps \
      --output-dir outputs/test || exit 1
done

aletheia-aggregate --output-dir outputs/test > outputs/test/summary.csv
```

*(Trên Windows PowerShell, thay vòng `for` bằng `foreach ($v in 'cm_block_dct','cm_patchmatch','cm_keypoint_ransac','cm_dwt_noise','cm_cfa','copymove_noise') { ... }`.)*

### Bước 4: Đóng gói ZIP nộp lên Google Drive (không commit `outputs/` lên Git)

Gom toàn bộ báo cáo JSON, `summary.csv`, thư mục `copymove_noise_comofod_<run_id>/` (chứa `samples.csv`, `run.json`, `heatmaps/`), `locked_configs/`, và ghi chú phân tích ít nhất 1 ca sai (ví dụ: ca xoay/tỷ lệ mạnh khiến Block-DCT sai, ca vùng trơn khiến SIFT thiếu keypoint, hoặc ca hoa văn lặp tự nhiên) thành một tệp:

```text
copymove_noise_comofod_<run_id>.zip
```

Tải lên thư mục `Project - CS232/Thành Huy/` trên Google Drive chung.

---

## 7. Kết quả thực nghiệm thực tế trên CoMoFoD Small v2 (theo đúng `data/splits/comofod.csv`)

### Kết quả sau khi sửa PatchMatch

Lần chạy Kaggle từ commit sạch `6cd00c1` khóa ngưỡng trên 80 ảnh validation rồi chấm lại đúng 320 ảnh test của lần trước. Bản gộp (`run_id` `2b0dfc8266c04cfbbe0d216712dd2ac0`) đạt **F1 mức ảnh 0,769 trên 320 ảnh** và **IoU pixel trung bình 0,393 trên 160 ảnh có mask**.

| Biến thể | Ngưỡng khóa (img / pix) | Scored / Tổng | Image AUC | Image F1 | Image Acc | Pixel IoU | Pixel F1 | Pixel MCC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `cm_block_dct` | `0.05 / 0.05` | 320 / 320 | 0.588 | 0.632 | 0.628 | 0.119 | 0.161 | 0.160 |
| `cm_patchmatch` | `0.05 / 0.05` | 320 / 320 | 0.660 | 0.691 | 0.653 | 0.241 | 0.296 | 0.298 |
| `cm_keypoint_ransac` | `0.80 / 0.05` | 320 / 320 | **0.700** | 0.536 | 0.638 | 0.322 | 0.371 | 0.374 |
| `cm_dwt_noise` | `0.05 / 0.05` | 320 / 320 | 0.524 | 0.639 | 0.503 | 0.073 | 0.115 | 0.092 |
| `cm_cfa` | Không chọn được / không chọn được | 0 / 320 | `null` | `null` | `null` | `null` | `null` | `null` |
| **`copymove_noise`** | **`0.35 / 0.05`** | **320 / 320** | **0.683** | **0.769** | **0.738** | **0.393** | **0.459** | **0.459** |

### Phân tích lịch sử v2 — trước khi sửa PatchMatch

Các so sánh theo phiên bản, nhóm biến đổi và ca ảnh dưới đây thuộc run cũ `01e2551e81c84137a852bd3f961aae29` (`d8c517e`, có thay đổi chưa commit), không phải lần chạy Kaggle ở bảng trên.

*(So với bản v1 trước khi thêm cổng Laplacian + Warped RGB+NCC + SIFT spatial bucketing `8×8`, `copymove_noise` tăng mạnh từ Image F1 `0.720 → 0.769`, Accuracy `69.7% → 73.8%`, Pixel IoU `0.317 → 0.394`, Pixel F1 `0.378 → 0.460`, Pixel MCC `0.386 → 0.459`; riêng `cm_patchmatch` tăng Pixel IoU gấp **2.29×** từ `0.105 → 0.240`.)*

#### So sánh theo 5 nhóm phép biến đổi (160 cặp Test v2)

| Nhóm biến đổi | `cm_block_dct` (AUC / IoU) | `cm_patchmatch` (AUC / IoU) | `cm_keypoint_ransac` (AUC / IoU) | `copymove_noise` (AUC / IoU) |
|---|---:|---:|---:|---:|
| **TRANSLATION** (32 cặp) | `0.56 / 0.20` | `0.62 / 0.26` | `0.71 / 0.39` | `0.64` / **`0.42`** |
| **ROTATION** (32 cặp) | `0.61 / 0.10` | `0.67 / 0.25` | `0.70 / 0.31` | **`0.71 / 0.38`** |
| **SCALING** (32 cặp) | `0.53 / 0.05` | `0.57 / 0.16` | **`0.63`** / `0.22` | `0.60` / **`0.27`** |
| **DISTORTION** (31 cặp) | `0.69 / 0.17` | `0.81 / 0.34` | `0.76 / 0.37` | **`0.83 / 0.51`** |
| **COMBINATION** (33 cặp) | `0.57 / 0.08` | `0.67 / 0.20` | **`0.72`** / `0.32` | `0.68` / **`0.39`** |

#### Ca đúng & ca sai điển hình trên Test v2
- **Định vị xuất sắc (`70/160` ca đạt Pixel IoU ≥ 0.50):** `149_F.png` (DISTORTION → IoU `0.967`, F1 `0.983`), `040_F.png` (TRANSLATION → IoU `0.963`), `139_F.png` (DISTORTION → IoU `0.959`), `075_F.png` (ROTATION → SIFT IoU `0.953`).
- **False Negative (vùng cực nhỏ < 1% diện tích):** `055_F.png` (`701 px` ≈ 0.57%), `011_F.png` (`1282 px` ≈ 0.98%) — quá ít góc SIFT và nhỏ hơn cửa sổ DLF `5×5`.
- **False Positive (hoa văn lặp tự nhiên cục bộ trên ảnh gốc `_O`):** cảnh thật chứa hàng rào/gạch lát lặp trong vùng hẹp (5–25% ảnh).
- **Thiếu bằng chứng trung thực:** `cm_cfa` trả `score=None` cho 320/320 ảnh CoMoFoD small do ảnh đã bị resize xuống 512×512 làm mất lưới Bayer gốc.

