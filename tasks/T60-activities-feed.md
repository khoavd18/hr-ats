# T60 — Dòng thời gian hoạt động tuyển dụng (`GET /api/v1/activities` & `/activities`)

## Mục tiêu
1. **API dòng thời gian hoạt động tổng hợp (`GET /api/v1/activities`):**
   - Không thêm migration DB (head giữ `0026_integration_secrets`); đăng ký đầy đủ vào `test_permission_matrix.py` (**125/125** OpenAPI business endpoints).
   - Hỗ trợ bộ lọc `job_id`, `application_id`, `actor_id`, `type` (10 `ActivityType`), `from`/`to` (khoảng nửa mở `[from, to)` theo múi giờ ứng dụng `Asia/Ho_Chi_Minh`, `from >= to` → 422), `mine` (`true`/`false`), phân trang `page`/`page_size`.
   - Trả `{items, total, type_counts}` (1 query `GROUP BY` đếm theo loại + 1 query phân trang, không N+1), `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`.
   - **Bảo mật & Quyền riêng tư:**
     - Chỉ trả `meta` có cấu trúc theo allowlist (`from_stage`/`to_stage`/`is_undo`, `verdict`/`corrected_level`, `ai_level`, `is_merge`); **không trả `payload` JSON thô, không lộ nội dung ghi chú tự do `note["text"]`, không trả email/SĐT ứng viên hay văn bản CV**.
     - Tự động loại hoạt động đã soft-delete, ứng tuyển đã xoá, và ứng viên đã xoá/gộp/purge/chờ purge/hết hạn lưu trữ.
     - Giữ chặt RBAC Job (`recruiter` chỉ xem hoạt động trên Job là owner/member hoặc hoạt động không gắn Job của chính mình; truyền `job_id` hoặc `application_id` ngoài phạm vi trả `403 FORBIDDEN`).
2. **Giao diện tiếng Việt `/activities` (`ActivitiesHub`):**
   - Gắn mục **Hoạt động** vào menu `AppShell`.
   - Bộ lọc nhanh khoảng ngày Việt Nam (`Hôm nay`, `7 ngày qua`, `30 ngày qua`, `Tất cả`), chuyển `Toàn bộ phạm vi` / `Hoạt động của tôi`, lọc theo vị trí, người thực hiện (`/jobs/options`), loại hoạt động (và chip đếm nhanh từng loại), nhóm thẻ theo ngày Việt Nam và mở drawer `CandidateProfile`.

## Tiêu chí hoàn tất (DoD)
- Backend: `ruff format --check`, `ruff check`, `mypy app`, `test_t60_activity_meta.py`, `test_t60_activities_feed.py`, `test_permission_matrix.py` (125/125) đạt.
- Frontend: `prettier --check .`, `eslint . --max-warnings=0`, `next typegen && tsc --noEmit`, Vitest (`activities-hub.test.tsx`, `i18n-usage.test.ts` và toàn bộ 35 tệp trên CI), `next build` (20/20 trang) đạt.
