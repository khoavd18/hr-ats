# Spec 13 — Email OAuth2 `XOAUTH2` (T50) và Zalo OA / ZNS (T51)

Cả hai tính năng đều **tắt mặc định** (`SMTP_AUTH_MODE=password`, `IMAP_AUTH_MODE=password`, `ZALO_ZNS_ENABLED=false`).

## 1. Gmail / Google Workspace & Microsoft 365 OAuth2 (T50)

- **VERIFIED — Chế độ xác thực:**
  - `SMTP_AUTH_MODE`: `password` (mặc định) | `google_oauth2` | `microsoft_oauth2`.
  - `IMAP_AUTH_MODE`: `password` (mặc định) | `google_oauth2` | `microsoft_oauth2`.
  - Biến cấu hình dùng chung: `EMAIL_OAUTH_CLIENT_ID`, `EMAIL_OAUTH_CLIENT_SECRET` (`SecretStr`), `EMAIL_OAUTH_REFRESH_TOKEN` (`SecretStr`), `EMAIL_OAUTH_TENANT_ID` (mặc định `common`).
  - **Tách riêng theo kênh (T54, #118):** hỗ trợ thêm hai nhóm biến tuỳ chọn `SMTP_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN,TENANT_ID}` và `IMAP_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN,TENANT_ID}` (mỗi kênh chỉ dùng bộ riêng của mình nếu có bất kỳ biến nào khác rỗng, không trộn chéo; cho phép dùng đồng thời hai nhà cung cấp khác nhau như Google SMTP + Microsoft 365 IMAP, đồng thời tách cache key Redis theo kênh).
- **VERIFIED — Điểm cuối ghim cứng & chống SSRF:**
  - `google_oauth2`: `https://oauth2.googleapis.com/token`.
  - `microsoft_oauth2`: `https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token`, kiểm tra `tenant` bằng regex chặt `MICROSOFT_TENANT_PATTERN` (`common`, `organizations`, `consumers`, UUID chuẩn hoặc tên miền ASCII hợp lệ) cả ở `Settings` validator lẫn ở `token_endpoint()`.
  - Mọi yêu cầu HTTP dùng `httpx.Client(timeout=10.0, follow_redirects=False, trust_env=False)`.
- **VERIFIED (#118 — scope tối thiểu theo kênh):** khi dùng chung `EMAIL_OAUTH_*`, `microsoft_oauth2` gửi scope kết hợp `SMTP.Send IMAP.AccessAsUser.All offline_access`; khi cấu hình bộ riêng `SMTP_OAUTH_*` chỉ xin `SMTP.Send offline_access` và `IMAP_OAUTH_*` chỉ xin `IMAP.AccessAsUser.All offline_access`.
- **VERIFIED — Kiểm tra kết nối trực tiếp cho admin (T54):** `POST /api/v1/settings/operations/connections/{target}/test` (`target ∈ {smtp, imap, zalo}`, chỉ quyền `operations.view` của `admin`, giới hạn `10` lượt/phút/tài khoản, `Cache-Control: no-store`, ghi audit `operations.connection_test` chỉ có metadata). Kiểm tra SMTP dừng ở `NOOP` (không gửi thư), kiểm tra IMAP mở `select(..., readonly=True)` (không sửa cờ `\Seen`), kiểm tra Zalo chỉ xác thực token OA v4 (không gửi tin ZNS), chỉ trả mã lỗi ASCII cố định, gắn nút **Kiểm tra kết nối** trong tab **Cài đặt → Giám sát hệ thống**.
- **VERIFIED — Niêm phong token trong Redis:** tái sử dụng helper Encrypt-then-MAC (`HMAC-SHA256-CTR` + `HMAC-SHA256` tag) trong `app/core/security.py` (`seal_scoped_secret` / `open_scoped_secret`, giữ nguyên tương thích byte cho `seal_reset_token` / `open_reset_token`). Khóa domain tách riêng `hr-ats:email-oauth`; Redis key là SHA-256 của `(provider, tenant, client_id, user)`; TTL giới hạn trong `[30, 3300]` giây (`expires_in - 60`). Nếu Redis tạm lỗi sẽ fallback sang refresh trực tiếp.
- **VERIFIED — Bảo vệ giao thức `XOAUTH2`:** `build_xoauth2_string()` từ chối `\r`, `\n`, `\x00`, `\x01` và token dài > 8192 ký tự. `app/email/smtp.py` gửi `AUTH XOAUTH2 <base64>`, huỷ challenge `334` đúng chuẩn bằng lệnh rỗng và thử refresh lại tối đa 1 lần (`force_refresh=True`). `app/email/inbound.py` kiểm tra `_imap_credentials_ready()` không đòi `IMAP_PASSWORD` khi bật OAuth2 và gọi `mailbox.authenticate("XOAUTH2", ...)`. Toàn bộ cơ chế retry, giới hạn giờ, xác nhận gửi email của T23 và phân loại kênh / chặn `noreply` của T24/T49 được giữ nguyên.
- **VERIFIED — Vệ sinh lỗi & preflight:** `OAuth2TokenError` chỉ chứa mã lỗi cố định, không kèm secret hay nội dung phản hồi upstream (`raise ... from None`). `app/scripts/preflight.py` kiểm tra thiếu secret/giá trị mẫu `THAY-BANG-`, thiếu `SMTP_USER`/`IMAP_USER`, và bắt buộc `SMTP_TLS=true` (fail ở `prod`, warn ở `dev`/`test`).
- **NOT TESTED:** trao đổi token OAuth2 thật và đăng nhập SMTP/IMAP `XOAUTH2` trực tiếp vào Gmail / Google Workspace hoặc Microsoft 365 Exchange Online.

## 2. Zalo OA nội bộ HR & Zalo ZNS gửi ứng viên (T51)

> [!CAUTION]
> **Bắt buộc có xác nhận pháp chế** theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP và đăng ký mẫu ZNS đã được Zalo duyệt trước khi bật `ZALO_ZNS_ENABLED=true` trên production.

### 2a. Thông báo nội bộ HR qua Zalo OA (n8n)

- **VERIFIED:** tái sử dụng đúng nhóm sự kiện ký HMAC-SHA256 không chứa PII của T35/T39 (`cv.scored`, `application.stage_changed`, `interview.scheduled`, `interview.cancelled`, `task.overdue`), chỉ gắn liên kết `/applications/{id}` qua node `HrAtsNotification`.
- **VERIFIED:** thêm `HrAtsZaloOa.credentials.js`, `HrAtsZaloOa.node.js` (ghim cứng endpoint `https://openapi.zalo.me/v3.0/oa/message/cs`, `redirect: "error"`, kiểm tra định dạng `recipientUserId`, vệ sinh lỗi không lộ `access_token`) và template `automation/n8n/workflows/zalo-oa-notify.json` (`active: false`, `saveDataSuccessExecution: "none"`, `saveDataErrorExecution: "none"`).
- **ASSUMED (#119):** dùng endpoint tin nhắn CS v3 (`openapi.zalo.me/v3.0/oa/message/cs`); nhân sự HR cần quan tâm / tương tác với Zalo OA theo chính sách của Zalo.

### 2b. Tin nhắn mẫu Zalo ZNS tới ứng viên

- **VERIFIED — Tắt mặc định:** `ZALO_ZNS_ENABLED=false`; `POST /api/v1/zalo/messages/{id}/send` trả `409 INTEGRATION_DISABLED` khi tắt.
- **VERIFIED — Lưu trữ (`0025_zalo_zns_messages`):** hai bảng `zalo_templates` (mục đích hợp lệ: `cv_received`, `interview_invite`, `interview_reminder`, `offer_notice`, `rejection_notice`) và `zalo_messages` (`draft`, `queued`, `sent`, `failed`, `cancelled`, lưu `confirmed_by`, `confirmed_at`, `tracking_id` unique).
- **VERIFIED — API (`Cache-Control: no-store`):**
  - `GET /api/v1/zalo/templates` (người dùng đang hoạt động), `POST /api/v1/zalo/templates` (`201`), `PATCH /api/v1/zalo/templates/{template_id}` (`email_templates.manage`: `admin`/`lead`).
  - `GET /api/v1/applications/{application_id}/zalo-messages` (`job_candidates.view`).
  - `POST /api/v1/applications/{application_id}/zalo-messages` (`201`, `emails.send`): **luôn chỉ tạo bản nháp (`draft`)**, yêu cầu `candidate.consent_at IS NOT NULL` (`422 CONSENT_REQUIRED`), chuẩn hoá SĐT Việt Nam về `84xxxxxxxxx` (`422 INVALID_PHONE`), mẫu đang bật, và `set(template_data.keys()) == set(template.param_keys)` (mỗi giá trị 1–200 ký tự, không ký tự điều khiển).
  - `POST /api/v1/zalo/messages/{message_id}/send` (`202`, `emails.send`): yêu cầu `ZALO_ZNS_ENABLED=true`, kiểm tra lại quyền/đồng ý/mẫu/tham số, ghi nhận `confirmed_by`/`confirmed_at`, ghi audit `zalo.message_confirmed` chỉ có metadata (không SĐT, không giá trị tham số), commit DB trước khi đẩy task `send_zalo_message` (queue `email`) với tham số chỉ gồm `(message_id, tracking_id, scheduled_for)`.
  - `POST /api/v1/zalo/messages/{message_id}/cancel` (`emails.send`): huỷ `draft` hoặc `queued` trước khi gửi.
- **VERIFIED — Worker & Client (`app/workers/zalo.py`, `app/zalo/client.py`, `0026_integration_secrets`):** worker 2 pha với khoá `pg_advisory_xact_lock(230051)` kiểm tra trần giờ `ZALO_ZNS_RATE_LIMIT_PER_HOUR`, kiểm tra lại `zalo_zns_enabled`, `confirmed_by`, `tracking_id`, `scheduled_for`, quyền tài khoản xác nhận, SĐT khớp hồ sơ và `candidate.consent_at IS NOT NULL`, sau đó gọi HTTPS ngoài transaction/lock. OAuth v4 ghim `https://oauth.zaloapp.com/v4/oa/access_token`, gửi ZNS ghim `https://business.openapi.zalo.me/message/template`, `follow_redirects=False`, `trust_env=False`, đọc streaming giới hạn 64 KiB, retry 1 lần `force_refresh=True` khi gặp lỗi token `-124`. Access token niêm phong trong Redis; **refresh token xoay vòng (TTL 85 ngày) được niêm phong Encrypt-then-MAC lưu bền vững trong bảng PostgreSQL `integration_secrets` (`DbSecretStore`) song song với cache Redis**, khoá băm theo `(app_id, env_refresh)` nên vừa sống sót qua khởi động lại/flush Redis vừa tự bỏ bản cũ nếu vận hành nạp lại `ZALO_OA_REFRESH_TOKEN` mới trong `.env`. Tác vụ Celery Beat `recover_stuck_zalo_messages` chạy mỗi 300 giây tự chuyển các bản ghi kẹt ở `status="sending"` quá lease 5 phút sang `failed` (`ZALO_WORKER_TIMEOUT`) để HR kiểm tra và gửi lại.
- **ASSUMED (#119):** kho `integration_secrets` mã hoá ứng dụng bằng `SECRET_KEY` (Encrypt-then-MAC `v2:`) đủ bền vững cho triển khai Docker Compose chuẩn; trước khi bật `ZALO_ZNS_ENABLED=true` trên production vẫn bắt buộc có xác nhận pháp chế theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP và bộ mẫu ZNS đã được Zalo duyệt.
- **VERIFIED — Xoá dữ liệu T29:** `purge_candidate()` xoá sạch `to_phone`, `template_data`, `external_message_id`, `error_code`, `scheduled_for`, đặt `status="cancelled"` và `deleted_at=now`.
- **VERIFIED — Giao diện tiếng Việt:** thẻ tải lười `ZaloCompose` trong drawer hồ sơ ứng viên (xem trước tham số + bắt buộc `ConfirmDialog` trước khi gọi `/send`, ẩn form khi thiếu đồng ý) và tab **Mẫu Zalo** (`ZaloTemplatesSettings`) trong `/settings` cho `admin`/`lead`.
- **NOT TESTED:** gọi API Zalo OA v3, Zalo OAuth v4 và Zalo ZNS live.
