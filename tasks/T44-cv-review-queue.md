# T44 · Hàng đợi CV cần kiểm tra

VERIFIED: người dùng duyệt cùng gói T41 ngày 2026-12-06, chỉ dùng CV giả trước.
Phụ thuộc T24, T29, T30 và bản sửa AppSec H1/H2 đã được duyệt. Spec 03, 04, 05,
07, 08, 10. Không thay đổi migration cũ; thêm revision sau schema hiện tại.

## Phạm vi

- Trang tiếng Việt liệt kê CV thất bại còn được phép truy cập, phân trang/lọc
  theo nguyên nhân. Thấy lỗi an toàn, xem file gốc và nội dung đã trích.
- HR được hiệu chỉnh văn bản và gửi xử lý lại có xác nhận, giữ file/hash/nguồn
  gốc; lưu người duyệt, thời điểm và revision. Không log nội dung hiệu chỉnh.
- Với email khớp danh tính: phải chỉ rõ ứng viên phù hợp và xác nhận thủ công;
  backend và worker đều kiểm quyền/current identity. Không có quyền xem ứng
  viên cũ thì không được cập nhật. Thay liên hệ sau duyệt không cấp quyền cập
  nhật sang người khác. Chặn lại khi người duyệt mất quyền hoặc tài khoản bị tắt.
- Văn bản hiệu chỉnh vẫn phải qua che PII/guard trước mọi adapter AI. Không
  thay đồng ý, thời hạn lưu đã hết hoặc hồi sinh người đã yêu cầu xóa.

## Tiêu chí nghiệm thu

1. Recruiter chỉ thấy file thuộc Job có quyền hoặc file riêng chưa gắn Job;
   admin/lead theo quyền hiện hành. Xóa/mất quyền phải loại khỏi list và detail.
2. Xem lỗi/preview, sửa văn bản, gửi lại → worker thật/FakeLLM → thành công hoặc
   trở lại hàng đợi với lỗi an toàn. Không có thao tác tự loại ứng viên.
3. Test DB thật chứng minh không cập nhật sai danh tính, không bỏ qua PII,
   không hồi sinh dữ liệu bị xóa, retry/delivery lặp không tạo bản ghi trùng.
4. Test giao diện/trình duyệt với CV giả; lint, typecheck, migration và test đạt.
