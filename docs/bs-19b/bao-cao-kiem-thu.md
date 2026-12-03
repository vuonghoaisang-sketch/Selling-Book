# Báo cáo kiểm thử BS-19B – Frontend

Người thực hiện: Nhân (ThienNhan88) | Reviewer: Sang | Branch: test/bs-19b-frontend-functional | Ngày: 02–03/12/2026

## 1. Môi trường
- Windows 11, Node v26.13.1, npm 11.20.0, Python 3.15.2, Docker Desktop (PostgreSQL 17).
- Backend Flask cổng 5000, Frontend Vite cổng 5173 (proxy /api), kiểm thử tích hợp với API và database thật.
- Dữ liệu: 6 sách seed, tài khoản Admin test, 8 đơn hàng test.

## 2. Tổng kết
| Nhóm | Kết quả |
|---|---|
| A. Khách hàng | Đạt (A5 chưa test; A9 giao diện chỉ test qua API) |
| B. Giỏ hàng | Đạt toàn bộ |
| C. Đặt hàng | Đạt; có 1 lỗi hiển thị (mục 4) |
| D. Admin | Đạt toàn bộ (D19 ghi nhận thiếu nút Đăng xuất ở tab đơn hàng) |
| E. Giao diện | Đạt một phần; có 1 lỗi tràn nội dung |

## 3. Kết quả chi tiết
### A. Khách hàng
- A1, A2, A3, A4, A6, A7, A10: ĐẠT. A4: 6 sách từ database. A6: Backend tắt hiện "Không thể tải danh sách sách. Vui lòng thử lại sau." (không có nút Thử lại).
- A8: ĐẠT theo xác nhận của người test (không ảnh). A9: API trả 404; giao diện chưa test.
- A11: GHI NHẬN: F5 quay về Trang chủ, URL không đổi (ứng dụng không dùng router).
- A5: CHƯA TEST.
### B. Giỏ hàng
- B1, B2, B3, B5, B6, B8, B9, B10, B11: ĐẠT (thêm, tăng, đạt tồn kho, tổng tiền 189.000đ, lưu sau F5, giỏ trống, localStorage hỏng không làm vỡ trang).
- B4: ĐẠT theo xác nhận. B7: GHI NHẬN: xóa ngay, không hỏi xác nhận.
### C. Đặt hàng
- C2, C3, C4, C5, C6, C13: ĐẠT. Validation chặn gửi request khi dữ liệu sai; SĐT chấp nhận 0901234567, 0901 234 567, 090.123.4567, +84901234567.
- C7, C8: ĐẠT. POST /api/orders trả 201, hiện mã đơn và tổng tiền, giỏ về 0. Payload chỉ có book_id và quantity, không có giá.
- C9: ĐẠT. Vượt tồn kho hiện lỗi từ Backend, giỏ giữ nguyên.
- C10: ĐẠT (theo mô tả). C11: ĐẠT, chỉ 1 request dù bấm nhiều lần.
- C12: ĐẠT. Đơn xuất hiện đủ trong Admin, mã đơn #1–#8 liên tục. Đơn #2 và #3 trùng nội dung do người test đặt hai lần, không phải lỗi.
- C1: chỉ ghi nhận qua đọc code (không có đường vào bằng giao diện).
### D. Admin
- D1, D2, D3, D4, D5, D8: ĐẠT.
- D9, D10, D11: ĐẠT theo xác nhận. D12, D13: ĐẠT (xóa thành công; sách đã có trong đơn báo không thể xóa).
- D14, D15, D16, D17, D18: ĐẠT. D17: tồn kho Đắc Nhân Tâm tăng 23 → 24 sau khi hủy đơn.
- D19: GHI NHẬN: tab Quản lý đơn hàng không có nút Đăng xuất.
- D6: ĐẠT. F5 quay về Trang chủ (không có router), bấm Quản trị vẫn vào thẳng khu quản lý nhờ session cookie.
- D7: ĐẠT (theo xác nhận của người test). Đăng xuất về form đăng nhập, vào lại phải đăng nhập.
- D18: ĐẠT. Đơn Đã giao (#8) và Đã hủy (#7) không còn nút chuyển trạng thái, hiện dòng 'Đơn hàng đã ở trạng thái kết thúc, không thể thay đổi.' (images/D18-da-giao.jpg, images/D18-da-huy.jpg).
### E. Giao diện
- E4 ở 375px: Trang chủ, Sách, Giỏ hàng, Đặt hàng, Admin sách, Admin đơn hàng: ĐẠT, không tràn ngang; bảng Admin chuyển thành thẻ (E5 một phần).
- E3: LỖI (mục 4). E6: Console chỉ có 401 của /api/auth/me khi chưa đăng nhập (GHI NHẬN).
- CHƯA TEST: E5 hộp thoại xóa ở 375px, E4 ở 768px, E4 Chi tiết sách.

## 4. Lỗi và ghi nhận (không sửa, báo Leader tạo Issue riêng)
| STT | Mô tả | Cách tái hiện | Ảnh | Mức độ |
|---|---|---|---|---|
| 1 | Thông báo "Đặt hàng thành công" bị giãn cách rộng giữa "Mã đơn hàng", mã, "Tổng tiền", số tiền | Đặt hàng thành công | images/C7-dathangthanhcong.jpg | Thấp |
| 2 | Tên sách dài không dấu cách tràn khung ở Giỏ hàng và Admin Quản lý sách (375px) | Admin thêm sách tên ~50 ký tự "a" liền, thêm vào giỏ, mở ở 375px | images/E3-tendaigiohang.jpg, images/E3-tendaiadmin.jpg | Thấp–Trung bình |
| 3 | Thông báo thêm giỏ hàng đè lên menu ở 375px trong 3 giây | Thêm sách vào giỏ ở 375px | images/E4-375-thong-bao-de-menu.png.jpg | Thấp |
| 4 | Trang chủ dùng dữ liệu tĩnh, giá lệch database (Số Đỏ 65.000đ so với 68.000đ), có sách không có trong database (Tắt Đèn) | So sánh Trang chủ và trang Sách | | Trung bình |
| 5 | Console có lỗi đỏ 401 /api/auth/me khi chưa đăng nhập (xử lý đúng, chỉ nhiễu) | Mở F12 | | Thấp |
| 6 | npm audit: 1 lỗ hổng critical ở cross-spawn (phụ thuộc dev). Không chạy audit fix | npm install | | Cần xem xét |

Ghi nhận hành vi khác: F5 về Trang chủ, không router; Trang chủ card không có nút; nút Xóa giỏ không xác nhận; Danh sách và Chi tiết sách không có nút Thử lại; menu 375px bẻ chữ thành 2 dòng.

## 5. Tests, lint, build
- node --test tests/: 22 test, 22 pass, 0 fail (9 test cũ orders.test.js + 13 test mới tests/cart.test.js). Dự án chưa có script npm test.
- npm run lint: không có lỗi.
- npm run build: thành công (34 modules, 254ms).
- Lưu ý: test cũ số 9 kiểm tra hàm tự viết trong file test, không phải Checkout.jsx.

## 6. Đề xuất cho BS-20
Sửa lỗi 1–3; thêm overflow-wrap cho tên dài; Trang chủ lấy sách từ API; thêm nút Thử lại khi lỗi tải; thêm nút Đăng xuất ở tab đơn hàng; thêm router (URL và nút Back); tăng kích thước nút +/- trên mobile; rút gọn menu ở màn hình nhỏ; xác nhận khi xóa khỏi giỏ.
