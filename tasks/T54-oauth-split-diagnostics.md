# T54 — Tách cấu hình OAuth2 riêng cho SMTP & IMAP (#118) và nút Kiểm tra kết nối cho admin

## Mục tiêu
1. **Tách cấu hình OAuth2 riêng cho SMTP & IMAP (#118 — 100% tương thích ngược):**
   - Bổ sung hai nhóm biến tuỳ chọn `SMTP_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN,TENANT_ID}` và `IMAP_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN,TENANT_ID}` trong `app/core/config.py` và `.env.prod.example`, giữ nguyên fallback về bộ dùng chung `EMAIL_OAUTH_*` khi không khai báo bộ riêng.
   - Cho phép kết hợp 2 nhà cung cấp khác nhau (ví dụ Gmail `google_oauth2` cho SMTP + Microsoft 365 `microsoft_oauth2` cho IMAP) khi có bộ thông tin riêng; tiếp tục từ chối khi cả hai kênh khác nhà cung cấp cùng dùng chung một bộ `EMAIL_OAUTH_*`.
   - Áp dụng nguyên tắc quyền tối thiểu cho scope Microsoft 365 (`SMTP.Send` riêng cho SMTP, `IMAP.AccessAsUser.All` riêng cho IMAP khi dùng bộ riêng) và tách khóa cache Redis theo kênh (`scope_tag`).
   - Cập nhật `preflight._check_email_oauth()` kiểm tra độc lập từng kênh SMTP và IMAP.
2. **Nút "Kiểm tra kết nối" (SMTP / IMAP / Zalo) ngay trong `/settings` cho admin:**
   - Endpoint `POST /api/v1/settings/operations/connections/{target}/test` (`target ∈ {smtp, imap, zalo}`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`):
     - Chỉ cho `admin` (`authorize(actor, "operations.view")`), giới hạn `10` lượt/phút/tài khoản qua Redis (`check_limit`), ghi audit metadata `operations.connection_test`.
     - Chỉ đọc cấu hình từ `Settings` phía server (không nhận host/URL/mật khẩu từ client, chống SSRF), chỉ trả mã lỗi ASCII cố định (không lộ mật khẩu, token hay nội dung phản hồi gốc).
     - Kiểm tra không tác dụng phụ: SMTP chạy `NOOP` (không gửi thư), IMAP chạy `select(..., readonly=True)` (không sửa cờ `\Seen`), Zalo chỉ kiểm tra token OA v4 (không gửi tin ZNS).
   - Giao diện `ConnectionDiagnosticsCard` gắn trong tab **Cài đặt → Giám sát hệ thống** (chỉ `admin`, tiếng Việt rõ ràng, không dùng từ kỹ thuật nội bộ).

## Tiêu chí hoàn tất (DoD)
- Không thêm migration DB (giữ nguyên head `0026_integration_secrets`).
- Endpoint mới được đăng ký đầy đủ trong `tests/api/test_permission_matrix.py`.
- `ruff format --check`, `ruff check`, `mypy app`, `tests/unit/test_email_oauth2.py`, `tests/api/test_t54_connection_diagnostics.py`, `test_permission_matrix.py` đạt.
- Frontend `eslint --max-warnings=0`, `prettier --check`, `typecheck`, Vitest (gồm `operations-settings.test.tsx` và `i18n-usage.test.ts`), `next build` đạt.
