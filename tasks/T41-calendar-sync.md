# T41 · Đồng bộ lịch W3

Phụ thuộc T39/T40. VERIFIED: người dùng duyệt Google Calendar và kiểm thử bằng
CV giả ngày 2026-12-06. Spec: 03, 07, 08, 09, 10 và mục dưới đây.

## Phạm vi đã duyệt

- Đồng bộ một chiều ATS → một lịch Google riêng cho tuyển dụng qua W3 n8n.
- Tạo, đổi giờ/thời lượng/vòng và hủy lịch phỏng vấn; giữ nguyên stage khi hủy.
- Lịch Google chỉ có tiêu đề cố định, số vòng, thời gian và link hồ sơ ATS có
  đăng nhập. Không đưa CV, tên/email ứng viên, ghi chú hoặc danh sách người
  phỏng vấn tự do vào n8n/Google. Mời ứng viên vẫn qua email có xác nhận của ATS.
- Admin cấu hình OAuth Google trong credential mã hóa n8n; token ATS riêng có
  scope `calendar:sync`, kiểm quyền Job của tài khoản bảo trợ ở mỗi request.
- Tùy chọn tạo Google Meet; chỉ nhận link `https://meet.google.com/...` hợp lệ.
- ASSUMED: dùng lịch riêng cho ATS; không nhập lịch cá nhân ngược vào hệ thống.
  Không sửa sự kiện Google không mang định danh ATS. Chưa kết nối tài khoản thật.

## Tiêu chí nghiệm thu

1. Tạo/sửa/hủy ghi outbox cùng transaction; payload chỉ gồm UUID và revision.
2. W3 kiểm HMAC, chống tạo trùng bằng ID Google tất định, kiểm revision và ETag
   để một lần gửi cũ không ghi đè lần mới. Retry sau timeout không tạo thêm lịch.
3. Service token hết hạn/thu hồi/sai scope, người ngoài Job và callback cũ bị
   từ chối hoặc không làm thay đổi trạng thái mới. Xóa hồ sơ gỡ link/lịch,
   callback muộn không thể khôi phục link. Không đổi dữ liệu tuyển dụng.
4. HR thấy trạng thái đồng bộ, link Meet nếu có và nút gửi lại trong hồ sơ;
   admin bật/tắt/gửi thử ở Cài đặt → Tích hợp.
5. API PostgreSQL thật, Google HTTP mô phỏng, test node/workflow và trình duyệt
   dùng dữ liệu giả; lint/typecheck/migration/test đạt. Google thật: NOT TESTED
   cho tới khi vận hành cấu hình OAuth, lịch đích và chủ động chạy thử.
