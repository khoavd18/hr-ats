# T47 · Giám sát vận hành và chi phí AI

## Mục tiêu
Giúp quản trị viên theo dõi tình trạng hàng đợi xử lý nền, tỉ lệ lỗi xử lý CV/email/tích hợp và mức sử dụng dịch vụ AI (token, thời gian phản hồi, chi phí ước tính khi cấu hình đơn giá) ngay trong giao diện Cài đặt.

## Spec cần đọc
- `docs/specs/03-api.md`
- `docs/specs/07-security-privacy.md`
- `docs/ml/llm-contract.md`

## Tiêu chí nghiệm thu
- Migration additive `0019_llm_usage_events` thêm bảng `llm_usage_events` chỉ chứa metadata (không chứa CV/prompt/PII).
- Cả ba tác vụ AI (`parse_cv`, `score_cv`, `report_narrative`) đều ghi lại số liệu token/thời gian/kết quả (kể cả khi lỗi).
- `GET /api/v1/settings/operations?days=1..90` chỉ dành cho `admin` (có mặt trong `test_permission_matrix.py`), xử lý an toàn khi Redis không khả dụng, không tự bịa đơn giá khi chưa cấu hình `LLM_INPUT_COST_PER_1M_USD` / `LLM_OUTPUT_COST_PER_1M_USD`.
- Tab `Giám sát hệ thống` trong `/settings` chỉ hiện cho quản trị viên, toàn bộ chữ qua `vi.ts`, đủ kiểm thử Vitest.
