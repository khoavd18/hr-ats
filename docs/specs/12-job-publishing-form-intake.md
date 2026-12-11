# Spec 12 — Đăng tin tuyển dụng (T43 / W7) và nhận CV từ form (T42 / W6)

Tài liệu này mô tả hợp đồng tích hợp bổ sung cho hai luồng opt-in đứng sau `n8n`. Cả hai luồng **tắt mặc định** khi triển khai mới.

## 1. Đăng tin tuyển dụng thủ công (T43 / W7)

- **VERIFIED — Bật/tắt:** chỉ hoạt động khi `INTEGRATION_WEBHOOKS_ENABLED=true` và bản ghi `webhook_endpoints` của path `/webhook/hr-ats/job-publishing` có `enabled=true`.
- **VERIFIED — Phân quyền (`jobs.publish`):** chỉ `admin` và `lead` được xem trạng thái đăng tin và gửi yêu cầu `publish` / `unpublish`. `recruiter` không có quyền dù là chủ sở hữu hoặc thành viên Job.
- **VERIFIED — Con người quyết định:** không có trigger tự đăng khi tạo/sửa Job; giao diện hiển thị hộp thoại xác nhận trước khi gửi từng yêu cầu theo kênh (`webhook`, `linkedin`, `facebook`).
- **VERIFIED — Ràng buộc trạng thái:**
  - `POST /api/v1/jobs/{job_id}/publications/{channel}/publish`: yêu cầu `job.status == open` (khác trả `409 JOB_NOT_OPEN`), tăng `revision`, đặt `action=publish`, `status=pending`, ghi outbox `job.publication_changed` cùng transaction và audit `job.publish_requested`.
  - `POST /api/v1/jobs/{job_id}/publications/{channel}/unpublish`: yêu cầu kênh đã từng có yêu cầu (`revision > 0`, khác trả `409 NOT_PUBLISHED`), cho phép gọi cả khi Job đã `on_hold` hoặc `closed` để gỡ bài hết hạn.
- **VERIFIED — Payload sự kiện không chứa PII:**
  ```json
  {"job_id": "<uuid>", "channel": "webhook|linkedin|facebook", "revision": 1}
  ```
- **VERIFIED — Service scope `jobs:publish`:**
  - `GET /api/v1/integrations/publications/{job_id}/{channel}` trả snapshot mô tả công việc tối giản (`job_id`, `channel`, `revision`, `action`, `title`, `description`, `must_have`, `nice_to_have`, `location`, `employment_type`, `headcount`, `deadline`, `external_id`).
  - **ASSUMED (#116):** không xuất `salary_min`, `salary_max`, email/tên người phụ trách, hoặc liên hệ của `HiringUnit` ra snapshot mặc định để giảm rò rỉ thông tin nội bộ; nếu cần công khai khoảng lương sẽ bổ sung cờ chọn theo từng Job ở pha sau.
  - `POST /api/v1/integrations/publications/{job_id}/{channel}/receipt` xác thực `delivery_id` khớp `integration_events` (`event_type=job.publication_changed`, `job_id`, `channel`), bỏ qua revision cũ (`{"applied": false}`), từ chối trạng thái lệch `action`, chỉ nhận `external_url` dạng `https://` công khai (không IP trực tiếp, không `.local`/`.internal`, không userinfo), và idempotent khi lặp lại cùng `revision` + `status`.
- **VERIFIED — Lưu trữ:** bảng `job_publications` (migration `0023_job_publications`) có ràng buộc duy nhất `(job_id, channel)` và ràng buộc `0 <= synced_revision <= revision`.
- **VERIFIED — n8n W7:** `automation/n8n/workflows/job-publishing.json` (`active: false`, `saveDataSuccessExecution: "none"`, `saveDataErrorExecution: "none"`), sử dụng custom node `HrAtsNotification` (xác thực HMAC-SHA256) và `HrAtsJobPublishing` (`redirect: "error"`).
- **NOT TESTED:** kết nối live tới webhook đối tác, LinkedIn API, hoặc Facebook Pages API ngoài môi trường loopback mock.

## 2. Nhận CV từ biểu mẫu ngoài (T42 / W6)

> [!CAUTION]
> **Bắt buộc có xác nhận pháp chế** theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP trước khi bật `INTEGRATION_CV_INTAKE_ENABLED=true` trên môi trường thật.

- **VERIFIED — Tắt mặc định (default-deny):** `INTEGRATION_CV_INTAKE_ENABLED` mặc định `false`. Khi tắt, `POST /api/v1/integrations/cv-files` tiếp tục trả `403 FORBIDDEN` và ghi `audit_logs` (`action="integration.access"`, `details={"scope": "cv:upload", "authorized": false}`). Service layer cũng kiểm tra lại cờ này theo nguyên tắc phòng thủ nhiều lớp.
- **VERIFIED — Xác thực & giới hạn kích thước:** yêu cầu service token Bearer có phạm vi `cv:upload`, chịu rate limit `INTEGRATION_RATE_LIMIT_PER_MINUTE`, và parse `multipart/form-data` giới hạn qua `BoundedMultiPartParser` (`max_files=1`, `max_fields=7`, tệp PDF/DOCX/JPG/PNG ≤ 10 MiB qua `validate_file`).
- **VERIFIED — Bằng chứng đồng ý bắt buộc:**
  - `consent_accepted`: bắt buộc `"true"` (khác trả `422 CONSENT_REQUIRED`).
  - `consent_at`: ISO-8601 có múi giờ, không vượt quá thời điểm hiện tại và nằm trong vòng 30 ngày gần nhất theo múi giờ `Asia/Ho_Chi_Minh` (**ASSUMED (#117)**; khác trả `422 INVALID_CONSENT`).
  - `consent_version`: chuỗi 1–64 ký tự không chứa ký tự điều khiển.
  - `consent_note`: chuỗi 1–500 ký tự không chứa ký tự điều khiển; **không** ghi vào log hay `audit_logs.details`.
  - Tùy chọn: `source_form` (mặc định `"form"`, tối đa 64 ký tự), `job_id` (Job phải tồn tại, đang `open`, và sponsor có quyền `jobs.manage`), `Idempotency-Key` header hoặc trường `idempotency_key` (lưu dưới dạng HMAC-SHA256 `intake_idempotency_hash` tách domain `form-intake:`).
- **VERIFIED — Chống trùng & hàng đợi:** dùng PostgreSQL advisory transaction lock cho `intake_idempotency_hash` (phát hiện xung đột khác `job_id` hoặc khác SHA-256 → `409 IDEMPOTENCY_CONFLICT`) và dùng chung SHA-256 lock với T07; commit DB trước khi gọi `process_cv_file.delay(...)`.
- **VERIFIED — Lan truyền đồng ý sang `Candidate`:** trong `process_cv_file`, chỉ sau khi vượt qua `erased_before()` và `save_candidate()` (trong cùng savepoint), nếu `cv_file.source == form` và `candidate.consent_at` đang rỗng hoặc cũ hơn `intake_consent_at`, worker ghi `candidate.consent_at` và `candidate.consent_note` (`[<version>] <source_form>: <note>`, cắt tối đa 500 ký tự). Không bỏ qua `erased_before()`, `CVPrivacyError`, hoặc `IdentityConflict`.
- **VERIFIED — Xoá dữ liệu T29:** migration `0024_cv_form_consent` thêm 5 cột nullable trên `cv_files`; cả `purge_candidate()` và `erase_unlinked_file()` đều xoá sạch `intake_consent_at`, `intake_consent_version`, `intake_consent_note`, `intake_source_form`, `intake_idempotency_hash` về `NULL`.
- **VERIFIED — n8n W6:** `automation/n8n/workflows/cv-form-intake.json` (`active: false`, `saveDataSuccessExecution: "none"`, `saveDataErrorExecution: "none"`), dùng `HrAtsCvIntake.node.js` kiểm tra điều kiện đồng ý và chặn redirect (`redirect: "error"`).
- **NOT TESTED:** gửi biểu mẫu thật từ Google Form, Tally, hoặc n8n Form live.
