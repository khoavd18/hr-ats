# 09 · Tích hợp n8n

## Quyết định T34

- VERIFIED: W5 đang dùng n8n Community Edition self-host local và một chat
  Telegram riêng. HR dùng Gmail và Zalo. Đợt demo dùng Telegram cho các
  thông báo và báo cáo W4.
- UNKNOWN: Gmail cá nhân hay Google Workspace, nguồn CV thật và đích Zalo
  khi triển khai. Danh sách sự kiện nghiệp vụ yêu cầu gồm `cv.scored`,
  `application.stage_changed`, `interview.scheduled`, `interview.cancelled`,
  `task.overdue` và `report.approved` (T45 thay `report.daily_ready` cũ).
- VERIFIED: hướng dẫn n8n cho phép dùng Community Edition self-host cho
  workflow nội bộ. Việc host n8n như một dịch vụ hoặc cho khách ngoài tổ
  chức tạo hay cấu hình workflow cần giấy phép thương mại. Cần xác nhận
  với n8n trước khi đưa mô hình bán cho khách vào phạm vi triển khai.
  [Hướng dẫn giấy phép n8n](https://support.n8n.io/article/can-i-use-your-license-for-my-use-case)
- VERIFIED: SAML SSO thuộc Business/Enterprise và external secrets thuộc
  Enterprise theo tài liệu n8n. Demo Community Edition dùng credential
  được mã hóa của n8n. [SAML](https://docs.n8n.io/administer/manage-users-and-access/verify-user-identity/use-saml/)
  [External secrets](https://docs.n8n.io/administer/manage-credentials/use-external-secret-stores/)

## Hợp đồng outbox T35

- Mỗi bản giao có một UUID v4 `event_id`, `event_type`, `version: 1` và
  `data` theo schema cố định. `integration.test` có `data: {}`.
  `task.overdue_summary` có `data: {"overdue_count": 1}` với số nguyên dương.
  `task.overdue_summary` là tên của bản thử T34. T39 bổ sung schema sự kiện
  nghiệp vụ có ID nội bộ, stage, mức AI và link hồ sơ theo nhu cầu của thông
  báo. Link dùng tuyến ATS có đăng nhập và kiểm quyền hiện hành.
- Celery ký UTF-8 của chuỗi
  `ASCII(timestamp) + "." + ASCII(path) + "." + raw_body` bằng HMAC-SHA256.
  Gửi timestamp Unix giây qua `X-HR-ATS-Timestamp` và chữ ký dạng
  `v1=<lowercase hex>` qua `X-HR-ATS-Signature`. Receiver so sánh hằng
  thời gian trước khi đọc JSON, chấp nhận lệch đồng hồ tối đa 300 giây,
  rồi chống xử lý lại theo `event_id`. Khóa ký nằm trong cấu hình vận hành.
- Lặp lại cùng bản giao sau 1, 5, 15 phút nếu thiếu ACK. Mỗi lần ký lại với
  timestamp hiện tại, giữ nguyên ID và nội dung. HTTP 2xx với JSON
  `{"received": true, "event_id": "..."}` xác nhận đã xử lý. Lỗi kết nối,
  HTTP 429 hoặc 5xx tiếp tục thử lại mỗi 15 phút sau các lượt đầu để gửi bù
  khi n8n hoạt động lại. Với lỗi hợp đồng khác, dừng sau bốn lượt và hiển
  thị thất bại ở T38. Bản giao hết hạn dừng theo quy tắc của từng sự kiện.
- Chỉ gửi tới origin n8n do vận hành đặt, với path production
  `/webhook/hr-ats/…`. Dùng HTTPS khi triển khai, cho phép HTTP loopback
  khi phát triển. Không theo redirect. T35 chạy opt-in. Workflow Header
  Auth của W5 chỉ dùng khi luồng HMAC đang tắt.

## T39 · Thông báo Telegram

| Loại | Sự kiện | Metadata |
|---|---|---|
| W1 | `cv.scored` | UUID hồ sơ ứng tuyển và mức AI |
| W2 | `application.stage_changed` | UUID hồ sơ ứng tuyển và stage đích |
| W2 | `interview.scheduled`, `interview.cancelled` | UUID hồ sơ ứng tuyển và thời điểm lịch |
| W5 | `task.overdue` | Số việc theo quyền của tài khoản đã chọn |

Tên Job và recruiter chưa đưa vào payload. Link trực tiếp dùng
`/applications/{id}` và ATS kiểm lại quyền trên hồ sơ sau đăng nhập.
T39 ghi sự kiện W1/W2 cùng transaction nghiệp vụ. Thao tác hủy lịch giữ
bản ghi để audit và giữ nguyên stage ứng viên. W5 chỉ chạy ở một trong
hai chế độ gửi và bỏ bản giao đã qua nửa đêm Việt Nam.

Nodes n8n kiểm HMAC bằng credential mã hóa và từ chối chữ ký sai hoặc
timestamp cũ. Chỉ gửi nội dung theo template. Chi tiết import, Data
Table và credential ở [automation/n8n](../../automation/n8n/README.md).

## T40/T45 · W4 gửi báo cáo đã được quản lý duyệt

VERIFIED: T45 thay W4 tự gửi ngày trước đây. Lịch 18:00 ngày/08:30 thứ Hai
chỉ tạo nháp trong ATS. Quản lý kiểm tra số liệu/nhận xét, chọn Telegram và
xác nhận duyệt. Cùng endpoint `/webhook/hr-ats/daily-report` nhận cả bản ngày
và tuần, sự kiện `report.approved` chỉ có `data: {report_id,revision}`; event
`report.daily_ready` cũ bị từ chối.

Sau HMAC, node **Send Approved HR ATS Report** dùng token `reports:deliver`
để claim đúng event/revision, lấy nội dung đã chốt rồi mới gọi Telegram.
Receipt ghi `sent` và message ID, hoặc `failed`/`uncertain`. Bản đã sent chỉ
ACK khi giao lặp; trạng thái đang gửi/không chắc chắn không tự gọi Telegram
lần nữa. Bản thất bại xác định được quản lý thử lại trong ATS. W4 dùng trạng
thái delivery trong ATS, không Data Table của các workflow thông báo khác.
Số liệu giữ nhãn KPI draft; số lịch phỏng vấn không chứng minh đã diễn ra.
Chi tiết approval, quyền và giới hạn gửi trùng: [spec 11](11-ai-report-approval.md).

## Token và ranh giới dữ liệu

T36 dùng principal `integration` riêng, token ngẫu nhiên băm khi lưu, có
scope theo phương thức và đường dẫn, hết hạn hoặc thu hồi được, có giới
hạn tần suất và audit tối thiểu. Token được gắn với tài khoản ATS đang hoạt
động. Tạo việc và đọc báo cáo vẫn kiểm quyền nghiệp vụ của tài khoản đó.
Token dịch vụ và khóa HMAC phục vụ hai chiều xác thực riêng.

| Scope | Endpoint | Quyền |
|---|---|---|
| `tasks:create` | `POST /api/v1/integrations/tasks` | Tạo việc và trả ID của việc vừa tạo |
| `reports:summary` | `GET /api/v1/integrations/reports/summary` | Đọc số liệu tổng hợp |
| `cv:upload` | `POST /api/v1/integrations/cv-files` | Dành cho T42, trả 403 đến khi có duyệt và luồng consent |
| `calendar:sync` | `GET /api/v1/integrations/calendar/interviews/{id}`, `POST …/{id}/receipt` | T41: chiếu lịch tối thiểu và xác nhận đồng bộ, kiểm quyền Job hiện hành |
| `reports:deliver` | `POST /api/v1/integrations/reports/{id}/claim`, `POST …/{id}/receipt` | T45: chỉ lấy/ghi nhận bản đã duyệt, bảo trợ phải là quản lý đang hoạt động |

Người vận hành cấp và thu hồi token trên máy chủ bằng
`uv run python -m app.scripts.integration_token` tại `src/backend/`.
Lệnh `issue` nhận `--sponsor <user_uuid>`, một hoặc nhiều `--scope` và
`--expires-in-days <1..365>`. Lưu đầu ra token một lần vào kho bí mật;
ID thu hồi được ghi riêng qua stderr. Lệnh `revoke <token_id>` thu hồi
ngay cho các request sau đó. Giới hạn mặc định 30 request/phút/token.

n8n có thể gửi thông báo nội bộ và xuất số liệu tổng hợp đã duyệt. Scope
`reports:summary` không thay quyền `reports:deliver`; token gửi báo cáo không
được xem nháp, duyệt, sửa nội dung hay chọn đích. Payload
chỉ dùng trường có trong schema của sự kiện. CV, tên ứng viên, email,
điện thoại, ghi chú tự do và ID ứng viên trực tiếp không đi vào webhook
hay nhật ký gửi. Link hồ sơ phải đi qua xác thực, phân quyền trong ATS.
n8n không trực tiếp truy cập DB ATS, đổi stage, gửi email từ chối, gửi
offer, xóa hồ sơ hoặc tự quyết định loại ứng viên. T41 đã được duyệt bên dưới;
T42–T43 vẫn cần duyệt riêng.

## T41 · Google Calendar W3

VERIFIED: người dùng duyệt T41 với Google Calendar và dữ liệu giả ngày
2026-12-06. ASSUMED: đồng bộ một chiều vào một lịch riêng cho ATS. Credential
OAuth Google và token dịch vụ được lưu mã hóa trong n8n, không đưa ra trình duyệt ATS.

- Tạo/đổi giờ, thời lượng, vòng/hủy lịch tăng `interviews.calendar_revision`
  và ghi `interview.calendar_changed` cùng transaction. Payload chỉ có
  `interview_id` và `revision`; W2 Telegram giữ hợp đồng hiện tại.
- W3 tại `/webhook/hr-ats/calendar` kiểm HMAC rồi đọc trạng thái mới nhất qua
  token `calendar:sync`. Đầu ra gồm UUID, revision, vòng, start/end, cờ hủy và
  đường dẫn hồ sơ. Không có tên/email/CV/ghi chú/người phỏng vấn tự do.
- ID Google là `ats` + UUID lịch bỏ dấu gạch. Node chỉ sửa sự kiện có private
  metadata ATS đúng ID; dùng revision và `If-Match` ETag, xử lý 409/412 bằng đọc
  lại. Hủy 404/410 là thành công. Google không tự gửi thư mời; `sendUpdates=none`,
  không có `attendees`. Danh sách người phỏng vấn và thư có xác nhận vẫn ở ATS.
- Có thể bật tạo Meet trong credential. Khi Meet còn pending, thử lại cùng ID;
  không tạo một sự kiện khác. Callback chỉ nhận URL Meet đúng mẫu, đúng ID giao
  và revision hiện hành; bản cũ không đánh dấu phiên bản mới là đã đồng bộ.
- HR xem trạng thái/link Meet và gửi lại trong hồ sơ; admin bật/tắt/gửi thử ở
  Cài đặt → Tích hợp. HTTP timeout riêng W3 là 30 giây; retry giữ ID giao cũ.

Triển khai và credential: [n8n README](../../automation/n8n/README.md).
Nguồn: [Google Events insert](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert),
[conditional modification](https://developers.google.com/workspace/calendar/api/guides/version-resources).
Google thật và tài khoản công ty: NOT TESTED cho tới khi vận hành cấu hình và chạy thử.

## W5 hiện tại · Nhắc việc quá hạn qua n8n

Dự án cá nhân dùng n8n Community Edition local và một chat Telegram riêng.
Celery tạo bản nhắc lúc 8:00 giờ Việt Nam khi tích hợp được bật. Mỗi ngày có
tối đa một bản nhắc cho tài khoản đã chọn. Nguồn đếm là mục **Việc của tôi**
của tài khoản đang hoạt động, với quyền Job hiện hành tại lúc chụp số đếm.
Chỉ đếm việc `todo` hoặc `doing` có `due_at` trước lúc chạy. Số 0 bỏ qua.

## Webhook T34 cũ · Nhắc việc cá nhân

Mục này chỉ áp dụng nhánh Header Auth T34. W4 T45 dùng HMAC và claim/receipt
như phần trên; không dùng payload hoặc quy tắc gửi lại của nhánh này.

Workflow local dùng **Production URL** và Header Auth `X-HR-ATS-Key`.
Celery POST đúng bốn trường sau.

```json
{
  "event_id": "c8db9a82-3a46-4c62-9b4c-21b987819570",
  "event_type": "task.overdue_summary",
  "version": 1,
  "overdue_count": 1
}
```

Sau khi Telegram gửi thành công, **Respond to Webhook** trả HTTP 2xx và JSON
như dưới đây. Nếu node Telegram lỗi, cấu hình node ở chế độ dừng workflow.

```javascript
{{ { received: true, event_id: $('Webhook').first().json.body.event_id } }}
```

Đặt **Respond With** thành **JSON** và **Response Body** thành **Expression**.
Tên `Webhook` trong biểu thức phải khớp với tên node nhận HTTP.

PostgreSQL giữ bản nhắc và trạng thái gửi. Beat gọi worker mỗi phút để lấy
một bản đến lượt. Khi thiếu phản hồi hợp lệ, worker gửi lại cùng ID và số
đếm sau 1, 5, 15 phút, rồi mỗi 15 phút trong cùng ngày theo giờ Việt Nam.
Bản nhắc hết hạn lúc nửa đêm để tránh hiển thị số đếm cũ như số hôm nay.
Số đếm thuộc thời điểm tạo bản nhắc. Nếu Telegram đã nhận tin
nhưng ATS mất phản hồi, workflow lab có thể gửi trùng ở lần thử lại. Khi mở
rộng tích hợp cần xử lý ID lặp phía nhận. Thông tin kết nối nằm trong cấu
hình môi trường của người vận hành. Payload không có dữ liệu ứng viên,
tên việc hoặc định danh tài khoản ATS.

Trong **Workflow settings** của n8n, tắt lưu execution thành công, execution
lỗi, execution thủ công và tiến độ từng node. Node Webhook xử lý header xác
thực, nên để lịch sử gửi trong ATS. [Tài liệu cấu hình n8n](https://docs.n8n.io/build/manage-workflows/configure-workflow-settings#save-failed-production-executions)

## Bật và thử trên máy

1. Dùng workflow n8n local đã publish và chat Telegram của chính tài khoản
   ATS sẽ chọn. Trong trình duyệt đã đăng nhập ATS, xem response của
   `GET /api/v1/auth/me` tại **DevTools → Network** và chép trường `id`.
2. Điền bốn dòng dưới đây vào `.env` ở gốc repo. Dùng cổng và đường dẫn
   thực tế, khóa Header Auth của webhook và UUID vừa lấy. Với worker trong
   Docker Desktop gọi về máy host, dùng `host.docker.internal` trong URL.

   ```dotenv
   N8N_OVERDUE_ENABLED=true
   N8N_OVERDUE_WEBHOOK_URL=http://127.0.0.1:5678/webhook/hr-ats/task-overdue
   N8N_OVERDUE_WEBHOOK_KEY=
   N8N_OVERDUE_USER_ID=
   ```

3. Tại `src/backend/`, chạy `uv run alembic upgrade head`. Sau đó khởi động
   lại Celery worker và Beat theo README để nạp cấu hình mới.
4. Trong ATS dev, dùng tài khoản đã chọn và tạo một việc giả đã quá hạn
   cùng một việc giả còn hạn. Thử vào một ngày chưa tạo bản nhắc cho tài
   khoản này. Với worker đang chạy, từ `src/backend/` gọi:

   ```powershell
   uv run celery -A app.workers.celery_app call queue_overdue_webhook
   ```

   Beat sẽ đẩy bản nhắc trong lượt kiểm tra tiếp theo, khoảng một phút.
   Nếu đang thử chỉ với worker, chờ worker ghi log hoàn thành tác vụ trên
   rồi gọi `uv run celery -A app.workers.celery_app call deliver_overdue_webhook`.
   Telegram báo **1 việc quá hạn** nếu đó là việc quá hạn duy nhất của tài
   khoản. Gọi lại cả hai tác vụ trong ngày để kiểm chống gửi lại.
5. Muốn tạm dừng, đặt `N8N_OVERDUE_ENABLED=false` rồi khởi động lại worker
   và Beat. Các tác vụ email hiện có dùng lịch và cấu hình riêng.
