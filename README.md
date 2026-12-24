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
- **⚖️ Hội Đồng 12 Thuật Toán Xác Suất & Học Máy Quốc Tế (`50% Linear + 50% Meta-LogOdds Pool`):**
  1. Dixon-Coles Bivariate Time-Decay
  2. Berrar Pi-Rating Dual Home/Away
  3. Dynamic Elo + Davidson Draw
  4. Skellam Goal-Difference Bessel $I_{|k|}$
  5. Karlis-Ntzoufras Diagonal-Inflated Bivariate Poisson
  6. Negative Binomial Overdispersion
  7. Glicko-2 Rating Volatility (`RD`)
  8. Bayesian EWMA Form & Head-to-Head
  9. 5-Zone Tactical Pitch Markov Chain
  10. 45-Nearest Historical Match Twins (`k-NN`)
  11. Multinomial Logistic Softmax ML (`L2`)
  12. Monte Carlo `10,000x` Match Engine
- **📰 Nhận Định Báo Chí Thể Thao Uy Tín Quốc Tế & Việt Nam:**
  - Tổng hợp tự động từ **BBC Sport**, **Sky Sports**, **The Guardian**, **ESPN FC** và **VnExpress Thể Thao**.
