# Kết nối Google Calendar thật trên n8n local

VERIFIED 2026-12-08: đã khởi động lại Docker, PostgreSQL/Redis/Mailpit, API CV
giả, frontend production và n8n/bridge. Web/API/n8n/Mailpit trả HTTP 200; bridge
đến ATS đạt. Token ATS hết hạn đã được thay bằng token cùng scope calendar:sync,
giữ Calendar ID và Google credential hiện có. W3 HMAC/ACK và từ chối chữ ký sai
đạt. Credential Google vẫn chưa có Client ID/OAuth token; Calendar ID chưa được
cấu hình cho lịch thử riêng. Google thật vẫn NOT TESTED.

Helper kiểm thử manual đã chuẩn bị ở
`src/backend/var/google-calendar-live/smoke_google_calendar.py`; chỉ chạy sau khi
chủ tài khoản hoàn tất OAuth/lịch riêng và bật Calendar. Helper kiểm UUID fixture,
CSRF, tạo → đổi → hủy, giữ metadata/outbox để dọn đúng sự kiện nếu lỗi. Bằng chứng
ATS receipt được phân biệt với xác nhận trạng thái Google độc lập.

VERIFIED 2026-12-06: n8n 2.49.7 đã được chuyển sang volume riêng
`hr-ats-calendar-live-n8n-state`, callback OAuth đúng cổng 35678 và bridge nội bộ
đến API chứa CV giả. W3 đã gắn credential riêng; đồng bộ ATS đang tắt để chờ
người dùng chọn lịch và cấp quyền Google. Google thật: NOT TESTED cho tới bước 5.

## 1. Đăng nhập n8n

Mở [n8n](http://localhost:35678), dùng tài khoản demo đã cung cấp trong
[báo cáo gói nâng cấp](releases/upgrade-cv-review-calendar-2026-12-06.md).
Đổi mật khẩu tài khoản n8n sang mật khẩu riêng trong Settings trước khi lưu
OAuth thật. Không gửi mật khẩu hay Client Secret trong chat.

Trong **Credentials**, mở **Google Calendar ATS - Connect account**. OAuth
Redirect URL đã kiểm chứng là:

```text
http://localhost:35678/rest/oauth2-credential/callback
```

## 2. Tạo OAuth Client trên Google Cloud

Nếu đã có client phù hợp thì thêm redirect URI ở trên vào client đó.
Nếu chưa có, làm theo thứ tự:

1. Mở [Google Cloud Console](https://console.cloud.google.com), tạo/chọn project
   dành cho ATS. Vào **APIs & Services → Library**, tìm **Google Calendar API**
   và bật Enable.
2. Vào **Google Auth Platform**. Điền Branding: tên ứng dụng, email hỗ trợ và
   email liên hệ của bạn. Với Gmail cá nhân chọn **External**; với Workspace chỉ
   chọn **Internal** nếu tài khoản/project thuộc tổ chức phù hợp.
3. Nếu External/Testing, vào **Audience → Test users**, thêm chính tài khoản sẽ
   kết nối lịch. Trong Data Access, cấu hình scope sự kiện Calendar:
   `https://www.googleapis.com/auth/calendar.events`.
4. Vào **Clients → Create client → Web application**, đặt tên dễ nhận biết.
   Thêm đúng URI ở mục 1 vào **Authorized redirect URIs**, rồi tạo client.
5. Nhập **Client ID** và **Client Secret** trực tiếp vào credential Google trên
   n8n; lưu. Nhấn **Sign in with Google**, tự đăng nhập và xem/cấp quyền.
   Khi hoàn tất, credential phải báo kết nối thành công.

Localhost dùng HTTP được hỗ trợ cho OAuth development; không cần mở port máy
ra Internet. External/Testing có thể phải kết nối lại sau 7 ngày. Nguồn:
[n8n Google OAuth single service](https://docs.n8n.io/integrations/builtin/credentials/google/oauth-single-service).

## 3. Tạo lịch riêng và lấy Calendar ID

Trong [Google Calendar](https://calendar.google.com): **Settings → Add calendar →
Create new calendar**. Đặt tên **HR ATS - kiểm thử**, timezone **Asia/Ho_Chi_Minh**.
Chọn lịch vừa tạo → **Settings and sharing → Integrate calendar → Calendar ID**.
Dùng đúng Calendar ID, không dùng đường dẫn iCal hoặc địa chỉ chia sẻ công khai.
[Hướng dẫn vị trí Calendar ID của Google](https://support.google.com/calendar/answer/44105).

Trong n8n **Credentials → ATS live lab - Calendar Service**, dán Calendar ID vào
**Google Calendar ID** rồi lưu. API origin, Web origin và service token đã được
chuẩn bị. Giữ **Create Google Meet** tắt trong lần thử Calendar đầu tiên.
Tài khoản Google đã kết nối phải có quyền ghi vào lịch này.

## 4. Kiểm tra W3

Mở workflow **HR ATS - Đồng bộ Google Calendar**. Node Verify dùng
**ATS live lab - Signing Key**; node Sync dùng **ATS live lab - Calendar Service**
và **Google Calendar ATS - Connect account**. Workflow đã publish; nếu giao diện
báo còn thay đổi chưa publish, publish phiên bản chứa các credential trên.

Không ghi Client Secret/token vào workflow JSON. Hệ thống không lưu dữ liệu
execution. Không xóa volume n8n hoặc thư mục cấu hình local khi vẫn cần kết nối.

## 5. Kiểm thử thật với dữ liệu giả

Sau khi hoàn thành mục 1–4, báo lại **Đã kết nối và lưu Calendar ID**. Agent sẽ
bật riêng Calendar trong ATS lab, chạy và lưu bằng chứng:

| Bước | Điều kiện đạt |
|---|---|
| Tạo phỏng vấn giả | W3 thành công, ATS synced revision 1, đúng một Google ID `ats` + UUID |
| Đổi giờ/thời lượng | Cùng Google ID, revision 2 synced, giờ Việt Nam đúng |
| Hủy | Revision 3 synced, link Meet null, lịch Google đã bị gỡ |
| Gửi lại bản hủy | Thành công mà không tạo sự kiện mới |

Google chỉ nhận số vòng, thời gian và link hồ sơ ATS có đăng nhập. Không có tên,
email/CV/ghi chú hay khách mời. Khi thử lỗi, không tự thao tác trên lịch cá nhân;
giữ outbox để tiếp tục dọn sự kiện giả bằng đúng ID đã tạo.

## Lỗi thường gặp

| Lỗi | Cách xử lý |
|---|---|
| redirect_uri_mismatch | Chép URI từ n8n vào Google Client, giữ nguyên localhost, cổng và path |
| access_denied | Kiểm tra Test users hoặc chính sách Workspace; dùng đúng tài khoản |
| invalid_client | Nhập lại ID/Secret trực tiếp vào n8n; không dán vào chat |
| Calendar 404/403 | Kiểm tra Calendar ID và quyền ghi của tài khoản OAuth |
| Hết quyền sau vài ngày | External/Testing có thời hạn token; kết nối lại trong credential |

## Trạng thái môi trường đã chuẩn bị

- n8n: http://localhost:35678, dữ liệu credential mã hóa trong named volume.
- ATS: http://localhost:3000, chỉ CV/tài khoản giả; LLM và embedding vẫn fake,
  email vào Mailpit local. API ở localhost:8000.
- Cấu hình và helper lab nằm ở `src/backend/var/google-calendar-live/`, đã ignore
  khỏi Git. DB giả giữ lại qua restart để không mất outbox khi thử Google.
- HTTP bridge chỉ nghe loopback trong network n8n và chỉ nhận các route Calendar
  đã chỉ định; không nới validator URL của ứng dụng hoặc bỏ kiểm tra TLS.
- Google credentials chưa được xuất ra file hoặc đưa vào repo.
