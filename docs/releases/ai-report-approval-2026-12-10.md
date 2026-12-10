# T45 · Báo cáo AI có quản lý duyệt · 2026-12-10

## Phạm vi bàn giao

VERIFIED (mã nguồn): scheduler ngày/tuần và nút tạo báo cáo chỉ tạo bản nháp.
Admin/lead xem số liệu tổng hợp, chỉnh nhận xét, chọn các quản lý nhận email
và/hoặc Telegram, xem trước rồi xác nhận duyệt/gửi. Bản đã duyệt bất biến;
delivery kiểm lại quyền, revision và đích nhận trước khi gửi.

AI chỉ nhận đúng 7 số đếm không âm; số hiển thị do backend dựng. Output AI bị
ràng buộc vào câu nhận xét trung tính khớp dữ liệu. Nhận xét do người sửa có
kiểm liên hệ/URL/markup và marker nhạy cảm, không phải NER hoàn chỉnh. KPI
vẫn có nhãn định nghĩa nháp; không suy diễn hiệu suất nhân viên.

Migration **mới** `0017_report_approvals` bổ sung draft/delivery và scope
`reports:deliver`. Không sửa migration 0001–0016 đã áp dụng.

## Cấu trúc thay đổi

| Nhóm | File chính |
|---|---|
| AI | `src/ai/hr_ats_ai/report_narrative.py`, prompt `report_narrative/v1`, `llm.py` fake branch. |
| API và dữ liệu | `src/backend/app/{models,schemas,api,services}/report_approvals.py`, `services/report_delivery.py`, migration `0017_report_approvals.py`. |
| Scheduler và kênh gửi | `reports/scheduled.py`, workers `reports.py`, `email.py`, `integration_webhooks.py`, API/token/outbox integration. |
| n8n W4 | `HrAtsApprovedReport.node.js`, `HrAtsReport.credentials.js`, notification verifier, `workflows/daily-report.json`. |
| Giao diện | `/reports/drafts`, `components/report-drafts.tsx`, link quản lý tại Báo cáo, type và chuỗi tiếng Việt. |
| Kiểm thử | AI unit, API draft/delivery/scheduler/phân quyền/schema, Node workflow, fixture trình duyệt và `e2e/report-approval.spec.ts`. |
| Tài liệu | README portfolio/demo, spec 03/06/07/08/09/11, AI contract, hướng dẫn HR/n8n, task T45/PROGRESS. |

## Kiểm tra và bằng chứng

Các test dùng DB/storage tạm, FakeLLM, CV giả, SMTP bộ nhớ/Mailpit và Telegram
loopback. Không gọi LLM, Telegram, SMTP ngoài hoặc Google thật.

| Kiểm tra | Kết quả |
|---|---|
| Ruff/check format backend + AI + smoke script | VERIFIED: pass; 260 file đúng format. |
| Mypy backend | VERIFIED: pass, 129 source files. |
| Frontend lint/typecheck/build | VERIFIED: pass; build cuối giới hạn 2 worker qua `CIRCLE_NODE_TOTAL=3`, không đổi config sản phẩm. |
| Vitest toàn bộ | VERIFIED: 201/201 pass, `--maxWorkers=1 --testTimeout=15000`. |
| Node n8n/calendar/report | VERIFIED: 18/18 pass. |
| n8n W4 thật, provider giả | VERIFIED: 11 kiểm tra pass; 1 workflow import/publish, 2 tin giả gửi thành công, 0 gửi trùng khi replay. |
| Backend pytest toàn bộ, lượt nền | VERIFIED: 2.567 pass, 1 CLI timeout 30 giây, 12 OCR skip, 1 warning; 45 phút 53 giây. |
| Nhóm backend cuối sau các sửa phục hồi | VERIFIED: 98/98 pass trong 85,83 giây, gồm CLI từng timeout, revision/quyền/SMTP/Telegram/race/scheduler/recovery/Celery. |
| Playwright toàn bộ, DB mới | VERIFIED: 20/20 pass trong 4,0 phút, 2 worker, không retry, global timeout 600 giây. |

Lượt Vitest chạy cùng build nhiều worker gặp timeout; chạy tuần tự đạt đủ
assertion. Không bỏ test hoặc hạ kiểm tra nghiệp vụ. Các kiểm tra race bổ sung
đã chạy trên PostgreSQL riêng: một Telegram sender, receipt thành công không
bị ghi đè, retry không deadlock với webhook đang trả về.

E2E phát hiện và sửa ba vấn đề của fixture/test cũ: tìm user qua trang thứ
hai khi số tài khoản vượt 20; đợi trang chuyển hướng trước khi giả lập access
hết hạn để không hủy refresh đang chạy; giữ từng poll lịch 25 giây và đặt
budget tổng 120 giây. Một lượt còn phát hiện Windows bind port 0 chọn 2049;
Node fetch trả `bad port`, dù server loopback hoạt động. Các HTTP fixture dùng
cổng cao 49152–65535 và dừng có giới hạn; không đổi logic đồng bộ lịch để che lỗi.

Rà soát độc lập phát hiện thêm khoảng trống commit/publish email. Đã bổ sung
duyệt lặp khôi phục queued và Beat mỗi 60 giây quét tối đa 10 báo cáo; ba ca
PostgreSQL thật/SMTP giả trong fixture đạt, gồm giới hạn batch và loại bỏ nháp/
trạng thái không được thử lại. Không gửi thư ra ngoài máy.

Lượt pytest nền bắt đầu trước các sửa race/Beat/replay cuối. Sau khi các tác vụ
song song đã dừng, chạy lại cả bốn file `test_report_approvals.py`,
`test_report_delivery.py`, `test_scheduled_reports.py`, `test_celery_app.py`:
98 ca đều đạt, gồm CLI dry-run từng vượt 30 giây. Giữ nguyên lệnh CLI, timeout
và assertion; không khẳng định đã chạy lại toàn bộ suite sau thay đổi cuối.
12 ca OCR được skip vì Windows không có Tesseract; warning Starlette/httpx đã
có từ bộ kiểm tra hiện tại. Phần trích CV/OCR không đổi trong T45.

Lệnh kiểm chứng cuối (tại backend, DB/Redis localhost test riêng):

```powershell
uv run --no-sync pytest -q tests/api/test_report_approvals.py tests/api/test_report_delivery.py tests/api/test_scheduled_reports.py tests/unit/test_celery_app.py
uv run --no-sync ruff check . ../ai ../../scripts/smoke-report-n8n.py
uv run --no-sync ruff format --check . ../ai ../../scripts/smoke-report-n8n.py
uv run --no-sync mypy app
```

N8n smoke chạy `scripts/smoke-report-n8n.py` trên container/network mới, port
35679. Node gọi ATS giả và Telegram giả trên loopback; kiểm chữ ký sai/cũ,
không gửi bản chưa duyệt, approved/replay, known-failure/retry và
timeout/uncertain. Tài khoản/credential đều giả; tự dọn đúng tài nguyên của
lượt chạy. Không thay container/volume/credential Google đang có.

## An toàn và giới hạn

- VERIFIED (review + test): recruiter/service token không đọc hoặc duyệt nháp;
  API quản lý cần session/CSRF. Token `reports:deliver` chỉ claim/receipt bản
  đã duyệt, không chọn nội dung hay đích nhận.
- VERIFIED (review + test): webhook ký HMAC chỉ chứa ID/revision; Telegram
  claim một sender, receipt gắn event; sent replay chỉ ACK. Lock đồng nhất
  Event → Delivery tránh deadlock khi retry và tránh ghi đè receipt thành công.
- VERIFIED (review + test): bản email phải khớp nội dung đã duyệt, người nhận,
  người duyệt và Message-ID ổn định. Chặn đường gửi báo cáo tự động T28 cũ.
- Trạng thái Telegram `sending`/`uncertain` sau crash/timeout cần đối chiếu
  thủ công; không tự gửi lại. Không đảm bảo exactly-once qua SMTP/Telegram.
- NOT TESTED: chất lượng LLM thật; Telegram/SMTP thật; OAuth/Calendar thật;
  khả năng tải, SLA, vận hành production và người dùng doanh nghiệp.
- Task giữ `review`; chưa push/merge, chưa có review/CI độc lập trên remote.

## Cách trình diễn khi ứng tuyển

Theo [README](../../README.md#demo-báo-cáo-có-duyệt-t45): tạo nháp, đối chiếu số,
sửa nhận xét, hủy một lần xem trước để chứng minh chưa gửi, duyệt email vào
Mailpit, mở lại để thấy nội dung khóa, rồi trình diễn lỗi xác định và retry
Telegram giả bằng Playwright. Chỉ nêu phần bản thân trực tiếp thực hiện và kết
quả có bằng chứng; không dùng số liệu tác động kinh doanh chưa đo.
