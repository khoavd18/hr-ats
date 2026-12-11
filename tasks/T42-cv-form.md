# T42 — Nhận CV từ biểu mẫu ngoài (W6: Google Form / Tally / n8n Form)

- **Spec:** [docs/specs/12-job-publishing-form-intake.md](../docs/specs/12-job-publishing-form-intake.md)
- **Trạng thái mặc định:** **Tắt** (`INTEGRATION_CV_INTAKE_ENABLED=false`, trả `403 FORBIDDEN`).
- **Cảnh báo pháp lý:** không bật `INTEGRATION_CV_INTAKE_ENABLED=true` với CV thật trước khi pháp chế xác nhận nội dung điều khoản và bằng chứng đồng ý theo Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP.
- **Thành phần chính:**
  - Migration `0024_cv_form_consent` thêm 5 cột `intake_consent_*`, `intake_source_form`, `intake_idempotency_hash` (partial unique index) trên `cv_files`.
  - Endpoint `POST /api/v1/integrations/cv-files` (scope `cv:upload`), service `app/services/form_intake.py`, lan truyền consent có kiểm soát trong `app/workers/tasks.py`.
  - Xoá sạch toàn bộ cột `intake_*` trong `purge_candidate()` và `erase_unlinked_file()` (T29).
  - Template n8n W6 ([cv-form-intake.json](../../automation/n8n/workflows/cv-form-intake.json)) kèm custom node `HrAtsCvIntake` và test hợp đồng `cv-form-intake.test.cjs`.
