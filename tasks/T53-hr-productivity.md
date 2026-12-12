# T53 — Nâng cấp năng suất HR: Nhân bản Job, Chuyển bước hàng loạt có hoàn tác, Lọc nguồn CV & Xuất Excel báo cáo mở rộng

## Mục tiêu
1. **Nhân bản vị trí tuyển dụng (Clone Job):**
   - `POST /api/v1/jobs/{job_id}/clone` (`201`, `Cache-Control: no-store`): sao chép tiêu đề (`<title> (Bản sao)` cắt gọn ≤ 200 ký tự), đơn vị tuyển (bắt buộc còn hoạt động), mô tả, `must_have`, `nice_to_have`, địa điểm, loại hình, khoảng lương, `headcount` và các thành viên còn hoạt động (`User.is_active=True`).
   - Đặt trạng thái mới `draft`, xoá `deadline`/`opened_at`/`closed_at`, tính vector embedding mới trong cùng transaction, ghi audit `job.cloned` (chỉ lưu `source_job_id`). Không sao chép ứng viên, CV, lịch phỏng vấn, offer hay bài đăng.
   - Nút **Nhân bản** trên cả trang chi tiết Job (`JobDetail`) và danh sách Job (`JobsList`), chuyển thẳng tới trang sửa bản nháp mới tạo.
2. **Chuyển bước hàng loạt (Bulk Stage Move) & Hoàn tác hàng loạt (Bulk Undo):**
   - `POST /api/v1/jobs/{job_id}/applications/bulk-move` và `POST /api/v1/jobs/{job_id}/applications/bulk-undo` (tối đa 50 hồ sơ/lượt, loại trùng ID, commit từng hồ sơ để tránh deadlock nhiều `Candidate` với `merge`/`purge`, cô lập lỗi từng hồ sơ vào `failed`).
   - Giữ nguyên mọi quy tắc T19/T48: bắt buộc chọn 1 trong 6 lý do chuẩn khi chuyển sang `rejected` (lưu cả `rejected_reason` & `rejected_reason_code`), **không tự gửi email từ chối hay offer**, kiểm tra quyền Job & hồ sơ thuộc đúng `job_id`, hoàn tác trong 24 giờ theo đúng quyền.
   - Giao diện `BulkStageBar` + checkbox từng dòng/chọn trang ngay trên bảng ứng viên của Job (giữ nguyên 6 cột chuẩn), hộp thoại chọn lý do từ chối và nút **Hoàn tác hàng loạt** ngay sau khi chuyển.
3. **Lọc nguồn CV ngay trong bảng ứng viên của Job & xuất Excel theo nguồn:**
   - Thêm trường `source` trên `RankedApplication` và bộ lọc `?source=upload|email|form|import` cho `GET /api/v1/jobs/{job_id}/applications` và `GET /api/v1/jobs/{job_id}/export.xlsx` (ghi thêm `source` vào audit khi có lọc).
4. **Xuất Excel cho báo cáo Lý do từ chối (`T48`) và Nguồn email CV theo sàn VN (`T49`):**
   - `GET /api/v1/reports/rejections/export.xlsx` (cùng scope & RBAC với `GET /reports/rejections`) và `GET /api/v1/reports/sources/export.xlsx` (chỉ `admin`/`lead`, `403` với `recruiter`), chỉ chứa số liệu tổng hợp bản nháp, không PII, chống công thức Excel (`cell.data_type = "s"`), `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`.
   - Bổ sung nút xuất Excel ngay trong `RejectionReasonsCard` và `InboundSourcesCard`.

## Tiêu chí hoàn tất (DoD)
- Không cần migration mới (tương thích hoàn toàn schema `0026_integration_secrets`).
- Toàn bộ 5 endpoint mới được đăng ký đầy đủ trong `tests/api/test_permission_matrix.py`.
- `ruff format --check`, `ruff check`, `mypy app`, `tests/api/test_t53_hr_productivity.py` và `test_permission_matrix.py` đạt.
- Frontend `eslint --max-warnings=0`, `prettier --check`, `typecheck`, Vitest (gồm `t53-hr-productivity.test.tsx`, `job-detail.test.tsx`, `i18n-usage.test.ts`), `next build` và Playwright E2E `e2e/t53-hr-productivity.spec.ts` đạt.
