# Review độc lập & Hardening — T43, T42, T50, T51

- **Ngày:** 2026-12-11
- **Phạm vi:** diff `main..task/T51-zalo-oa-zns` (`1f3e594..da36399`)
- **Người rà soát:** 2 subagent read-only độc lập (*Integration Security Reviewer* và *Privacy and Fullstack Reviewer 2*).
- **Trạng thái sau vá:** **1/1 `BLOCKER` đã đóng**, **11/11 `MAJOR` đã đóng**, cùng các `MINOR` rủi ro cao.

## 1. BLOCKER (1/1 đã đóng)

| ID | Vị trí | Mô tả (`VERIFIED`) | Khắc phục |
|---|---|---|---|
| B1 | `src/backend/app/services/dedupe.py:21,74` | `save_candidate()` chỉ bật `IdentityConflict(unverified=True)` cho `CandidateSource.email`, bỏ sót `CandidateSource.form`; CV nộp từ form công khai mang email/SĐT của ứng viên có sẵn có thể tự gộp, ghi đè hồ sơ/thời hạn lưu và giả mạo `consent_at`/`consent_note` mở khoá Zalo ZNS. | Mở rộng điều kiện sang `source in {CandidateSource.email, CandidateSource.form}` và khái quát thông điệp tiếng Việt. Thêm test hồi quy `test_form_intake_existing_candidate_requires_hr_identity_review`. |

## 2. MAJOR (11/11 đã đóng)

| ID | Vị trí | Mô tả (`VERIFIED`) | Khắc phục |
|---|---|---|---|
| M1 | `src/backend/app/services/privacy.py` | `purge_candidate()` chưa xoá `ZaloMessage.tracking_id` về `NULL`. | Bổ sung `tracking_id=None` trong `purge_candidate()` và kiểm tra trong `test_zalo_zns.py`. |
| M2 | `src/backend/app/workers/zalo.py`, `app/services/zalo.py`, `app/models/zalo.py`, `0025_zalo_zns_messages.py` | `send_zalo_message` giữ `pg_advisory_xact_lock(230051)` cùng row lock xuyên suốt HTTP outbound tới Zalo; thứ tự khoá ngược `ZaloMessage -> Candidate`. | Tách worker 2 pha: claim `status='sending'` (tính cả lease 5 phút vào trần giờ) với thứ tự khoá thống nhất `Application -> Candidate -> ZaloMessage`, gọi `send_template()` ngoài transaction/lock, rồi finalize `sent`/`failed` có kiểm tra `deleted_at IS NULL`. So khớp `scheduled_for` theo UTC và xoá `scheduled_for=None` ở trạng thái kết thúc. |
| M3 | `src/backend/app/models/zalo.py`, `0025_zalo_zns_messages.py` | Thiếu partial index cho truy vấn đếm trần giờ trên `zalo_messages`. | Thêm `ix_zalo_messages_rate_window (status, sent_at, updated_at) WHERE status IN ('sent', 'sending')` và constraint HITL `ck_zalo_messages_confirmed`. |
| M4 | `src/backend/app/services/form_intake.py` | Chống trùng SHA-256 âm thầm bỏ qua `job_id` khác và bằng chứng đồng ý mới khi khớp CV từ nguồn/Job khác, đồng thời ghi `consent_version` đầu vào vào audit. | Trả `409 DUPLICATE_CV` nếu `existing.source != CandidateSource.form` hoặc `existing.job_id != job_id`; ghi `consent_persisted` và `existing.intake_consent_version` chính xác vào `audit_logs.details`. |
| M5 | `src/frontend/src/components/zalo-compose.tsx`, `candidate-profile.tsx`, `src/app/applications/[id]/page.tsx` | `toPhone` khởi tạo 1 lần qua `useState(phone ?? "")` bị cũ sau khi sửa SĐT ứng viên; thiếu `key` trên `<CandidateProfile>` và `<ZaloCompose>`. | Gắn `key={id}` / `key={applicationId}` và đọc trực tiếp SĐT đã lưu trên hồ sơ từ props (đồng bộ với ràng buộc `PHONE_MISMATCH` phía backend). |
| M6 | `automation/n8n/nodes/HrAtsJobPublishing.node.js`, `HrAtsCvIntake.node.js`, `HrAtsZaloOa.node.js` | Dùng global `fetch` trong `execute()` bỏ qua `N8N_SSRF_PROTECTION_ENABLED` của `this.helpers.httpRequest`; `validateOrigin()` chấp nhận HTTPS nội bộ/IP và thiếu kiểm tra `atsint_` / bắt lỗi cố định. | Dùng wrapper `this.helpers.httpRequest` (`disableFollowRedirect: true`, `timeout: 10000`) trong `execute()` của cả 3 node; kiểm tra `atsint_` trong `execute()`; bắt buộc `rawTarget` qua `sanitizePublicHttpsUrl()` (trừ flag loopback dành riêng cho unit test); kiểm `event_type === "job.publication_changed"`; chuyển lỗi mạng kênh thành receipt `CHANNEL_NETWORK_ERROR`. |
| M7 | `src/backend/app/core/config.py`, `app/email/smtp.py` | Chưa chặn SMTP `XOAUTH2` không bật TLS ngay tại `Settings` (`prod`) và `_authenticate_xoauth2()` (ngoài loopback). | Chặn `app_env == "prod" and smtp_auth_mode != "password" and not smtp_tls` trong `Settings` validator và chặn `SMTPAuthenticationError(530, ...)` cho host ngoài loopback trong `_authenticate_xoauth2()`. |
| M8 | `src/backend/app/email/inbound.py` | Callback `_respond` gửi lại Bearer token khi server trả continuation challenge lỗi, và `imaplib.IMAP4.authenticate()` ném `imaplib.IMAP4.error` làm nhánh retry `force_refresh=True` không bao giờ chạy. | Đặt cờ `sent` chỉ gửi token 1 lần rồi trả `b""` cho challenge tiếp theo; bắt `imaplib.IMAP4.abort` (thoát ngay) và `imaplib.IMAP4.error` (thử lại 1 lần `force_refresh=True`). |
| M9 | `src/backend/app/email/oauth2.py`, `app/zalo/client.py`, 3 node n8n | Đọc phản hồi HTTP không giới hạn byte, thiếu `Accept-Encoding: identity` và deadline tổng thời gian (cộng thêm lỗi khi JSON là `null` trong n8n). | Chuyển sang streaming đọc `iter_raw()` giới hạn `64 KiB` (backend; `256 KiB` cho snapshot W7) kèm `Accept-Encoding: identity`, `monotonic()` deadline / `AbortSignal.timeout(10_000)` và kiểm tra plain object. |
| M10 | `automation/n8n/nodes/HrAtsCvIntake.node.js` | Dữ liệu form không tin cậy ghi đè `consentVersion` và `sourceForm` do vận hành ghim trong credential. | Đảo thứ tự ưu tiên sang `credential.consentVersion || meta?.consent_version` và `credential.sourceForm || meta?.source_form`. |
| M11 | `src/backend/app/schemas/publications.py`, `automation/n8n/nodes/HrAtsJobPublishing.node.js` | Khác biệt parser URL và dạng IPv4 bát phân/thập lục phân/rút gọn (`\`, `0177.0.0.1`, `0x7f.0.0.1`, `127.1`, `sub.localhost`, port `0`/không hợp lệ) vượt qua kiểm tra `external_url` HTTPS công khai. | Từ chối `\`, kiểm tra `port` hợp lệ và khác `0`, chặn `localhost`/`.localhost`/`.local`/`.internal`, áp regex tên miền LDH ASCII có nhãn TLD hợp lệ và trả `parsed.href` ở phía n8n. |

## 3. Hardening bổ sung (`MINOR` đã xử lý trong cùng lượt)
- Chặn `consent_version` và `source_form` bằng regex `^[A-Za-z0-9._-]{1,64}$` để không thể ghi nhầm PII vào `audit_logs`; từ chối field multipart trùng và nhiều header `Idempotency-Key` trong `app/api/integrations.py`; thêm `CvFile.deleted_at.is_(None)` ở `form_intake._dispatch_or_fail()`.
- Ràng buộc `to_phone` của Zalo ZNS phải khớp SĐT đã lưu trên hồ sơ ứng viên (`422 PHONE_MISMATCH`) ở tạo nháp, xác nhận gửi và worker.
- Chặn trộn `google_oauth2` với `microsoft_oauth2` trong `Settings` và `preflight.py`; bổ sung `_check_zalo_zns` vào `preflight.py`.
- Gia cố `zalo/client.py` (kiểm tra secret/token là ASCII in được, chặn `bool`/`OverflowError` ở `expires_in`, thử lại 1 lần `force_refresh=True` khi gặp mã lỗi token `-124`).
- Gia cố `seal_scoped_secret`/`open_scoped_secret` (chống framing mơ hồ bằng `v2:` kèm độ dài AAD cho caller mặc định, giữ `v1:` cho tương thích byte `pwreset`).
- Thêm `candidate.purge_pending_at is not None` vào `eligible_candidate()`; huỷ ngay `ZaloMessage` đang `queued` trong `freeze_candidate()`; thêm `session.rollback()` trước `INTEGRATION_DISABLED` ở `publications.py`.
- Giao diện: `gcTime: 0`, `refetchOnWindowFocus: false`, polling 3 giây khi `queued`/`sending`, hiển thị gợi ý lỗi dịch sẵn, reset mutation anh em + lọc `ApiError`, phân biệt nhãn nút `"Gửi tin"` / `"Xác nhận gửi"`, tóm tắt mẫu tin + nội dung trong `ConfirmDialog`, và `aria-expanded` cho cả `ZaloCompose` và `JobPublicationsCard`.

## 4. Hạng mục ngoài phạm vi đợt này (giữ theo dõi)

- `cv_bank.merge()` lan truyền `consent_at`/`consent_note` mới hơn từ alias bị gộp sang hồ sơ giữ lại và `prune_erased_contacts()` giữ marker lâu hơn cho file lỗi chưa liên kết (code T16/T29 có sẵn).
- Bỏ index thừa `ix_job_publications_job_id` trong `0023_job_publications.py` (giữ nguyên để không sửa migration trên nhánh trước trong stack).
- `NOT TESTED`: `pip-audit`, `npm audit`, và toàn bộ kết nối live tới webhook đối tác / LinkedIn / Facebook / form ngoài / Gmail / Microsoft 365 / Zalo OA & ZNS.
