# Workflow Telegram cho HR ATS

Các template dùng HTTPS của profile `automation`. Dùng cùng project n8n;
Data Table dành cho W1/W2/W5. W3 dùng revision/ETag; W4 dùng approval và
delivery trong ATS theo phần T45 bên dưới.

1. Khởi động profile theo [hướng dẫn triển khai](../../docs/deploy.md), rồi
   tạo owner trong n8n từ mạng quản trị.
2. Từ gốc repo, chạy `sh automation/n8n/import-workflows.sh` để import
   bản chưa publish. Chỉ chạy lại khi muốn thay template có cùng workflow
   ID. Xuất bản sao workflow đã chỉnh cục bộ trước khi import đè.
3. Tạo credential **HR ATS Webhook Signing**. Signing Key khớp
   `INTEGRATION_WEBHOOK_SECRET`. ATS Web Origin là origin của giao diện ATS,
   ví dụ `https://ats.example.com`.
4. Với W1/W2/W5, tạo Data Table `hr_ats_delivered_events` với cột `event_id` kiểu String.
   Chọn bảng đó ở **Find sent event** và **Record sent event**. Nếu cần ánh
   xạ lại cột ghi, dùng `{{ $("Verify HR ATS Event").first().json.event_id }}`.
5. Chọn Signing credential cho **Verify HR ATS Event** và chọn credential
   Telegram, Chat ID cho **Send Telegram** của W1/W2/W5. W4 dùng **Send Approved
   HR ATS Report** và credential riêng ở phần T45. Publish khi các cài đặt
   đã được kiểm tra. File JSON đặt sẵn path và không chứa credential.
6. Bật `INTEGRATION_WEBHOOKS_ENABLED` trên API, worker và Beat. Với W5, đặt
   `N8N_OVERDUE_USER_ID` theo tài khoản nhận nhắc và tắt cơ chế T34
   `N8N_OVERDUE_ENABLED` trước khi chuyển. Bật từng loại thông báo từ
   **Cài đặt → Tích hợp**.

Với W1/W2/W5, các lần retry ở ATS giữ nguyên ID. Workflow ghi ID sau khi Telegram xác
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
4. Chạy tác vụ báo cáo ngày (W4) hoặc đợi lịch 18:00 để tạo nháp. Quản lý mở
   **Báo cáo → Báo cáo chờ duyệt**, kiểm tra/sửa/lưu nội dung, chọn Telegram,
   xem trước rồi **Duyệt và gửi**. Kiểm **Kết quả gửi báo cáo**; trước duyệt
   không có email hoặc tin Telegram. Tuần lấy tuần đã kết thúc lúc 08:30 thứ Hai.

## W4 · Báo cáo AI có quản lý duyệt (T45)

VERIFIED: template `workflows/daily-report.json` dùng sự kiện `report.approved`
cho cả báo cáo ngày/tuần. Payload chỉ có ID báo cáo và revision, không nhận CV,
tên Job/người hoặc nhận xét chưa duyệt. `report.daily_ready` cũ bị từ chối.
Lịch chỉ tạo nháp; không thay workflow đang publish bằng cách sửa node gửi
cũ để bỏ qua bước duyệt.

1. Tại `src/backend/`, chạy `uv run alembic upgrade head` để áp dụng migration
   mới `0017_report_approvals` sau 0016; build lại API/worker/web và image n8n
   chứa node/credential T45. Không sửa 0001–0016, không dùng credential live
   hoặc migrate DB thật cho phép thử.
2. Cấp token riêng do admin/lead đang hoạt động bảo trợ, chỉ scope gửi báo cáo:

   ```powershell
   uv run python -m app.scripts.integration_token issue --sponsor "UUID_MANAGER" --scope reports:deliver --expires-in-days 30
   ```

   Lưu token một lần vào credential **HR ATS Approved Reports**, cùng **ATS API
   Origin** mà container n8n truy cập được. Origin không có path, dùng HTTPS
   khi triển khai; HTTP chỉ cho loopback thử local. Không đặt token trong JSON,
   Data Table, log hay ảnh chụp. Scope này không xem nháp hoặc duyệt thay HR.
3. Import template W4, giữ path `/webhook/hr-ats/daily-report`, chọn Signing
   credential ở **Verify HR ATS Event**. Chọn **HR ATS Approved Reports**,
   Telegram credential và Chat ID cố định ở **Send Approved HR ATS Report**.
   W4 không dùng **Find sent event**/**Record sent event** hoặc Data Table.
   Nếu nâng cấp từ W4 cũ, hủy publish bản cũ trước khi publish bản mới để
   tránh hai workflow đăng ký cùng webhook path. Giữ các workflow khác.
4. Publish sau khi kiểm cấu hình; tắt lưu execution thành công/lỗi/thủ công và
   tiến độ node như các workflow khác. Bật thông báo báo cáo trong **Cài đặt →
   Tích hợp**, giữ `INTEGRATION_WEBHOOKS_ENABLED` trên API/worker/Beat. **Gửi thử**
   chỉ kiểm chữ ký/ACK, không gửi nội dung báo cáo hay kiểm quyền token delivery.
5. Dùng nháp và người nhận giả để chạy bước duyệt trong demo phía trên. Node
   claim đúng event/revision trước Telegram, chỉ lấy nội dung bất biến đã duyệt;
   receipt lưu kết quả/message ID. Giao lặp bản sent chỉ ACK. Timeout/crash có
   thể để `sending`/`uncertain`: kiểm kênh nhận trước, không sửa DB để tự gửi lại.
   Chỉ lỗi xác định chưa gửi mới có thao tác thử lại trong ATS.

Kiểm offline ở root: `node --test automation/n8n/tests/report.test.cjs`.
Backend: `uv run pytest tests/api/test_report_approvals.py
tests/api/test_report_delivery.py tests/api/test_scheduled_reports.py` tại
`src/backend/`, dùng FakeLLM, SMTP bộ nhớ và transport Telegram giả/loopback.
Kiểm trình duyệt dùng `tests.ranking_browser_server` và
`e2e/report-approval.spec.ts`.

VERIFIED (2026-12-10): W4 đã import/publish và chạy trên n8n 2.49.7 tách biệt,
đạt 11 kiểm tra bằng ATS/Telegram giả, gồm gửi sau duyệt, replay, lỗi xác định,
timeout và chữ ký sai. Chạy lại từ root (Docker đang bật):

```powershell
docker build -t hr-ats-n8n:t45-local automation/n8n
src/backend/.venv/Scripts/python.exe scripts/smoke-report-n8n.py
```

Linux dùng `src/backend/.venv/bin/python`. Script dùng port 35679 và tự dọn
container/network do chính lượt chạy tạo; không truy cập credential/volume
n8n hiện có. NOT TESTED: Telegram/SMTP/LLM thật hoặc publish T45 lên n8n đang
vận hành. Không hứa exactly-once qua provider bên ngoài.

## W3 · Google Calendar (T41)

Hướng dẫn cho máy local đang dùng cổng 35678:
[Kết nối OAuth, Calendar ID và kiểm thử thật](../../docs/google-calendar-live.md).

VERIFIED: W3 được duyệt cùng gói CV cần kiểm tra ngày 2026-12-06. Workflow
`workflows/calendar.json` dùng `Verify HR ATS Event` và `Sync HR ATS Google Calendar`.
W3 không cần Data Table: ID Google tất định, revision và ETag xử lý gửi lặp.
W1/W2/W5 giữ cấu hình cũ; W4 theo T45 ở trên.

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
