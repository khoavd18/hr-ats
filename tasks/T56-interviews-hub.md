# T56 — Trang Lịch phỏng vấn tập trung (`/interviews`) cho HR

## Mục tiêu
1. **Mở rộng API `GET /api/v1/interviews` tương thích ngược 100% (không thêm migration DB):**
   - Trả thêm ngữ cảnh hiển thị trong `InterviewListItem`: `candidate_name`, `job_id`, `job_title`, `owner_id`, `owner_name`, `scorecard_count`, `calendar_meeting_url`, `has_conflict`, và tổng `conflict_count` trên `InterviewList`.
   - Bổ sung bộ lọc tuỳ chọn `?job_id=`, `?result=pending|pass|fail|no_show`, `?q=` (tìm tên ứng viên / tiêu đề Job, escape wildcard `%`/`_`/`\`).
   - Phát hiện trùng khung giờ `[start, end)` cho các lịch đang `pending` khi trùng người phụ trách (`owner_id`), trùng ứng viên (`candidate_id`) hoặc trùng người phỏng vấn (chuẩn hoá chữ thường/khoảng trắng) trong phạm vi RBAC nhìn thấy của người gọi; không báo trùng với lịch kề biên hoặc đã hoàn tất/huỷ; không lộ email/SĐT ứng viên.
2. **Trang Lịch phỏng vấn tiếng Việt (`/interviews`) & điều hướng:**
   - Thêm mục **Lịch phỏng vấn** (`/interviews`) vào thanh điều hướng `AppShell` và liên kết **Xem tất cả lịch phỏng vấn** trong khối lịch của `Overview`.
   - Xây dựng `InterviewsHub`: chọn nhanh khoảng ngày theo giờ Việt Nam (`Hôm nay`, `7 ngày tới`, `30 ngày tới`, `Tất cả`) + chọn ngày `Từ ngày`/`Đến ngày` (tự chuyển `to` sang nửa mở `+1 ngày`), chuyển `Lịch của tôi` / `Tất cả lịch`, lọc theo Job / Trạng thái kết quả / từ khoá, nhóm thẻ lịch theo ngày Việt Nam, cảnh báo **Trùng giờ**, mở nhanh drawer `CandidateProfile`, tải tệp `.ics`, mở link Google Meet hợp lệ và chấm trực tiếp `InterviewScorecard`.

## Tiêu chí hoàn tất (DoD)
- Không thêm migration DB (head giữ `0026_integration_secrets`) và giữ nguyên 118/118 OpenAPI permission matrix.
- Backend: `ruff format --check`, `ruff check`, `mypy app`, `test_t56_interview_conflicts.py`, `test_t56_interviews_hub.py`, `test_recruitment.py`, `test_permission_matrix.py` đạt.
- Frontend: `eslint . --max-warnings=0`, `prettier --check .`, `next typegen && tsc --noEmit`, Vitest (gồm `interviews-hub.test.tsx`, `i18n-usage.test.ts`, `auth-gate.test.tsx`), `next build` đạt.
