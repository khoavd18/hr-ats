# T50 — Gmail / Microsoft 365 OAuth2 (`XOAUTH2`) cho SMTP & IMAP

- **Spec:** [docs/specs/13-email-oauth2-zalo.md](../docs/specs/13-email-oauth2-zalo.md)
- **Migration:** Không cần (chỉ dùng biến môi trường và cache access token đã niêm phong trong Redis).
- **Trạng thái mặc định:** `SMTP_AUTH_MODE=password`, `IMAP_AUTH_MODE=password`.
- **Thành phần chính:**
  - Tổng quát hoá `seal_scoped_secret` / `open_scoped_secret` trong `src/backend/app/core/security.py` (giữ tương thích byte với `seal_reset_token` / `open_reset_token`).
  - Thêm `src/backend/app/email/oauth2.py` hỗ trợ `google_oauth2` và `microsoft_oauth2` qua endpoint ghim cứng (`follow_redirects=False`, `trust_env=False`), cache Encrypt-then-MAC trong Redis.
  - Tích hợp `XOAUTH2` (có thử lại 1 lần `force_refresh=True`) vào `src/backend/app/email/smtp.py` và `src/backend/app/email/inbound.py`.
  - Bổ sung kiểm tra `_check_email_oauth` trong `src/backend/app/scripts/preflight.py` và mẫu cấu hình trong `.env.prod.example`.
