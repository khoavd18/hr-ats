# T48 · Phiếu chấm phỏng vấn (Scorecard) và mã lý do từ chối chuẩn

## Mục tiêu
1. Cho phép từng người tham gia phỏng vấn chấm phiếu có cấu trúc (thang điểm 1–5 theo tiêu chí, điểm tổng quan 1–5, khuyến nghị 5 mức, điểm mạnh/điểm cần lưu ý) với upsert nguyên tử theo `(interview_id, reviewer_id)`.
2. Chuẩn hóa cột mã lý do từ chối `applications.rejected_reason_code` (backfill từ `rejected_reason` hiện có) và bổ sung báo cáo bản nháp phân bố lý do từ chối `GET /api/v1/reports/rejections`.
3. Đảm bảo tuân thủ xoá dữ liệu cá nhân (T29): `purge_candidate` xoá `criteria_scores`, `strengths`, `concerns` về SQL NULL và giữ lại `rejected_reason_code` để không làm lệch thống kê tổng hợp.
