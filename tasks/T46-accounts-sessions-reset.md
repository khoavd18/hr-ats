# T46 · Tài khoản đa thiết bị và đặt lại mật khẩu

## Mục tiêu
Giải quyết các thao tác tài khoản thiết yếu khi vận hành thực tế:
1. Đăng nhập đồng thời nhiều thiết bị (tối đa 10 phiên/tài khoản), xem danh sách thiết bị và đăng xuất từ xa từng phiên hoặc toàn bộ.
2. Quên mật khẩu qua email (chống dò email, token dùng một lần 30 phút lưu HMAC-SHA256) và trang tự đổi mật khẩu `/account` cho mọi vai trò.
3. Quản trị viên đặt lại mật khẩu cho tài khoản khác (gỡ khoá tạm, thu hồi toàn bộ phiên cũ, ghi `audit_log`).

## Spec cần đọc
- `docs/specs/03-api.md` (Auth & user, Contract T04 và T46)
- `docs/specs/07-security-privacy.md`
- `docs/specs/08-testing-quality.md`

## Tiêu chí nghiệm thu
- Migration additive `0018_sessions_password_reset` upgrade/downgrade sạch và khớp model (`compare_metadata == []`).
- Hai thiết bị đăng nhập cùng tài khoản hoạt động độc lập; đăng xuất hoặc xoay refresh token trên thiết bị này không làm đăng xuất thiết bị khác; gửi lại refresh token đã xoay lập tức thu hồi phiên bị lộ.
- Quên mật khẩu không lộ tồn tại email, gửi email chứa liên kết dùng một lần 30 phút, không lưu token thô vào DB/log; đặt lại mật khẩu thành công thu hồi mọi phiên và mở khoá tài khoản.
- Admin đặt lại mật khẩu cho tài khoản khác (bị chặn tự đặt lại cho mình), ghi audit log, phủ ma trận phân quyền `test_permission_matrix.py`.
- Giao diện tiếng Việt đầy đủ qua `vi.ts`: `/forgot-password`, `/reset-password`, `/account`, và hộp thoại đặt lại mật khẩu trong Cài đặt → Người dùng.
