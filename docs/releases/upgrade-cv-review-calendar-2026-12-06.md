# T41/T44 · CV cần kiểm tra và Google Calendar

VERIFIED: triển khai theo yêu cầu ngày 2026-12-06, trên nhánh
`codex/cv-review-google-calendar`, kế thừa checkpoint AppSec `210a320`.
Chỉ dùng CV/tài khoản/dịch vụ giả và DB cục bộ cô lập. Chưa merge/push hoặc
triển khai production. Trạng thái task là `review`, chờ review và merge riêng.

## Hành vi đã triển khai

- **CV cần kiểm tra**: bảng có lọc nguyên nhân/phân trang, xem và tải file gốc,
  sửa văn bản, kiểm hồ sơ trùng và xác nhận xử lý lại. Giữ file/hash/nguồn gốc;
  lưu người duyệt, thời điểm và revision. Worker vẫn qua guard PII và không
  tự thay consent, loại ứng viên hoặc quyết định tuyển dụng.
- **Google Calendar W3**: outbox cùng transaction khi tạo/đổi/hủy; đồng bộ một
  chiều vào lịch riêng, trạng thái và nút thử lại trong hồ sơ; Meet tùy chọn.
  ID tất định/revision/ETag chống trùng và ghi đè bản mới. Không tự gửi khách
  mời; email/ICS trong ATS vẫn cần HR xác nhận.
- **Xóa dữ liệu**: freeze xóa link Meet và ghi yêu cầu gỡ lịch. Nếu endpoint
  đã tồn tại nhưng tạm tắt, giữ yêu cầu để chạy khi bật lại. Receipt muộn hoặc
  sai trạng thái hủy không khôi phục link. n8n đọc lại nếu ATS chưa chấp nhận.

## Kiểm tra backend

VERIFIED: toàn bộ backend trên mã cuối đạt **2349 passed, 12 skipped** trong
970,63 giây. 12 ca skip do Windows thiếu Tesseract đã đạt trên Linux ở lượt riêng.
Có 1 deprecation warning Starlette/httpx hiện hữu; không ẩn warning hoặc đổi
dependency ngoài phạm vi. Log kết thúc: `backend-full-release.log`.

VERIFIED: Ruff check/format trên backend và AI đạt (246 files); mypy đạt trên
124 source files. Nhóm API lịch/CV review/privacy đạt 59 ca trên mã cuối.
Schema head mới là `0016_cv_review_queue`; không thay đổi migration 0001–0014.
Test DB đầy đủ kiểm schema, upgrade/downgrade trong DB tạm, không chạy trên DB thật.

## Kiểm tra frontend

VERIFIED: 182 Vitest trong 22 file đạt; lint/Prettier/typecheck và production
build đạt. `npm audit --ignore-scripts --package-lock-only` trả 0 vulnerabilities.
Đã xem ảnh màn hình desktop 1280px và tablet 768px từ lượt E2E cuối.

## Kiểm tra trình duyệt

VERIFIED: toàn bộ 19 Playwright đạt trên Next production + API/PostgreSQL thật,
Mailpit riêng tại cổng 18025; không nới assertion CSP/quyền/navigation hiện có.
Hai kịch bản mới chạy DOCX thật → extraction/FakeLLM và API → HMAC receiver →
thuật toán W3 thật → Google HTTP mô phỏng → callback Bearer. Kiểm tạo một lần,
đổi giờ, thử lại và hủy. Chặn mạng trình duyệt ngoài localhost/127.0.0.1.

## Kiểm tra n8n

VERIFIED: 10 Node contract tests đạt, gồm 409/412, pending Meet, callback cũ,
freeze giữa lúc Google tạo lịch, sai metadata, lỗi không lộ token và transport
OAuth. Build n8n 2.49.7 từ digest đã pin; import/publish đủ 5 workflow trên
instance mới cô lập. W3 gửi thử hợp lệ 200; chữ ký sai/timestamp cũ 403.
Phép thử trên n8n thật chỉ dùng `integration.test`, không gọi Google.

VERIFIED theo tài liệu API: GET không gửi tham số ghi; DELETE chỉ gửi
`sendUpdates`, POST/PATCH thêm `conferenceDataVersion`. Transport contract kiểm
đủ bốn method. Nguồn: [Events get](https://developers.google.com/workspace/calendar/api/v3/reference/events/get),
[Events delete](https://developers.google.com/workspace/calendar/api/v3/reference/events/delete),
[Events insert](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert),
[Events patch](https://developers.google.com/workspace/calendar/api/v3/reference/events/patch).

## Kiểm tra OCR và AI

VERIFIED: 12 test OCR thật đạt trên Linux có Tesseract vie+eng. CLI đánh giá
`--provider fake` trên Linux `--network none`: 300/300 cặp CV–Job xử lý được,
0 lỗi, precision@10 tổng hợp 100%, kappa 0,807. Đây là hồi quy bộ giả với
FakeLLM, không chứng minh chất lượng mô hình thật hoặc KPI sản phẩm.
Windows thiếu Tesseract: lượt CLI tại Windows chỉ xử lý 250/300; lượt Linux
đã kiểm đủ 300. Đặt `PYTHONIOENCODING=utf-8` khi redirect output CLI trên Windows.

## Tự rà soát bảo mật

VERIFIED trong phạm vi diff này; chưa có review độc lập:

| Luồng | Biện pháp / bằng chứng |
|---|---|
| Email CV → cập nhật Candidate cũ | Mặc định H1 vẫn chặn. Ngoại lệ chỉ khi HR chọn đúng target và xác nhận; worker đọc lại danh tính, trạng thái user, quyền Job/target. `test_cv_review.py` kiểm đổi target/thu hồi quyền. |
| Văn bản hiệu chỉnh → AI | Guard trước parse/embedding vẫn áp dụng; chỉ metadata extract tồn tại sau rollback lỗi. Không gửi/log CV thô; marker xóa kiểm cả liên hệ gốc và hiệu chỉnh. |
| UUID CV/lịch từ client → object | Kiểm quyền tại service, không tin job/candidate ID trong body. 8 endpoint mới có đủ 9 principal trong ma trận quyền; không bỏ kiểm kê OpenAPI. |
| Calendar webhook → Google | HMAC/timestamp, strict payload UUID/revision, URL Google cố định, credential origin do quản trị cấu hình, không redirect; token riêng `calendar:sync`. |
| Google → receipt → link UI | Đúng delivery/interview/revision/Google ID/cờ hủy; URL chỉ HTTPS Meet đúng mẫu ở API và UI. UI link có noopener/noreferrer. |
| OAuth hết hạn | Giữ 401 ném trong helper để n8n refresh; chỉ chuẩn hóa 404/409/410/412. Lỗi trả thông báo cố định, không echo header/body/token. |
| CV/snapshot → DB hoặc filesystem | ORM có bound parameters; tên migration/constraint là hằng nội bộ. Giữ storage key ngẫu nhiên, không dùng tên file gốc hoặc text hiệu chỉnh làm path/command. |

## Dùng thử và giới hạn

VERIFIED: bản demo cục bộ dùng dữ liệu giả; API fixture tạo DB tạm và xóa đúng
DB đó khi dừng, không dùng DB dev/production. Bản demo được khởi tạo lại sau
E2E để giữ hai CV cần kiểm tra cho người dùng.

- Web: [CV cần kiểm tra](http://localhost:3000/cv-review).
- Hồ sơ có lịch giả đã đồng bộ:
  [Mở lịch trong hồ sơ](http://localhost:3000/applications/d4173bef-102a-4bb8-9b96-bcb5e0633cc9).
  Link này thuộc DB demo tạm; khởi tạo lại fixture sẽ đổi UUID.
- Tài khoản giả: `browser-upgrade@example.invalid` / `synthetic-browser-password`.
- n8n cô lập: [Workflow](http://localhost:35678), tài khoản giả
  `owner-upgrade@example.invalid` / `Synthetic-local-calendar-2026!`.
- Link Meet trong demo là giá trị mô phỏng, không phải cuộc họp thật.
- Google OAuth thật, LLM thật, SMTP/Telegram bên ngoài, tải production và CI/review
  độc lập: **NOT TESTED**. UNKNOWN: chính sách Google Workspace của tổ chức.

Vận hành cần cấp OAuth và Calendar ID theo
[n8n README](../../automation/n8n/README.md#w3--google-calendar-t41), migrate hai
revision mới và build lại API/worker/web/n8n trước khi dùng thật. Không sửa
migration đã áp dụng; rollback ứng dụng giữ schema mở rộng, tắt tích hợp khi cần.

Contract: [spec 10](../specs/10-cv-review-calendar.md). Hướng dẫn HR:
[mục 12–13](../huong-dan-su-dung.md#12-cv-cần-kiểm-tra).

## Bằng chứng và lệnh chạy

Log local, không commit: `src/backend/var/upgrade-tests/`;
ảnh Playwright: `src/frontend/test-results/`; báo cáo AI:
`src/ai/var/reports/2026-12-06-score-fake-v1-v1.md`.

```powershell
# Backend, PostgreSQL/Redis thử riêng trên localhost
cd src/backend
$env:DATABASE_URL='postgresql+psycopg://hr:hr@localhost:15432/hr_ats'
$env:TEST_REDIS_URL='redis://127.0.0.1:16379/15'
uv run --no-sync ruff check . ../ai
uv run --no-sync ruff format --check . ../ai
uv run --no-sync mypy app
uv run --no-sync pytest -q --tb=short

# Frontend
cd ../frontend
npm test -- --run
npm run lint
npm run typecheck
npm run build
npm audit --ignore-scripts --package-lock-only
$env:T33_MAILPIT_URL='http://127.0.0.1:18025'
npx playwright test --workers=2 --reporter=line

# Tại root
node --test automation/n8n/tests/calendar.test.cjs
docker build -t hr-ats-n8n:calendar-local automation/n8n
```

## File thay đổi

VERIFIED: danh sách so với checkpoint AppSec trước gói T41/T44; không gồm log,
dependency cục bộ hoặc CV được sinh ra.

- `.github/workflows/ci.yml`
- `automation/n8n/README.md`
- `automation/n8n/nodes/HrAtsCalendar.credentials.js`
- `automation/n8n/nodes/HrAtsGoogleCalendar.node.js`
- `automation/n8n/nodes/HrAtsNotification.node.js`
- `automation/n8n/tests/calendar-browser.cjs`
- `automation/n8n/tests/calendar.test.cjs`
- `automation/n8n/workflows/calendar.json`
- `docs/deploy.md`
- `docs/huong-dan-su-dung.md`
- `docs/releases/upgrade-cv-review-calendar-2026-12-06.md`
- `docs/security/remediation-2026-12-06.md`
- `docs/specs/00-overview.md`
- `docs/specs/02-data-model.md`
- `docs/specs/03-api.md`
- `docs/specs/04-ai-pipeline.md`
- `docs/specs/05-ui.md`
- `docs/specs/07-security-privacy.md`
- `docs/specs/08-testing-quality.md`
- `docs/specs/09-integrations.md`
- `docs/specs/10-cv-review-calendar.md`
- `docs/specs/open-questions.md`
- `src/backend/app/api/cv_review.py`
- `src/backend/app/api/integrations.py`
- `src/backend/app/api/recruitment.py`
- `src/backend/app/main.py`
- `src/backend/app/models/candidates.py`
- `src/backend/app/models/integrations.py`
- `src/backend/app/models/recruitment.py`
- `src/backend/app/schemas/calendar.py`
- `src/backend/app/schemas/cv_review.py`
- `src/backend/app/schemas/recruitment.py`
- `src/backend/app/services/calendar_sync.py`
- `src/backend/app/services/cv_files.py`
- `src/backend/app/services/cv_review.py`
- `src/backend/app/services/dedupe.py`
- `src/backend/app/services/erasure.py`
- `src/backend/app/services/integration_events.py`
- `src/backend/app/services/integration_tokens.py`
- `src/backend/app/services/privacy.py`
- `src/backend/app/services/recruitment.py`
- `src/backend/app/workers/integration_webhooks.py`
- `src/backend/app/workers/tasks.py`
- `src/backend/migrations/versions/0015_google_calendar.py`
- `src/backend/migrations/versions/0016_cv_review_queue.py`
- `src/backend/tests/api/test_cv_review.py`
- `src/backend/tests/api/test_database.py`
- `src/backend/tests/api/test_google_calendar.py`
- `src/backend/tests/api/test_permission_matrix.py`
- `src/backend/tests/calendar_browser_receiver.py`
- `src/backend/tests/integration_browser_receiver.py`
- `src/backend/tests/ranking_browser_server.py`
- `src/backend/tests/upgrade_browser_data.py`
- `src/frontend/e2e/auth.spec.ts`
- `src/frontend/e2e/cv-review-calendar.spec.ts`
- `src/frontend/src/app/cv-review/page.tsx`
- `src/frontend/src/components/app-shell.tsx`
- `src/frontend/src/components/cv-review-queue.test.tsx`
- `src/frontend/src/components/cv-review-queue.tsx`
- `src/frontend/src/components/integration-settings.tsx`
- `src/frontend/src/components/interview-calendar.test.tsx`
- `src/frontend/src/components/interview-calendar.tsx`
- `src/frontend/src/components/profile-recruitment.test.tsx`
- `src/frontend/src/components/profile-recruitment.tsx`
- `src/frontend/src/i18n/vi.ts`
- `src/frontend/src/lib/cv-review-types.ts`
- `src/frontend/src/lib/recruitment-types.ts`
- `tasks/PROGRESS.md`
- `tasks/README.md`
- `tasks/T41-calendar-sync.md`
- `tasks/T44-cv-review-queue.md`
