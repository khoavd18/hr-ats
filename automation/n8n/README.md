# Workflow Telegram cho HR ATS

Các template dùng HTTPS của profile `automation`. Dùng cùng project n8n
cho các workflow và Data Table.

1. Khởi động profile theo [hướng dẫn triển khai](../../docs/deploy.md), rồi
   tạo owner trong n8n từ mạng quản trị.
2. Từ gốc repo, chạy `sh automation/n8n/import-workflows.sh` để import
   bản chưa publish. Chỉ chạy lại khi muốn thay template có cùng workflow
   ID. Xuất bản sao workflow đã chỉnh cục bộ trước khi import đè.
3. Tạo credential **HR ATS Webhook Signing**. Signing Key khớp
   `INTEGRATION_WEBHOOK_SECRET`. ATS Web Origin là origin của giao diện ATS,
   ví dụ `https://ats.example.com`.
4. Tạo Data Table `hr_ats_delivered_events` với cột `event_id` kiểu String.
   Chọn bảng đó ở **Find sent event** và **Record sent event**. Nếu cần ánh
   xạ lại cột ghi, dùng `{{ $("Verify HR ATS Event").first().json.event_id }}`.
5. Chọn Signing credential cho **Verify HR ATS Event** và chọn credential
   Telegram, Chat ID cho **Send Telegram**. Publish khi các cài đặt đã được
   kiểm tra. File JSON đặt sẵn path và không chứa credential.
6. Bật `INTEGRATION_WEBHOOKS_ENABLED` trên API, worker và Beat. Với W5, đặt
   `N8N_OVERDUE_USER_ID` theo tài khoản nhận nhắc và tắt cơ chế T34
   `N8N_OVERDUE_ENABLED` trước khi chuyển. Bật từng loại thông báo từ
   **Cài đặt → Tích hợp**.

Các lần retry ở ATS giữ nguyên ID. Workflow ghi ID sau khi Telegram xác
nhận gửi và trước ACK. Nếu n8n dừng giữa lúc nhận xác nhận Telegram và
lưu ID, lần gửi lại có thể tạo thêm một tin. Chỉ dùng bảng này cho các
lượt gửi của ATS. Tránh gửi song song thủ công cùng một ID.

## Kịch bản demo chung

1. Dùng dữ liệu tuyển dụng giả và chat Telegram demo. Trong ATS, mở
   **Cài đặt → Tích hợp**, bật các mục đã publish và bấm **Gửi thử**.
2. Chấm hồ sơ giả (W1), chuyển stage rồi đặt và hủy một lịch giả (W2).
   Mở link trong tin nhắn để kiểm ATS yêu cầu đăng nhập và quyền hồ sơ.
3. Tạo một việc giả đã quá hạn cho tài khoản demo (W5). Vào ngày chưa có
   thông báo cùng loại, chạy tác vụ xếp hàng W5 với worker đã bật, hoặc
   đợi lịch 8:00 giờ Việt Nam.
4. Chạy tác vụ báo cáo ngày (W4) hoặc đợi lịch 18:00. Telegram nhận bản
   tổng hợp ngày. Đối chiếu trạng thái trong **Nhật ký gửi**.

## W3 · Google Calendar (T41)

Hướng dẫn cho máy local đang dùng cổng 35678:
[Kết nối OAuth, Calendar ID và kiểm thử thật](../../docs/google-calendar-live.md).

VERIFIED: W3 được duyệt cùng gói CV cần kiểm tra ngày 2026-12-06. Workflow
`workflows/calendar.json` dùng `Verify HR ATS Event` và `Sync HR ATS Google Calendar`.
W3 không cần Data Table: ID Google tất định, revision và ETag xử lý gửi lặp.
Bốn workflow chat giữ cấu hình cũ.

1. Áp dụng `uv run alembic upgrade head` tại `src/backend/` để có migration
   `0015_google_calendar` và `0016_cv_review_queue`; build lại API/worker/web/n8n.
   Không sửa migration cũ đã áp dụng.
2. Tạo một lịch Google riêng cho ATS, lấy Calendar ID. Tài khoản kết nối cần
   quyền ghi lịch đó; chia sẻ lịch nội bộ theo nhu cầu của team.
3. Tạo Google OAuth client và chọn credential **Google Calendar OAuth2 API**
   trong n8n. Dùng redirect URI n8n cung cấp, kết nối tài khoản được duyệt.
   [Hướng dẫn Google credential](https://docs.n8n.io/integrations/builtin/credentials/google/).
4. Cấp token ATS cho tài khoản bảo trợ đang hoạt động và có quyền với các Job
   cần đồng bộ. Ví dụ từ `src/backend/` (thay placeholder bằng UUID thật):

   ```powershell
   uv run python -m app.scripts.integration_token issue --sponsor "UUID_USER" --scope calendar:sync --expires-in-days 30
   ```

   Lưu token vào credential n8n/kho bí mật, không vào workflow JSON.
5. Tạo **HR ATS Calendar Service**: API origin không có path, Web origin nếu
   khác API, token và Calendar ID. Production dùng origin HTTPS của ATS qua
   Caddy; `localhost` trong container là chính container đó. Chỉ HTTP loopback
   được chấp nhận khi thử local. Không tắt kiểm tra TLS để sửa lỗi kết nối.
6. `Create Google Meet` tùy chọn khi tạo sự kiện mới, cần tài khoản/lịch hỗ trợ
   Meet. Import `calendar.json`, chọn credential ký, Calendar Service và Google
   OAuth trên các node, rồi publish. Giữ tắt lưu execution như workflow khác.
7. ATS → **Cài đặt → Tích hợp → Đồng bộ Google Calendar**: bật và gửi thử.
   Phép gửi thử chỉ kiểm HMAC/ACK và workflow; không gọi Google hay kiểm OAuth.
   Tạo lịch phỏng vấn giả để kiểm toàn luồng.
8. Đổi giờ/thời lượng, đồng bộ lại và hủy lịch giả. Kiểm một sự kiện Google cho
   một lịch ATS. HR xem trạng thái/link Meet trong hồ sơ. Lỗi Google được tự thử
   lại; HR cũng có thể đồng bộ lại sau khi quản trị sửa kết nối.

Calendar chỉ có tiêu đề cố định, số vòng, thời gian và link hồ sơ có đăng nhập.
Người phỏng vấn tự do, email ứng viên, CV và ghi chú ở lại ATS; không có khách
mời Google. Thư mời/ICS vẫn do HR xác nhận trong ATS. Không sửa sự kiện không có
private metadata ATS đúng ID, không nhập thay đổi thủ công từ Google về ATS.

Khi hồ sơ bị đóng băng để xóa dữ liệu, ATS xóa link Meet ngay và ghi yêu cầu gỡ
lịch. Endpoint tạm tắt vẫn giữ yêu cầu này, bật lại mới gửi; không xóa endpoint
hoặc outbox trước khi hoàn tất dọn lịch. W3 chỉ ACK sau receipt `applied:true`,
đọc lại khi lịch đổi hoặc hồ sơ bị xóa giữa lúc Google đang xử lý.

Kiểm node không cần Google: `node --test automation/n8n/tests/calendar.test.cjs`.
Kiểm trình duyệt dùng `tests.ranking_browser_server` và
`e2e/cv-review-calendar.spec.ts`; receiver chạy thuật toán W3 với Google HTTP mô
phỏng trên loopback, token ATS của DB thử riêng. Google OAuth/tài khoản thật:
NOT TESTED cho tới khi vận hành chủ động kết nối.
