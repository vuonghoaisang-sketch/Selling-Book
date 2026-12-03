# Checklist kiểm thử BS-19B (Frontend)

Người thực hiện: Nhân (ThienNhan88) | Reviewer: Sang | Branch: test/bs-19b-frontend-functional

Ký hiệu kết quả: ĐẠT / LỖI / GHI NHẬN / CHƯA TEST

## A. Khách hàng
| Mã | Trường hợp | Mong đợi | Kết quả | Ghi chú |
|---|---|---|---|---|
| A1 | Mở Trang chủ | Lời chào và 3 sách nổi bật (dữ liệu tĩnh) | | |
| A2 | Bấm "Xem tất cả sách" | Chuyển sang trang Sách | | |
| A3 | Trang Sách khi đang tải | "Đang tải danh sách sách..." | | |
| A4 | Trang Sách có dữ liệu | Lưới sách từ database | | |
| A5 | Trang Sách khi database trống | "Chưa có sách nào trong cửa hàng." | | |
| A6 | Trang Sách khi Backend tắt | Thông báo lỗi tải danh sách | | |
| A7 | Bấm "Xem chi tiết" | Mở đúng sách | | |
| A8 | Chi tiết sách hết hàng | Nút "Hết hàng" bị khóa | | |
| A9 | Chi tiết sách không tồn tại | "Không tìm thấy sách này." | | |
| A10 | Bấm "Quay lại danh sách" | Về trang Sách | | |
| A11 | Bấm F5 ở trang bất kỳ | Ghi nhận hành vi (dự kiến về Trang chủ) | | |

## B. Giỏ hàng
| Mã | Trường hợp | Mong đợi | Kết quả | Ghi chú |
|---|---|---|---|---|
| B1 | Thêm sách lần đầu | "Đã thêm...", menu tăng | | |
| B2 | Thêm cùng sách lần nữa | "Đã tăng số lượng..." | | |
| B3 | Thêm khi đã đạt tồn kho | "Đã đạt số lượng tối đa" | | |
| B4 | Thêm sách hết hàng | Nút bị khóa | | |
| B5 | Bấm "+" | Tăng, khóa khi đạt tồn kho | | |
| B6 | Bấm "-" | Giảm, khóa ở mức 1 | | |
| B7 | Bấm "Xóa" | Dòng biến mất (không hỏi xác nhận) | | |
| B8 | Tổng số lượng, tổng tiền | Đúng, định dạng 55.000đ | | |
| B9 | Tải lại trang (F5) | Giỏ hàng còn nguyên | | |
| B10 | Giỏ hàng trống | "Giỏ hàng của bạn đang trống." | | |
| B11 | Dữ liệu hỏng trong localStorage | Không crash | | |

## C. Đặt hàng
| Mã | Trường hợp | Mong đợi | Kết quả | Ghi chú |
|---|---|---|---|---|
| C1 | Checkout khi giỏ trống | "Giỏ hàng trống, chưa có sách để đặt." | | |
| C2 | Bỏ trống cả 3 ô | 3 lỗi, không gửi request | | |
| C3 | Họ tên/địa chỉ chỉ có khoảng trắng | Báo lỗi | | |
| C4 | SĐT sai định dạng | "Số điện thoại không hợp lệ" | | |
| C5 | SĐT hợp lệ (có khoảng trắng, dấu chấm, +84) | Được chấp nhận | | |
| C6 | Gõ lại vào ô đang lỗi | Lỗi ô đó biến mất | | |
| C7 | Đặt thành công 1 sách | Mã đơn, tổng tiền, giỏ về 0, request không chứa giá | | |
| C8 | Đặt thành công nhiều sách | Như C7, tổng tiền đúng | | |
| C9 | Thất bại do vượt tồn kho (409) | Hiện lỗi, giỏ giữ nguyên | | |
| C10 | Đặt khi Backend tắt | "Không thể kết nối Backend...", giỏ giữ nguyên | | |
| C11 | Bấm xác nhận liên tục | Chỉ 1 request | | |
| C12 | Đơn xuất hiện trong Admin | Khớp, tồn kho giảm | | |
| C13 | Tóm tắt đơn và nút "Quay lại giỏ hàng" | Khớp giỏ, quay về giỏ | | |

## D. Admin
| Mã | Trường hợp | Mong đợi | Kết quả | Ghi chú |
|---|---|---|---|---|
| D1 | Vào Quản trị khi chưa đăng nhập | Hiện form đăng nhập | | |
| D2 | Đăng nhập bỏ trống | "Vui lòng nhập đầy đủ..." | | |
| D3 | Sai mật khẩu | "Tên đăng nhập hoặc mật khẩu không đúng." | | |
| D4 | Đăng nhập đúng | Thấy 2 tab và tên Admin | | |
| D5 | Hiện/Ẩn mật khẩu | Đổi kiểu hiển thị | | |
| D6 | F5 sau đăng nhập | Về Trang chủ, vào lại vẫn đăng nhập | | |
| D7 | Đăng xuất | Về form đăng nhập | | |
| D8 | Danh sách sách | Khớp database | | |
| D9 | Thêm sách hợp lệ | Thông báo thành công | | |
| D10 | Validation thêm sách (giá trị biên) | Báo lỗi hợp lý | | |
| D11 | Sửa sách | Cập nhật đúng | | |
| D12 | Xóa sách: xác nhận, Hủy, Escape, bấm ngoài | Hoạt động đúng | | |
| D13 | Xóa sách đã nằm trong đơn | Thông báo 409 | | |
| D14 | Danh sách đơn hàng (có dữ liệu và trống) | Đơn mới nhất lên đầu | | |
| D15 | Xem chi tiết đơn | Thông tin đúng | | |
| D16 | Chuyển trạng thái tuần tự đến "Đã giao" | Nhãn và nút đổi đúng | | |
| D17 | Hủy đơn | Có xác nhận, tồn kho được hoàn | | |
| D18 | Đơn đã giao/đã hủy | Không còn nút chuyển trạng thái | | |
| D19 | Đăng xuất từ tab Quản lý đơn hàng | Ghi nhận: không có nút | | |

## E. Giao diện
| Mã | Nội dung | Kết quả | Ghi chú |
|---|---|---|---|
| E1 | Loading, empty, error ở BookList, BookDetail, Admin | | |
| E2 | Nút bấm, liên kết, trạng thái disabled | | |
| E3 | Tên sách/mô tả rất dài có bị tràn không | | |
| E4 | Responsive 1920, 1366, 768, 375 px | | |
| E5 | Bảng Admin và hộp thoại trên màn hình nhỏ | | |
| E6 | Console có lỗi hoặc cảnh báo đỏ không | | |

## Lỗi phát hiện
| STT | Mô tả | Cách tái hiện | Ảnh | Mức độ |
|---|---|---|---|---|
| | | | | |

## Điểm ghi nhận từ khảo sát code (cần kiểm chứng)
1. Không có router: F5 về Trang chủ, URL không đổi.
2. Trang chủ dùng dữ liệu tĩnh, card không có nút, có thể lệch database.
3. Nút "Xóa" trong giỏ không hỏi xác nhận.
4. BookList/BookDetail không có nút "Thử lại" khi lỗi.
5. Test số 9 trong orders.test.js kiểm tra hàm tự viết, không phải Checkout.jsx.
6. Không có nút Đăng xuất ở tab Quản lý đơn hàng.
7. useEffect của AdminDashboard phụ thuộc onLogout, có thể gọi lại API.
8. Validation Admin chỉ báo từng lỗi một.
9. Thông báo lỗi Admin Orders là câu cố định.
10. Thông báo 409 của adminBooks.js chỉ nói về xóa sách.
