# T55 — So sánh đa mô hình LLM (`eval`) và xuất tập phản hồi HR đã ẩn danh (Golden Dataset)

## Mục tiêu
1. **Hợp đồng dữ liệu đánh giá ẩn danh (`GoldenEvalCase`) & CLI xuất tập phản hồi HR (`app/scripts/export_golden_dataset.py`):**
   - Chỉ đọc hồ sơ ứng viên đang hoạt động, chưa bị xoá/purge/hết hạn/gộp, **bắt buộc có `consent_at`**, có phản hồi `AiFeedback` đồng thuận rõ ràng (bỏ qua các ca mâu thuẫn giữa recruiter).
   - Chạy lại `prepare_cv_for_ai` (fail-closed), kiểm tra rò rỉ danh tính tồn dư (email, SĐT gồm đuôi `+84`/`09`, họ tên), lọc email/SĐT trong JD, băm định danh HMAC (`case_*`, `job_*`), loại hoàn toàn comment tự do / lý do tự do / UUID gốc.
   - Tách xác định thành `golden-eval.jsonl` (mặc định 80%) và `golden-holdout.jsonl` (mặc định 20%) trong `src/ai/var/golden/` (ngoài Git).
2. **Nâng cấp bộ `eval` T31 & lệnh so sánh đa mô hình (`hr_ats_ai.eval.run_compare_eval`):**
   - Truyền đúng `--prompt-version` xuống `parse_cv` / `score_cv` trong `run_parse_eval`, `run_score_eval`, `run_bias_check`; bổ sung `--data golden:<tệp.jsonl>` cho `run_score_eval`.
   - Hỗ trợ so sánh đồng thời nhiều mô hình (`fake`, `openai/<model>`, `anthropic/<model>`, `ollama/<model:tag>`) cùng `@vN`, bảng đơn giá `--pricing`, số vòng lặp `--repeats 1..5` (mean ± std), đo đầy đủ Parse F1, `precision@10`, `Cohen's kappa`, thiên lệch (bias delta), độ trễ `avg` / `P95` (ms) qua `capture_llm_usage`, chi phí USD/CV, bảng thắng/thua theo cặp (paired win/loss + mã mẫu tụt đã ẩn danh) và cổng kiểm tra hồi quy tuỳ chọn `--baseline` + `--max-kappa-drop` (giữ ngưỡng chấp nhận chính thức `UNKNOWN`).

## Tiêu chí hoàn tất (DoD)
- Không thêm migration DB (giữ head `0026_integration_secrets`).
- `ruff format --check`, `ruff check`, `mypy app`, `test_t55_eval_compare.py`, `test_eval_harness.py`, `test_t55_golden_export.py` đạt, không có PII hoặc bí mật trong báo cáo `.md` / `.json` / `.jsonl`.
- Cập nhật `docs/ml/llm-contract.md`, `tasks/README.md`, `tasks/PROGRESS.md`.
