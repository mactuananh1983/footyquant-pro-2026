# ⚽ FootyQuant Pro 2026 — Phần Mềm Dự Báo Xác Suất Bóng Đá Ngoại Hạng Anh & C1 Châu Âu (Windows Desktop & iPhone Cloud)

Ứng dụng **Native Desktop thuần Windows (`PySide6` + đồ họa vector `QPainter`)** đi kèm **Phiên bản iPhone / iPad Standalone Web App (PWA) chạy trực tiếp trên GitHub Pages qua 4G/5G/Wi-Fi**, tự động đồng bộ kết quả trận đấu & nhận định báo chí quốc tế mỗi **30 phút**.

---

## 📱 Cách Dùng Ngay Trên iPhone / iPad (Qua 4G / 5G / Wi-Fi — Không Cần Bật Máy Tính)

1. Mở trình duyệt **Safari** trên iPhone (hoặc mở Camera iPhone quét mã QR trong nút **`📱 iPhone / Mobile`** trên phần mềm máy tính) và truy cập:
   👉 **https://mactuananh1983.github.io/footyquant-pro-2026/**
2. Chạm nút **Chia sẻ (Share ⬆️)** ở thanh dưới cùng của Safari → chọn **"Thêm vào MH chính" (Add to Home Screen)** → bấm **Thêm (Add)**.
3. Biểu tượng **FootyQuant 26 (`xG EPL•C1`)** sẽ nằm ngay trên màn hình chính iPhone, chạy toàn màn hình không thanh địa chỉ, tự động tải kết quả trực tiếp từ ESPN + bản tin mới nhất mỗi khi mở App và định kỳ **30 phút/lần** trên GitHub Actions!

---

## 💻 Cách Cài Đặt & Sử Dụng Trên Máy Tính Windows

1. **Chạy trực tiếp ngay lập tức (Portable — Không cần cài đặt):**
   - Nháy đúp vào **`Chay_Phan_Mem_Ngay.bat`** hoặc mở thẳng tệp thực thi độc lập `dist\FootyQuant_Pro_2026.exe`.
2. **Cài đặt ra màn hình Desktop Windows:**
   - Nháy đúp vào **`Cai_Dat_Phan_Mem.bat`** để tạo biểu tượng **`FootyQuant Pro 2026`** ngoài màn hình Desktop.
3. **Đồng bộ thủ công lên GitHub cho iPhone (ngoài lịch tự động 30 phút của GitHub):**
   - Nháy đúp **`Dong_Bo_Len_GitHub_iPhone.bat`**.

---

## 🌟 Tính Năng Cốt Lõi & Điểm Nổi Bật

- **⚡ Thống Kê Nhanh 1-Chạm & Popup Phân Tích Toàn Diện (`MatchDeepPopupDialog` & iPhone Full-Screen Sheet):**
  - Hiển thị đầy đủ 100% thông tin trên mọi bảng (tự động xuống dòng & căn chỉnh độ rộng cột thông minh, **không bị cắt chữ `...`**).
  - Chọn 1 trận xem ngay **6 ô Thống Kê Nhanh** (Kết quả 1X2 & Kèo kép, Bàn thắng & xG, BTTS & Tỉ số, **Phạt góc**, **Thẻ phạt & Trọng tài**, **Phong độ 4 tuyến cầu thủ & Báo chí**).
  - Click / Nháy đúp mở **Popup Phân Tích Chi Tiết** gồm 14 thị trường kèo, ma trận `6×6` (36 tỉ số), bảng 22 cầu thủ 4 tuyến + đổi Trọng tài trực tiếp, hội đồng 12 thuật toán, tin bài báo chí gốc và mô phỏng sân 2D 90 phút.
- **⚖️ Hội Đồng 14 Thuật Toán Xác Suất, Dòng Tiền Thị Trường & Tự Học Sửa Sai (`v4.0`):**
  1. Dixon-Coles xG-Regressed Poisson (Hồi quy bàn thắng may mắn về chất lượng cơ hội xG/SOT & tính ngày nghỉ thể lực)
  2. Berrar Pi-Rating Dual Home/Away (Vô địch Soccer Prediction Challenge Thế giới)
  3. UEFA-Tiered Dynamic Elo + Davidson Draw (Phân tầng chuẩn hệ số UEFA chống đội mới lên hạng/vòng loại nhảy vọt ảo)
  4. Skellam Goal-Difference Bessel $I_{|k|}$
  5. Karlis-Ntzoufras Diagonal-Inflated Bivariate Poisson
  6. Negative Binomial Overdispersion
  7. Glicko-2 Rating Volatility (`RD`)
  8. Schedule-Adjusted Bayesian EWMA Form & Head-to-Head (Chuẩn hóa phong độ theo sức mạnh đối thủ)
  9. 5-Zone Tactical Pitch Markov Chain
  10. 45-Nearest Historical Match Twins (`k-NN`)
  11. Multinomial Logistic Softmax ML (`L2`)
  12. Monte Carlo `10,000x` Match Engine
  13. **Shin (1993) De-Vigged Market & Smart-Money Consensus** (Khử biên lợi nhuận nhà cái từ Odds trực tiếp & bắt dòng tiền biến động từ mở kèo đến sát giờ đấu)
  14. **Walk-Forward Brier Self-Calibrating Meta-Stacker** (Tự chấm điểm sai số Brier trên 220 trận gần nhất để tăng trọng số mô hình đang chuẩn nhất & phát hiện **Vùng Nhạy Cảm Dễ Hòa / Draw-Zone**)
- **📰 Báo Chí Quốc Tế Tự Động Dịch Tiếng Việt & Đọc Toàn Bài Ngay Trong App:**
  - Tự động thu thập và **dịch sang Tiếng Việt** toàn bộ tiêu đề, tóm tắt và nội dung chi tiết từ **BBC Sport**, **Sky Sports**, **The Guardian**, **ESPN FC** cùng **VnExpress Thể Thao**, hỗ trợ chế độ đọc toàn văn Tiếng Việt / Song ngữ Việt–Anh ngay trong ứng dụng Desktop & iPhone.
