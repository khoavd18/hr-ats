# Spec 13 — Email OAuth2 `XOAUTH2` (T50) và Zalo OA / ZNS (T51)

Cả hai tính năng đều **tắt mặc định** (`SMTP_AUTH_MODE=password`, `IMAP_AUTH_MODE=password`, `ZALO_ZNS_ENABLED=false`).

## 1. Gmail / Google Workspace & Microsoft 365 OAuth2 (T50)

- **VERIFIED — Chế độ xác thực:**
  - `SMTP_AUTH_MODE`: `password` (mặc định) | `google_oauth2` | `microsoft_oauth2`.
  - `IMAP_AUTH_MODE`: `password` (mặc định) | `google_oauth2` | `microsoft_oauth2`.
  - Biến cấu hình dùng chung: `EMAIL_OAUTH_CLIENT_ID`, `EMAIL_OAUTH_CLIENT_SECRET` (`SecretStr`), `EMAIL_OAUTH_REFRESH_TOKEN` (`SecretStr`), `EMAIL_OAUTH_TENANT_ID` (mặc định `common`).
- **VERIFIED — Điểm cuối ghim cứng & chống SSRF:**
  - `google_oauth2`: `https://oauth2.googleapis.com/token`.
  - `microsoft_oauth2`: `https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token`, kiểm tra `tenant` bằng regex chặt `MICROSOFT_TENANT_PATTERN` (`common`, `organizations`, `consumers`, UUID chuẩn hoặc tên miền ASCII hợp lệ) cả ở `Settings` validator lẫn ở `token_endpoint()`.
  - Mọi yêu cầu HTTP dùng `httpx.Client(timeout=10.0, follow_redirects=False, trust_env=False)`.
- **ASSUMED (#118):** `microsoft_oauth2` gửi scope `https://outlook.office365.com/SMTP.Send https://outlook.office365.com/IMAP.AccessAsUser.All offline_access`. Nếu tổ chức chỉ bật SMTP hoặc tách 2 app registration riêng cho SMTP/IMAP, sẽ tách cặp biến ở pha sau.
- **VERIFIED — Niêm phong token trong Redis:** tái sử dụng helper Encrypt-then-MAC (`HMAC-SHA256-CTR` + `HMAC-SHA256` tag) trong `app/core/security.py` (`seal_scoped_secret` / `open_scoped_secret`, giữ nguyên tương thích byte cho `seal_reset_token` / `open_reset_token`). Khóa domain tách riêng `hr-ats:email-oauth`; Redis key là SHA-256 của `(provider, tenant, client_id, user)`; TTL giới hạn trong `[30, 3300]` giây (`expires_in - 60`). Nếu Redis tạm lỗi sẽ fallback sang refresh trực tiếp.
- **VERIFIED — Bảo vệ giao thức `XOAUTH2`:** `build_xoauth2_string()` từ chối `\r`, `\n`, `\x00`, `\x01` và token dài > 8192 ký tự. `app/email/smtp.py` gửi `AUTH XOAUTH2 <base64>`, huỷ challenge `334` đúng chuẩn bằng lệnh rỗng và thử refresh lại tối đa 1 lần (`force_refresh=True`). `app/email/inbound.py` kiểm tra `_imap_credentials_ready()` không đòi `IMAP_PASSWORD` khi bật OAuth2 và gọi `mailbox.authenticate("XOAUTH2", ...)`. Toàn bộ cơ chế retry, giới hạn giờ, xác nhận gửi email của T23 và phân loại kênh / chặn `noreply` của T24/T49 được giữ nguyên.
- **VERIFIED — Vệ sinh lỗi & preflight:** `OAuth2TokenError` chỉ chứa mã lỗi cố định, không kèm secret hay nội dung phản hồi upstream (`raise ... from None`). `app/scripts/preflight.py` kiểm tra thiếu secret/giá trị mẫu `THAY-BANG-`, thiếu `SMTP_USER`/`IMAP_USER`, và bắt buộc `SMTP_TLS=true` (fail ở `prod`, warn ở `dev`/`test`).
- **NOT TESTED:** trao đổi token OAuth2 thật và đăng nhập SMTP/IMAP `XOAUTH2` trực tiếp vào Gmail / Google Workspace hoặc Microsoft 365 Exchange Online.
