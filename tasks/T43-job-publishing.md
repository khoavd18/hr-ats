# T43 — Đăng tin tuyển dụng tự động ra kênh ngoài (W7)

- **Spec:** [docs/specs/12-job-publishing-form-intake.md](../docs/specs/12-job-publishing-form-intake.md)
- **Trạng thái mặc định:** Tắt (`INTEGRATION_WEBHOOKS_ENABLED=false` và `webhook_endpoints.enabled=false` cho `/webhook/hr-ats/job-publishing`).
- **Quy tắc chính:**
  - Không tự đăng tin khi tạo hoặc sửa Job.
  - Chỉ `admin` và `lead` chủ động bấm đăng (`publish`) hoặc gỡ (`unpublish`) theo từng kênh (`webhook`, `linkedin`, `facebook`) sau hộp thoại xác nhận.
  - Chỉ cho phép đăng tin khi Job đang ở trạng thái `open`; cho phép gỡ tin kể cả khi Job đã đóng hoặc tạm dừng.
  - Sự kiện outbox `job.publication_changed` chỉ mang metadata không chứa PII (`job_id`, `channel`, `revision`).
  - n8n workflow `W7` ([job-publishing.json](../../automation/n8n/workflows/job-publishing.json)) kéo snapshot công khai tối giản bằng service token phạm vi `jobs:publish` và gọi lại endpoint `/receipt` có kiểm tra `delivery_id`, `revision`, `status`, và URL `https://` công khai.
