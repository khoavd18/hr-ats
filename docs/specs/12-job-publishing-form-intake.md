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
