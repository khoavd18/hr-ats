# 10 · CV cần kiểm tra và Google Calendar

VERIFIED: người dùng duyệt gói T41/T44 với Google Calendar và CV giả ngày
2026-12-06. Giữ stack hiện tại; việc nền vẫn Celery/Redis, tích hợp qua n8n.

## CV cần kiểm tra

- Dùng trạng thái failed hiện có, phân nhóm lỗi an toàn; không trả exception
  hoặc trường error thô. File/hash/nguồn nhận gốc không bị thay thế khi chỉnh text.
- `processing_code` chỉ phục vụ phân nhóm. `review_text` là nội dung hiệu chỉnh;
  `review_candidate_id` là target được xác nhận, `reviewed_by/at` ghi người/thời
  điểm duyệt; `review_revision` mặc định 0, không âm, tăng mỗi lần duyệt thành công.
- List không có nội dung CV. Detail/preview/retry: admin/lead theo quyền hiện có;
  recruiter cần quyền với Job của file hoặc chính là uploader file chưa gắn Job.
  Đọc được Candidate qua Job khác không cấp quyền xử lý file của Job ngoài phạm vi.
- Kiểm target qua Job của ứng viên hoặc file riêng do recruiter đó tải lên.
  Ngoài phạm vi/mâu thuẫn nhiều target không trả danh tính và không cho xác nhận.
- Backend khớp lại liên hệ khi submit. Cần đúng target và `confirm_identity`;
  worker đọc lại người duyệt đang hoạt động và quyền hiện hành trước khi ghi.
  Target không còn khớp không được cập nhật sang người khác.
- Commit pending và quyết định duyệt trước publish. Khóa file + expected revision
  chặn hai HR ghi đè nhau; delivery lặp thấy done/failed thì không chạy lại.
- Guard PII vẫn chạy với text hiệu chỉnh trước cả ba lời gọi parse và embedding.
  Consent không được tạo/sửa bởi thao tác duyệt. Hồ sơ hết hạn/xóa không được
  hồi sinh; marker xóa kiểm cả liên hệ gốc và liên hệ hiệu chỉnh.
- Metadata hiệu chỉnh cũng là dữ liệu CV, cùng quyền truy cập và quy trình xóa.
  Purge xử lý cả file gắn Candidate lẫn target đã được xác nhận. Không ghi text,
  tên, email, phone hoặc link Meet vào audit; chỉ UUID, revision và cờ thao tác.

## Google Calendar

- ASSUMED: một lịch riêng cho ATS, một chiều ATS → Google. Không sửa sự kiện cá
  nhân; không đồng bộ ngược khi sửa trực tiếp trên Google. Không tự gửi khách mời.
- `calendar_revision` và `calendar_synced_revision` mặc định 0; ràng buộc
  `0 <= synced <= current`. `calendar_meeting_url` chỉ nhận HTTPS Meet đúng mẫu;
  dữ liệu này bị xóa ngay khi freeze hồ sơ và trong purge. Trạng thái sync được
  tính từ revision/outbox.
- Tạo, đổi giờ/thời lượng/vòng và hủy tăng revision, ghi outbox cùng transaction.
  Retry khi đang pending không thêm giao mới. Sau một lần gửi lỗi HR thấy failed
  và có thể thử lại, kể cả hệ thống đang giữ lịch tự retry.
- W3 chỉ nhận UUID lịch/revision, đọc snapshot mới nhất bằng token giới hạn
  `calendar:sync`. Snapshot không có tên, email, CV, ghi chú hay người phỏng vấn.
- Google ID `ats` + UUID bỏ gạch. Private metadata gắn ID ATS và revision;
  ETag `If-Match` chống ghi đè lần mới, 409/412 đọc lại, 404/410 khi hủy thành công.
  Retry một lần giao không tạo thêm lịch. Sự kiện khác metadata bị từ chối sửa.
- OAuth được n8n quản lý; HTTP 401 vẫn được ném trong helper để n8n có thể refresh
  token. Chỉ chuẩn hóa 404/409/410/412 cho thuật toán đồng bộ. Không theo redirect;
  lỗi HTTP được thay bằng thông báo cố định, không giữ header/body gốc trong error.
- Callback cần đúng delivery/interview/Google ID và revision hiện hành. Bản cũ
  không đánh dấu lịch mới đã đồng bộ; cờ `cancelled` phải khớp trạng thái hiện
  tại. W3 chỉ ACK khi ATS trả `applied:true`, nếu không sẽ đọc lại để đối soát.
  Link hồ sơ Google luôn quay về ATS có auth.
- Freeze tăng revision, xóa link Meet và ghi yêu cầu gỡ lịch trong cùng giao
  dịch. Nếu endpoint đã tồn tại nhưng tạm tắt, vẫn giữ outbox gỡ lịch; chỉ gửi
  khi bật lại. Callback muộn không thể khôi phục link. UI không đọc lịch của
  hồ sơ đã xóa/hết hạn; service vẫn nhận projection hủy tối thiểu để dọn lịch.
- Tạo Meet là tùy chọn cho sự kiện mới; chờ Meet pending rồi thử lại cùng ID.
  Thư mời/ICS hiện tại vẫn cần HR xác nhận; danh sách người phỏng vấn ở lại ATS.

## Migration, triển khai và rollback

Migration mới 0015/0016 là additive. Apply trước khi chạy binary mới; không sửa
0001–0014. Chỉ DB kiểm thử cục bộ được áp dụng trong lượt triển khai này.

Khi rollback ứng dụng, tắt Calendar ở Cài đặt, dừng worker mới và dùng bản vá
bảo mật trước đó; giữ schema mở rộng. Không downgrade DB production như thao tác
rollback thông thường: có thể mất metadata duyệt/link lịch; 0015 sẽ từ chối
constraint cũ nếu còn token chứa scope calendar (kể cả token đã revoke).

Google OAuth/lịch thật cần vận hành cấu hình trong n8n theo README. UNKNOWN:
tài khoản Google cá nhân hay Workspace và chính sách tổ chức. Lượt này không gửi
CV thật, không gửi Google/Telegram/SMTP ra ngoài; SMTP thử ở Mailpit loopback.

## Kiểm thử

- API dùng PostgreSQL thật, CV DOCX giả, LocalStorage và FakeLLM; kiểm quyền,
  hai chiều retry, dữ liệu bị cấm, source/hash, consent, marker xóa và stale receipt.
- Ma trận quyền bắt buộc bổ sung 8 endpoint × 9 loại principal, giữ kiểm kê OpenAPI.
- Node W3 kiểm tạo/lặp/đổi/hủy, 409/412, pending Meet, OAuth transport, lỗi kín
  và xóa dữ liệu đúng lúc Google đang tạo sự kiện.
- Trình duyệt dùng API/DB thật → receiver HMAC → thuật toán node W3 → Google HTTP
  mô phỏng → callback có scope. Không đồng nhất kết quả mô phỏng với Google thật.
- n8n thật: import/publish cả năm workflow; riêng W3 kiểm HMAC/ACK, chữ ký sai và
  timestamp cũ bằng integration.test (không gọi Google). Google thật: NOT TESTED.
