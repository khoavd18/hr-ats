# 07 · Bảo mật và dữ liệu cá nhân

T36 giới hạn principal dịch vụ vào các scope được liệt kê trong spec 09.
Token ngẫu nhiên 256 bit lưu bằng SHA-256, có hạn dùng và thu hồi được.
Scope và quyền hiện hành của tài khoản bảo trợ đều được kiểm. API nghiệp vụ
của trình duyệt vẫn yêu cầu session và CSRF hiện hành. Audit chỉ giữ ID
token, scope và kết quả cấp quyền.

T41/T44 (VERIFIED: người dùng duyệt 2026-12-06): xem [spec 10](10-cv-review-calendar.md).
Text hiệu chỉnh là dữ liệu CV và phải qua guard PII như file gốc. Khớp email từ
nguồn nhận tự động chỉ được cập nhật hồ sơ sau khi HR xác nhận đúng target,
worker kiểm lại danh tính và quyền hiện hành; không suy diễn consent. Google
chỉ nhận metadata lịch tối thiểu, không có liên hệ/CV/ghi chú. Freeze hồ sơ xóa
link Meet ngay, ghi outbox gỡ lịch kể cả khi endpoint đang tạm tắt; receipt cũ
không thể ghi lại link. OAuth chỉ ở credential n8n, scope ATS `calendar:sync`
không cấp quyền upload CV, đổi stage hoặc gửi email.

CV là dữ liệu cá nhân, thuộc phạm vi Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Phần pháp lý cần pháp chế xác nhận trước khi chạy thật; code phải sẵn các cơ chế dưới đây.

## Phân quyền
| Hành động | admin | lead | recruiter |
|---|---|---|---|
| Xem Job | Tất cả | Tất cả | Job là owner/member |
| Tạo Job (T13) | Có, gán owner | Có, gán owner | Có, owner là mình |
| Sửa Job, quản lý thành viên (T13) | Tất cả | Tất cả | Job là owner/member |
| Đổi owner Job (T13) | Có | Có | Không |
| Xem ứng viên trong Job | Tất cả | Tất cả | Job được phép |
| Xem kho CV (tìm kiếm) | Có | Có | Có (chỉ thông tin tóm tắt; mở CV gốc → ghi audit) |
| Gộp ứng viên trong kho (T16) | Có, HR xác nhận | Có, HR xác nhận | Không |
| Đổi stage, gửi email | Có | Có | Job được phép |
| Quản lý mẫu email, đơn vị tuyển | Có | Có | Không |
| Quản lý user, yêu cầu xoá dữ liệu, audit log | Có | Không | Không |
| Báo cáo | Cả team | Cả team | Của mình |
| Nháp báo cáo AI: xem/sửa/duyệt/gửi lại (T45) | Có | Có | Không |
Kiểm tra quyền ở tầng service (hàm `authorize(user, action, resource)`), có test cho từng ô của bảng.
T16: `cv_bank.search` chỉ trả DTO tóm tắt không có liên hệ, raw CV hoặc Job
membership; không cấp quyền file/chi tiết. Gợi ý kiểm owner/member Job từ DB,
bao gồm sau thu hồi quyền. `cv_bank.merge` chỉ admin/lead; kiểm cả hai ứng viên
còn hạn/chưa xoá/gộp, chuyển dữ liệu và activity metadata trong một transaction,
không suy diễn consent hoặc kéo dài retention. Giữ các kiểm tra CSRF/Origin;
quyền gộp không lấy từ request body. Chi tiết ở contract T16 spec 03.
T13: action `jobs.create` kiểm vai trò đang hoạt động; `jobs.manage` kiểm scope
owner/member từ DB như jobs.view trước khi áp dụng body. Danh sách Job lọc scope
ngay trong SQL, bao gồm total. `/jobs/options` chỉ trả id/name user/đơn vị đang
hoạt động cho form; không trả email, liên hệ hay quyền quản trị. Quản lý đơn vị
vẫn chỉ admin/lead. Chi tiết mặc định chưa chốt tại câu hỏi #52.

### T45 · Ranh giới báo cáo đã duyệt

VERIFIED: AI chỉ nhận bảy tổng số nguyên không âm theo [spec 11](11-ai-report-approval.md),
không tên người/Job, CV hoặc liên hệ. AI chọn các câu trung tính được kiểm khớp
snapshot, không đặt ngưỡng hay sinh số liệu mới. Nhận xét do quản lý sửa có guard
liên hệ/URL/markup/marker danh tính, tối đa 2000 ký tự; guard là quy tắc, không
phải NER hoàn chỉnh. HR vẫn chịu trách nhiệm kiểm nội dung trước khi duyệt.

Approval và outbox cùng transaction, publish sau commit; snapshot/revision đã
duyệt không sửa được. Sender kiểm lại quyền người duyệt/người nhận và nội dung.
Chặn báo cáo T28 hoặc event `report.daily_ready` cũ không có approval. Audit chỉ
giữ ID/revision/số đích, không nhận xét, địa chỉ hoặc provider output.

Token `reports:deliver` chỉ claim/receipt bản đã duyệt; tài khoản bảo trợ phải
còn active và admin/lead. Webhook W4 chỉ có ID báo cáo/revision, n8n lấy đúng
nội dung đã duyệt sau claim. Lỗi timeout hoặc trạng thái không chắc chắn không
được tự gửi lại; không hứa exactly-once qua SMTP/Telegram.

## Dữ liệu cá nhân
- Không gửi email/SĐT gốc cho LLM (xem `04` bước 2). Chấm điểm và embedding chỉ dùng `anonymized_text`.
- Logging: filter che email, SĐT, và mọi trường có tên `text`, `body`, `cv`, `content`. Không log request body của endpoint upload/candidates.
- Logging nền: khớp tên trường nhạy cảm chính xác hoặc hậu tố (`*_text`, `*_body`, `*_content`, `*_password`, `*_token`, `*_secret`, `*_secret_key`, `*_api_key`, `*_access_key`, `*_email`, `*_phone`); các trường chẩn đoán `*_id`, `*_status`, `*_count` giữ tên và vẫn lọc PII trong giá trị. Không che nhầm `context`, `Content-Type` hoặc số thập phân thành SĐT.
- T05 bổ sung `full_name`, `name`, `candidate_name`, `address`, `phone_number`, `date_of_birth` và các hậu tố tương ứng (`*_name`, `*_address`, ...), không phân biệt hoa/thường và coi dấu gạch ngang như gạch dưới. Áp dụng cho mapping lồng nhau, JSON, extra và chuỗi key=value. Tên logger và tên hàm trong stack vẫn là metadata chẩn đoán; không đặt dữ liệu ứng viên vào tên logger/hàm.
- Exception log giữ loại lỗi và `stack` gồm basename file, dòng, tên hàm; không giữ exception message, source line, locals hoặc đường dẫn đầy đủ. Log HTTP chỉ ghi method chuẩn, route template (hoặc `[unmatched]`), status và `duration_ms`; không ghi raw path/query, headers hoặc body.
- File CV lưu với tên ngẫu nhiên, không dùng tên gốc trong đường dẫn; tải về qua API có kiểm quyền (không public URL).
- Mã hoá ổ lưu trữ ở tầng hạ tầng (ghi trong hướng dẫn triển khai); backup DB hằng ngày.
- Đồng ý xử lý dữ liệu: `candidates.consent_at`; email `cv_received` có đoạn thông báo xử lý dữ liệu; CV upload tay mặc định `consent_at = null` và hiển thị nhắc nhở.
- Thời hạn lưu: `retention_until = ngày nhận + DATA_RETENTION_MONTHS`; job `enforce_retention` hằng ngày đánh dấu hết hạn, sau 30 ngày không gia hạn thì xoá vĩnh viễn file, text, embedding (giữ bản ghi ẩn danh cho thống kê).
- Yêu cầu xoá: admin thực thi qua `data_requests`, ghi audit.
- Export Excel và tải CV gốc đều ghi audit.

## Ứng dụng
- Mật khẩu argon2; khoá tài khoản 15 phút sau 5 lần sai.
- Cookie `HttpOnly`, `Secure` (prod), `SameSite=Lax`; CSRF token cho request thay đổi dữ liệu.
- T04 dùng Argon2id và JWT HS256 (kiểm chữ ký, issuer, audience, expiry, loại access/refresh và phiên bản so với DB). Mỗi tài khoản một phiên hoạt động; refresh xoay token, logout/đổi mật khẩu/đổi quyền/khoá thu hồi ngay cả token đã sao chép. Phiên bản cấp token được chụp trước commit để tránh cấp nhầm phiên mới khi có request đồng thời.
- CSRF double-submit có chữ ký HMAC-SHA256; sau đăng nhập, hash CSRF còn gắn với JWT. Cookie `csrf_token` đọc được để frontend gắn `X-CSRF-Token`; các cookie xác thực vẫn HttpOnly. Xem bootstrap và mã lỗi tại spec 03. Dev/test dùng cùng hostname `localhost`; triển khai web/API phải cùng hostname (reverse proxy) để frontend đọc cookie CSRF host-only. Origin phải cấu hình đúng.
- Đếm sai/khoá và refresh dùng row lock trong transaction để tránh mất cập nhật và dùng lại refresh. Thao tác quản lý user lấy advisory transaction lock trước row lock actor để tránh hai admin chỉnh nhau bị deadlock. `authorize()` từ chối action chưa biết; interface `ResourceScope` cho T05 chỉ nhận membership đã truy vấn từ DB, không nhận từ body của người dùng.
- T05: với resource model `Job`, `Candidate` hoặc `Application`, gọi `authorize(user, action, resource, session=session)`. Recruiter được kiểm Job owner hoặc tồn tại job_members bằng truy vấn DB theo ID; ứng viên cần ít nhất một application chưa xoá trong Job đó, application cũng yêu cầu ứng viên chưa xoá. `applications.owner_id` riêng không cấp quyền vào Job. Membership bị thu hồi có hiệu lực ở lần kiểm tiếp theo; không dùng owner/member trên model chưa flush để quyết định quyền. Resource Candidate chỉ dùng `job_candidates.view`, Application dùng các action trong Job, `jobs.view` yêu cầu Job. Admin/lead vẫn có quyền toàn bộ theo bảng; service phải lọc soft delete theo luồng nghiệp vụ. `ResourceScope` giữ cho service đã truy vấn DB và báo cáo; không được dựng scope từ body. Tìm kho CV chung vẫn chỉ cấp quyền tìm tóm tắt, không cấp quyền đổi stage/gửi email/xem CV gốc.
- T33: các yêu cầu thay đổi dữ liệu có xác thực giữ User bằng
  `FOR NO KEY UPDATE`. Khóa này vẫn tuần tự hoá cập nhật phiên hoặc quyền,
  đồng thời cho phép khóa ngoại ở bản ghi audit tải CV lấy `KEY SHARE`.
  Kiểm thử PostgreSQL giữ khoá Candidate trong lúc tải và chạy hoàn tác cùng
  người dùng để xác nhận cả hai giao dịch hoàn tất.
- CORS chỉ `FRONTEND_ORIGIN`.
- Upload: kiểm MIME thật (magic bytes), giới hạn kích thước, từ chối file thực thi/macro (`.docm`).
- T07: cả upload trùng, GET trạng thái và download đều kiểm quyền trong service qua `authorize`; kho CV tóm tắt không cấp quyền file gốc. File chưa gắn Job/Candidate chỉ uploader/admin/lead truy cập; file có Job/Candidate theo quyền Job upload hoặc application còn hiệu lực của ứng viên. Thu hồi membership không bị quyền uploader vượt qua. Không trả metadata bản ghi trùng nếu caller không có quyền, không phục hồi bản ghi soft delete.
- T10 (#45): khi parse gắn Candidate vào file chưa có Job, uploader vẫn đọc đúng file đã tải. Không cấp quyền đọc các file khác cùng Candidate, chi tiết Candidate, đổi stage hay email; file có Job vẫn kiểm scope Job/application như trước. Candidate/file đã xoá vẫn bị chặn trong service. Test hai recruiter cùng email ứng viên chứng minh mỗi người chỉ đọc được file riêng khi chưa có Job.
- T07: tên gốc chỉ lưu metadata (bỏ đường dẫn/ký tự điều khiển, tối đa 255 ký tự), không dùng cho path/header download hoặc log. Download dùng attachment tên theo UUID, nosniff, no-store; chỉ ghi audit sau khi đọc storage thành công và commit audit trước khi trả byte. GET metadata cũng có audit. DOCX kiểm content types và VBA, giới hạn cấu trúc/giải nén trước đọc ZIP; không extract ra filesystem. Chi tiết contract tại spec 03.
- Render email: Jinja2 sandbox, escape HTML.
- Không có secret trong repo; `.env` nằm trong `.gitignore`.
- Khi `APP_ENV=prod`, từ chối `SECRET_KEY=change-me` hoặc key có độ dài UTF-8 dưới 32 byte; cung cấp key ngẫu nhiên đủ mạnh qua môi trường. Giới hạn nền này được bổ sung theo review T02 F5, xem câu hỏi #14. Dev/test vẫn dùng key giả.

## Dữ liệu trong repo
- Chỉ commit fixture giả, mã sinh và checksum của bộ CV mẫu. CV giả sinh vào `src/ai/var/sample_cvs/`. Giữ CV thật ngoài Git và lưu dữ liệu tải về từ Kaggle/Hugging Face trong `src/ai/var/datasets/`.

## T30 · Gia cố bảo mật

- API luôn có `Content-Security-Policy: default-src 'none'; base-uri 'none';
  frame-ancestors 'none'; form-action 'none'`, `X-Content-Type-Options: nosniff`
  và `Referrer-Policy: no-referrer`, gồm lỗi 4xx/5xx và CORS preflight.
  `/docs` ở dev/test có ngoại lệ CDN Swagger; production không có docs/OpenAPI.
- Web có các header tương ứng trên mọi đường dẫn. CSP chỉ cho script cùng
  origin, kết nối cùng origin và origin của `NEXT_PUBLIC_API_URL`, chặn object,
  base và nhúng trang từ website khác. Cho phép frame `self`/`blob:` để xem
  email/PDF. CSP cơ bản còn `unsafe-inline` cho hydration Next và style UI;
  `unsafe-eval`/WebSocket localhost chỉ ở development. Không coi CSP cơ bản
  là thay thế escape HTML/sandbox email; xem câu hỏi #112.
- Login: mặc định 30 lần/phút/địa chỉ client ASGI, tính cả thành công/thất bại
  sau kiểm CSRF, trước Argon2. Upload: 20 request/phút/user đã xác thực, trước
  đọc multipart. Đổi bằng `LOGIN_RATE_LIMIT_PER_MINUTE` và
  `UPLOAD_RATE_LIMIT_PER_MINUTE`, số nguyên 1–10000. Giữ khoá tài khoản T04.
- Redis dùng Lua INCR+EXPIRE nguyên tử, cửa sổ 60 giây từ request đầu tiên,
  dùng chung giữa các API worker. Không gia hạn cửa sổ vì request bị chặn.
  Key chỉ giữ HMAC-SHA256 của action/client hoặc user id với SECRET_KEY,
  không lưu email/IP nguyên bản. Redis mất thì từ chối 503, không bỏ qua hạn mức.
  Quá hạn mức trả 429 RATE_LIMITED + Retry-After (giây) + no-store.
  Ứng dụng không tự đọc X-Forwarded-For: proxy/Uvicorn chỉ được tin proxy đã
  cấu hình và backend không được public trực tiếp; NAT cùng IP chia sẻ hạn mức login.
- Multipart có giới hạn thực khi đọc luồng: tối đa 501 MiB/lượt (50 × 10 MiB
  cộng 1 MiB framing), kiểm cả Content-Length và số byte thực kể cả thiếu/sai
  header. Mỗi file chỉ spool tối đa 10 MiB + 1 byte sentinel; vẫn trả lỗi
  FILE_TOO_LARGE riêng từng file như T07. Header mỗi part tối đa 16 KiB;
  giữ giới hạn 50 file, một field 1 KiB; parser đóng file tạm khi bị ngắt/lỗi.
  Vượt tổng lượt trả 413 UPLOAD_TOO_LARGE trước khi lưu file nghiệp vụ.
- Nhận email: lỗi đọc RFC822.SIZE có mã IMAP_SIZE_READ_FAILED riêng, không
  tải body hoặc đánh dấu Seen; poll sau thử lại. Recovery lọc hồ sơ thiếu email,
  đã xoá/hết hạn/gộp/freeze ngay trong SQL, nên chúng không chặn receipt khác;
  bổ sung email hợp lệ sau đó vẫn được thử lại, không tạo marker vĩnh viễn.
- Pillow được khóa 13.0.0 (constraint >=13,<14) sau audit T30. Không dùng bản
  12.3.0 có advisory PNG EXIF ảnh hưởng đường xử lý ImageOps.exif_transpose.
  Báo cáo và giới hạn đánh giá: `docs/security/review-2026-11-10.md`.

## T29 · Vòng đời dữ liệu ứng viên

Beat gọi `enforce_retention` lúc 02:00 hằng ngày, Asia/Ho_Chi_Minh, queue default.
Hạn bằng hôm nay còn hợp lệ; ngày sau hạn đặt expired_at, hết hạn 30 ngày trở lên
thì purge (tính từ retention_until, không từ lần Beat chạy được đầu tiên).
Ứng viên hết hạn không đọc CV gốc; admin vẫn có thể ghi nhận đồng ý mới/gia hạn
trong phần Lưu trữ dữ liệu trước khi purge bắt đầu. Hồ sơ tự hết hạn không đổi
stage, gửi email hay tác động quyết định tuyển dụng.

Freeze dùng cùng identity lock với parse/gộp, khoá Candidate và commit
deleted_at/purge_pending_at trước khi xoá Storage. Mọi mutation có thể ghi lại
PII giữ Candidate lock và kiểm lại trạng thái. Creation, rescore, scoring worker
và đổi stage cùng khoá Candidate trước Application, khớp thứ tự gộp. Nếu merge
đổi candidate_id giữa lần đọc đầu và lúc lấy khoá, bỏ khoá của lần thử bằng
savepoint rồi đọc/khoá lại identity hiện tại; không ghi dựa trên identity cũ.
Writer thấy purge_pending_at dừng trước khi lấy child lock.
Receipt intake cũng khoá identity trước, đọc candidate_id hiện tại từ DB rồi
khoá/kiểm Candidate trước CvFile. File chỉ đủ điều kiện khi email/done/chưa xoá;
đọc lại file dưới khoá, không dùng identity map cũ sau merge. Receipt của hồ sơ
đã freeze dừng trước khi đợi file đang được purge, không tạo lại snapshot PII.
Purge serialize bằng advisory lock 290029;
giai đoạn dọn không giữ Candidate row lock khi đợi child rows, tránh đảo thứ tự
với worker/API đang hoàn tất. Khóa hồ sơ là bền vững khi Storage lỗi; retry delete
idempotent, chỉ ghi candidate.purge sau khi toàn bộ file đã xoá và DB đã ẩn danh.
Purge từ admin có actor; từ Beat actor null. Không ghi bằng chứng/PII vào audit/log.

Xoá toàn bộ Candidate của identity (kể cả các nguồn đã gộp vào đích), mọi file
kể cả đã soft delete, tên file/hash/storage key, extracted_text/parsed_json,
anonymized_text/vector/search_tsv, liên hệ, tên, kinh nghiệm/học vấn/kỹ năng/ngôn
ngữ, consent timestamp/note. Xoá nội dung lý do/tiêu chí/cờ AI, ghi chú stage,
feedback, ghi chú phỏng vấn/offer, lương, nội dung Task, Activity và Email liên
kết, kể cả receipt không Application nhưng có UUID của CV. Email đang chờ bị
huỷ; snapshot email nhắc việc của những assignee liên quan cũng bị xoá vì title
do HR viết có thể chứa tên. Producer nhắc việc và purge dùng chung advisory
transaction lock 250026 trước khi đọc task/lấy child lock, giữ đến commit.
Producer đọc lại eligibility sau khi lấy khoá: snapshot đã đọc phải commit
trước lượt dọn, producer đến sau không lấy task của hồ sơ đã freeze/purge.
Giữ các fact, stage, verdict, số liệu và thời điểm
phục vụ KPI; không thay deleted_at của Application/CvFile/StageEvent/Activity.

CV đã nhận trước lúc xoá nhưng còn trong hàng đợi chưa có candidate_id nên
purge không tìm được theo id. Freeze ghi `erased_contacts` (HMAC email/SĐT, không
liên hệ đọc được) trong cùng transaction. Worker parse xong (ngoài khoá, không
giữ khoá khi gọi LLM) mới lấy identity lock và so liên hệ: trùng marker có
frozen_at ≥ created_at của file thì xoá file đó (blob, tên file, hash, nội dung,
activity, metadata inbox liên kết), không tạo lại hồ sơ. CV nhận sau lúc xoá là
lần nộp mới và được xử lý bình thường. Nếu Storage lỗi, giữ storage_key để job
hằng ngày xoá lại. Marker bị xoá khi hàng đợi trước mốc xoá đã cạn.
Giới hạn: CV trong hàng đợi không có email/SĐT nào trùng thì không nhận ra
được và được xử lý như hồ sơ mới (câu hỏi #110).

Execute giữ thứ tự khoá User → khoá privacy ở cả hai transaction: sau khi freeze
commit, khoá lại actor bằng FOR NO KEY UPDATE, kiểm active/quyền rồi mới purge.
FOR NO KEY UPDATE không xung đột với FK check (KEY SHARE) của producer nhắc việc
đang giữ 250026, nên hai yêu cầu thực thi đồng thời không deadlock.

Yêu cầu delete đang open chặn gộp cả nguồn lẫn đích (409 DATA_REQUEST_OPEN).
Merge kiểm yêu cầu sau khi khoá hai Candidate; create_request giữ cùng row
lock nên không có khoảng đua bỏ sót yêu cầu vừa tạo. Không chuyển yêu cầu hoặc
mở rộng phạm vi xoá sang identity khác; giữ lịch sử request/audit và bước HR
xác nhận thực thi trên ứng viên ban đầu. Mặc định T29 ở câu hỏi #109.

Metadata inbox mới ghi liên kết InboundEmail UUID trong Activity cv_uploaded,
kể cả khi attachment trùng file (bổ sung metadata, không thêm activity). Purge
xoá sender/subject của những thư liên kết và của sender khớp liên hệ đã lưu;
Message-ID gốc thay bằng `purged:<sha256>` làm marker chống đọc lại thư cũ và
khôi phục CV. T24 poll kiểm cả marker lẫn Message-ID gốc. Marker không có header
gốc/nội dung CV. Dữ liệu inbox trước T29 chỉ có fallback sender; cần rà metadata
legacy trước triển khai thật (chưa có liên kết đủ để truy ngược mọi thư forward).

Storage.delete hiện áp dụng local hoặc bucket S3 không bật versioning; nếu dùng
S3 versioning/backup, vòng đời các version và bản backup phải được quy định ở
triển khai/pháp chế, không coi xoá object hiện tại là xoá mọi bản backup.
