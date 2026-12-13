# T59 — Trung tâm Nhận việc & Bảo hành (`Placements` Hub + Xuất Excel)

## Mục tiêu
1. **API tổng hợp nhận việc & bảo hành (`GET /api/v1/placements` & `GET /api/v1/placements/export.xlsx`):**
   - Không thêm migration DB (head giữ `0026_integration_secrets`); đăng ký đầy đủ vào `test_permission_matrix.py` (**124/124** OpenAPI business endpoints).
   - `GET /api/v1/placements`: hỗ trợ lọc `mine`, `status` (`active|completed|left_in_guarantee`), `guarantee_state` (`expiring|expired|in_guarantee`, mốc 14 ngày theo `Asia/Ho_Chi_Minh`), `job_id`, `hiring_unit_id`, `from`/`to` (khoảng nửa mở `[from, to)` theo `start_date`), `q` (tìm theo tên ứng viên / vị trí / đơn vị tuyển, escape `%`/`_`/`\`), phân trang `page`/`page_size`.
   - Trả `{items, total, summary}` với tổng hợp 1 truy vấn SQL (`total_count`, `active_count`, `completed_count`, `left_in_guarantee_count`, `expiring_soon_count`, `total_fee_amount`, `known_fee_count`, `missing_fee_count`), kèm `offer_salary` (lô 1 query, không N+1), `guarantee_days_left` và `guarantee_alert` (`expiring|expired|null`).
   - Giữ chặt phạm vi RBAC Job (`recruiter` chỉ xem Job là owner/member kể cả khi `mine=false`); chỉ trả `candidate_name` và tên đơn vị, không trả email/SĐT ứng viên hay email liên hệ đơn vị.
   - `GET /api/v1/placements/export.xlsx`: xuất workbook 2 sheet (`Thông tin`, `Danh sách nhận việc`), header `Cache-Control: no-store` & `X-Content-Type-Options: nosniff`, chống chèn công thức OOXML (`data_type="s"`), ghi `AuditLog` (`candidate.export`, `entity="placement"`, chỉ metadata số lượng).
2. **Giao diện tiếng Việt `/placements` (`PlacementsHub`):**
   - Gắn mục **Nhận việc & Bảo hành** vào menu `AppShell`.
   - Hiển thị 4 thẻ KPI tổng hợp, banner cảnh báo hồ sơ sắp hết hạn bảo hành (≤ 14 ngày), bộ lọc đa chiều, bảng theo dõi kiểu Excel, thao tác **Hoàn tất bảo hành** có `ConfirmDialog`, nút **Xuất Excel** và drawer `CandidateProfile`.

## Tiêu chí hoàn tất (DoD)
- Backend: `ruff format --check`, `ruff check`, `mypy app`, `test_t59_placement_guarantee.py`, `test_t59_placements_hub.py`, `test_permission_matrix.py` (124/124) đạt.
- Frontend: `prettier --check .`, `eslint . --max-warnings=0`, `next typegen && tsc --noEmit`, Vitest (`placements-hub.test.tsx`, `i18n-usage.test.ts` và toàn bộ 34 tệp trên CI), `next build` (19/19 trang) đạt.
