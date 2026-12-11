# T45 · Báo cáo AI có quản lý duyệt trước gửi

VERIFIED: người dùng duyệt ngày 2026-12-10. Phụ thuộc T28, T35–T40 (done).
Spec: 03, 06, 07, 08, 09, 11; AI contract `docs/ml/llm-contract.md`.

## Phạm vi

- Lịch ngày/tuần và thao tác quản lý chỉ tạo bản nháp từ snapshot số liệu hiện
  có; không gửi báo cáo mới khi chưa có admin/lead duyệt.
- AI nhận đúng các tổng số cho phép, không nhận CV, danh tính, tên Job hoặc
  email. Số liệu là phần chỉ đọc, giữ nhãn định nghĩa KPI draft.
- Quản lý xem gợi ý AI, chỉnh nhận xét, chọn người nhận email đang là quản lý
  và/hoặc Telegram đã cấu hình, xác nhận duyệt/gửi đúng revision.
- Lưu người/thời điểm/phiên bản duyệt. Sau duyệt nội dung bất biến; double
  click/delivery lặp không tạo thêm bản gửi chủ động. Gửi lỗi hiển thị rõ.
- Chặn luồng báo cáo tự gửi cũ. Giữ nguyên email ứng viên/nhắc việc ngoài phạm vi.
- Giao diện tiếng Việt, lịch sử gửi, kiểm thử fake toàn bộ và README portfolio
  nêu đúng bằng chứng/giới hạn, không giả nhận production hoặc người dùng thật.

## Tiêu chí nghiệm thu

1. Không email/Telegram trước duyệt, kể cả scheduler và delivery cũ.
2. Admin/lead xem/sửa/duyệt; recruiter/service token không truy cập được bản nháp.
3. Snapshot và output AI có schema/guard, stale revision bị chặn, bản đã duyệt
   không sửa được; không log/đưa PII vào prompt hoặc webhook.
4. Email và W4 n8n gửi đúng bản đã duyệt; kiểm thành công/lỗi/replay/concurrency
   bằng PostgreSQL, SMTP và Telegram giả. Không gọi dịch vụ bên ngoài trong test.
5. Chạy lint/typecheck/test/build, E2E review/edit/approve/delivery; cập nhật
   spec, PROGRESS, hướng dẫn và README dùng để ứng tuyển; task giữ review tới merge.
