# T57 — Soạn & gửi email hàng loạt có xem trước + xác nhận (`Bulk Email Preview & Confirm`)

## Mục tiêu
1. **Backend — 2 endpoint theo Job (không thêm migration DB, đăng ký vào `test_permission_matrix.py`):**
   - `POST /api/v1/jobs/{job_id}/emails/bulk-preview` (`200`, policy `job`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`):
     - Nhận `application_ids` (1–50, loại trùng), `template_id`, tuỳ chọn `subject`/`body` (đều kiểm qua `validate_template` sandbox 10 biến phẳng).
     - Render riêng từng ứng viên thuộc đúng `job_id`, không tạo bản ghi DB và không gửi thư; tách rõ `ready` (có `to_email`, `subject`, `body_html` đã escape, `has_calendar`) và `skipped` (mã cố định: `NOT_FOUND` chống IDOR cross-job, `EMAIL_NO_ADDRESS`, `EMAIL_MISSING_INTERVIEW_TIME`, `CANDIDATE_UNAVAILABLE`…).
   - `POST /api/v1/jobs/{job_id}/emails/bulk-send` (`202`, policy `job`, bắt buộc `confirmed: true`):
     - Cô lập transaction ngắn từng hồ sơ: commit `EmailMessage(status="queued")` trước khi gọi `send_email_message.apply_async(...)` (tái sử dụng 100% worker SMTP, hạn mức 200/giờ và retry của T23). Nếu broker lỗi trên 1 hồ sơ thì chỉ đánh dấu `failed` hồ sơ đó.
     - Ghi `AuditLog` (`email.bulk_confirmed`) chỉ gồm metadata (`template_id`, `queued_count`, `failed_count` — không PII/không nội dung thư).
2. **Frontend — `BulkEmailDialog` gắn trực tiếp vào `BulkStageBar` trên `JobDetail`:**
   - Chọn 1–50 ứng viên → bấm **Soạn email hàng loạt** → chọn mẫu email (tuỳ chọn chỉnh tiêu đề/nội dung) → bắt buộc bấm **Xem trước cho từng ứng viên** (xem rõ số người sẵn sàng / bỏ qua kèm lý do, chuyển xem từng người nhận trong iframe sandbox `EmailHtml`; sửa nội dung sẽ xoá bản xem trước để buộc xem trước lại).
   - Bấm **Gửi N email…** → hiện hộp thoại xác nhận `ConfirmDialog` → chỉ gửi danh sách `ready` đã xem trước với `confirmed: true`.

## Tiêu chí hoàn tất (DoD)
- Không thêm migration DB (head giữ `0026_integration_secrets`); khớp 120/120 OpenAPI permission matrix.
- Backend: `ruff format --check`, `ruff check`, `mypy app`, `test_t57_bulk_email_schema.py`, `test_t57_bulk_email.py`, `test_permission_matrix.py` đạt.
- Frontend: `prettier --check .`, `eslint . --max-warnings=0`, `next typegen && tsc --noEmit`, Vitest (gồm `bulk-email-dialog.test.tsx`, `i18n-usage.test.ts`, `t53-hr-productivity.test.tsx`), `next build` đạt.
