# 11 · Báo cáo AI có quản lý duyệt

VERIFIED: người dùng duyệt T45 ngày 2026-12-10. Workflow cố định, Celery/Redis
cho việc nền, n8n W4 cho Telegram. Chỉ kiểm thử dữ liệu tổng hợp/CV giả.
Task `generate_report_draft` đi vào queue `ai`; duyệt/gửi vẫn là bước riêng.

## Hợp đồng dữ liệu và AI

Một ReportDraft cho mỗi kind daily/weekly và kỳ [from_date,to_date), snapshot
as_of theo giờ Việt Nam. Dùng lại truy vấn T26, không đổi định nghĩa KPI. Nhãn
definition_status luôn draft cho tới khi nghiệp vụ duyệt định nghĩa riêng.

Snapshot chỉ gồm số nguyên không âm: new_cvs, screened, submitted, interviews,
offers, placements, overdue_jobs. Không gửi tên người/Job, CV hay liên hệ cho AI.
Số liệu được render tất định. AI lựa chọn câu nhận xét trung tính được kiểm tra
theo snapshot; không tự đặt ngưỡng hiệu suất hoặc tạo số mới. Quản lý chỉnh text
riêng; text tối đa 2000 ký tự, NFC, kiểm liên hệ/URL/markup và marker nhạy cảm.
Guard không được tuyên bố là NER hoàn chỉnh.

## Bản nháp và duyệt

- Trạng thái pending/generating/ready/failed/approved; revision ban đầu 1.
- Chỉ admin/lead đang hoạt động có quyền toàn đội. Mutation cần session/CSRF.
- Tạo/gửi lại cùng kỳ không tạo draft trùng; không giữ khóa DB qua lời gọi AI.
  Regenerate tăng revision để output cũ không ghi đè; bản đã approved bất biến.
  Nếu worker dừng giữa chừng, quản lý có thể tạo lại nội dung ngay cả khi nháp
  còn pending/generating; không cần sửa DB, task cũ không ghi đè revision mới.
- PATCH cần expected_revision, lưu text nhận xét và tăng revision. Approve cần
  expected_revision, email_recipient_ids (tối đa 50 quản lý đang hoạt động) và
  send_telegram. Ít nhất một đích; không nhận địa chỉ email hoặc chat ID từ body.
- Approve ghi approved_by/at/approved_revision cùng outbox/EmailMessage trong một
  transaction; publish sau commit. Duyệt lặp cùng revision/đích là idempotent;
  dữ liệu khác/stale bị từ chối. Audit chỉ ID/revision/số đích, không nội dung.

## Gửi và phục hồi

Email dùng sender hiện có, Message-ID ổn định và kiểm lại approval/quyền người
duyệt/người nhận trước SMTP. Chặn email báo cáo T28 cũ không có approval; các
luồng thư ứng viên/receipt/nhắc việc vẫn theo contract hiện hành.

Duyệt lặp cùng revision/đích có thể publish lại các delivery còn queued để
phục hồi khoảng trống sau commit/trước publish. Beat `recover_report_deliveries`
mỗi 60 giây quét tối đa 10 báo cáo đã duyệt có email queued; không tạo approval
hoặc tự retry sending/failed/uncertain. Worker vẫn khóa EmailMessage và kiểm
checkpoint/approval trước SMTP, nên publish lặp không tạo email mới.

Telegram event report.approved ở path daily-report chỉ có report_id/revision.
Scope mới reports:deliver chỉ lấy bản đã duyệt và ghi nhận delivery, không đọc
bản nháp, không đổi người nhận hay nội dung. Sponsor phải còn quyền quản lý.
Node W4 claim một lần trước gọi Telegram; receipt cập nhật sent. Giao lặp đã sent
chỉ ACK. Nếu trạng thái gửi không xác định sau timeout/crash, giữ sending/uncertain
để kiểm tra thủ công, không tự gửi trùng. Retry chỉ cho lỗi xác định chưa gửi.
Không hứa exactly-once qua SMTP/Telegram khi provider không hỗ trợ idempotency.

Luồng report.daily_ready cũ bị từ chối ở worker/node; scheduler chỉ tạo nháp.
Google Calendar/những workflow chat khác không đổi phạm vi.

## API

| Route sau /api/v1 | Hợp đồng |
|---|---|
| GET /report-drafts | manager; items/total, page/page_size |
| GET /report-drafts/options | manager; người nhận email và Telegram enabled |
| POST /report-drafts | manager; kind, report_date tùy chọn; 202 bản nháp |
| GET /report-drafts/{id} | manager; snapshot/text/AI/approval/delivery |
| PATCH /report-drafts/{id} | manager; expected_revision,text |
| POST /report-drafts/{id}/regenerate | manager; expected_revision; 202 |
| POST /report-drafts/{id}/approve | manager; revision và các đích như trên |
| POST /report-drafts/{id}/retry | manager; delivery_id; chỉ lỗi xác định |
| POST /integrations/reports/{id}/claim | reports:deliver; delivery_id,revision |
| POST /integrations/reports/{id}/receipt | reports:deliver; ID/revision/outcome |

Migration mới 0017, không sửa lịch sử 0001–0016. Cấu hình live hiện có không
được dùng cho test; SMTP vào bộ nhớ/Mailpit, Telegram receiver loopback.
