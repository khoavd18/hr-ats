# T58 — Báo cáo hiệu suất theo Đơn vị tuyển / Khách hàng (`HiringUnit`) + Xuất Excel & Việt hoá toàn bộ Audit Log

## Mục tiêu
1. **Báo cáo hiệu suất theo Đơn vị tuyển / Khách hàng (`GET /api/v1/reports/hiring-units` & `GET /api/v1/reports/hiring-units/export.xlsx`):**
   - Dùng đúng định nghĩa KPI nháp (`definition_status: "draft"`) và cơ chế phân quyền `Filters` của T26 (`recruiter` chỉ xem đơn vị thuộc phạm vi Job/hồ sơ của mình; `admin`/`lead` xem toàn bộ; không trả `contact_email`/`contact_name`).
   - Tổng hợp theo từng `HiringUnit`: `open_jobs`, `total_jobs`, `new_cvs`, `submitted`, `interviews`, `offers`, `placements`, `interview_to_offer_rate` (`null` khi `interviews == 0`), `placement_revenue`.
   - Xuất Excel `.xlsx` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, chống chèn công thức OOXML qua `_sheet` với `data_type="s"`).
   - Đăng ký đầy đủ vào `test_permission_matrix.py` (**122/122** OpenAPI endpoints).
2. **Giao diện `HiringUnitsReportCard` & Việt hoá toàn bộ mã `AuditLog`:**
   - Gắn thẻ tải lười `HiringUnitsReportCard` vào trang **Báo cáo** (`/reports`) với bảng đầy đủ chỉ số và nút **Xuất Excel**.
   - Tập trung toàn bộ 45 mã `AuditLog` từ T04–T57 vào `src/frontend/src/lib/audit-actions.ts` và dịch tiếng Việt đầy đủ trong `src/frontend/src/i18n/vi.ts` cho màn **Cài đặt → Lưu trữ dữ liệu → Nhật ký truy cập** (`PrivacySettings`).

## Tiêu chí hoàn tất (DoD)
- Không thêm migration DB (head giữ `0026_integration_secrets`); khớp 122/122 OpenAPI permission matrix.
- Backend: `ruff format --check`, `ruff check`, `mypy app`, `test_t58_hiring_unit_reports.py`, `test_permission_matrix.py` đạt.
- Frontend: `prettier --check .`, `eslint . --max-warnings=0`, `next typegen && tsc --noEmit`, Vitest (gồm `hiring-units-report-card.test.tsx`, `privacy-settings.test.tsx`, `reports.test.tsx`, `i18n-usage.test.ts`), `next build` đạt.
