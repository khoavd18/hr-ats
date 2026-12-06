# AppSec Phase 2 · 2026-12-06

Phạm vi người dùng duyệt: H1–H3, M1, L1. Nhánh `codex/appsec-phase2`.
Không sửa migration đã áp dụng, không thêm migration hoặc đổi schema.
Không triển khai lên production hoặc sửa dữ liệu thật.

## Thay đổi và giới hạn

- H1: `CandidateSource.email` khớp Candidate cũ bị chặn trước mọi cập nhật.
  File giữ trạng thái failed kèm thông báo HR kiểm tra, không gắn vào danh tính
  cũ và không gửi receipt. Upload do HR chủ động thực hiện vẫn giữ hành vi cũ.
  Cập nhật tiếp theo T44: có ngoại lệ duyệt thủ công gắn đúng target, kiểm lại
  liên hệ/quyền ở API và worker; mặc định email chưa duyệt vẫn bị chặn. Contract
  và bằng chứng của gói nâng cấp ở `docs/specs/10-cv-review-calendar.md`.
- H2: đọc nhãn tên/địa điểm tại local, che danh tính trước ba lời gọi parse và
  bỏ qua danh tính provider trả. Parse, embedding và scoring kiểm dữ liệu nhạy
  cảm trước adapter; scoring kiểm lại cả text cũ. Từ chối tài liệu có dữ liệu
  bị cấm nhận diện được thay vì gửi tiếp. Che thêm tên không gắn nhãn sau tiêu
  đề CV và các nhãn địa điểm Việt/Anh. Dùng quy tắc VI/EN, không tuyên bố NER
  đầy đủ hoặc cho phép gửi CV thật tới nhà cung cấp chưa được phê duyệt.
- H3: n8n lên 2.49.7, pin digest image gốc; không thay nội dung bốn workflow.
  Backup database và khóa mã hóa credential trước khi người vận hành nâng
  instance hiện hữu. Lượt này chỉ kiểm trên container cô lập.
- M1: chặn trước phép so cặp khi vượt 256 block/64 gutter, giới hạn 4096 span
  mỗi trang và 200.000 ký tự/file, kể cả cộng nhiều trang. Deadline soft/hard
  240/300 giây cho ingestion trên Linux prefork; Windows solo không thực thi
  đầy đủ cơ chế time limit của Celery. Đây là mặc định kỹ thuật phòng vệ.
- L1: chỉ đổi ba nhánh dependency trong lockfile: cross-spawn 7.1.2,
  minimatch 11.0.10 ở typescript-estree và ws 8.23.1. Overrides yêu cầu bản vá
  cùng major. Các dependency ứng dụng khác giữ nguyên.

## File thay đổi

| Nhóm | File | Mục đích |
|---|---|---|
| H1 | `src/backend/app/services/dedupe.py` | Từ chối cập nhật danh tính cũ từ email chưa xác minh |
| H1 | `src/backend/tests/api/test_dedupe.py`, `test_inbound_email.py` | Kiểm trên PostgreSQL thật và pipeline IMAP giả |
| H2 | `src/ai/hr_ats_ai/anonymize.py` | Danh tính local, kiểm dữ liệu bị cấm và chuẩn bị đầu vào AI |
| H2 | `src/ai/hr_ats_ai/parse.py`, `score.py` | Đặt guard trước provider, không nhận danh tính suy đoán |
| H2 | `src/backend/app/services/embeddings.py` | Áp dụng guard cho embedding và reembed |
| H2 | `src/backend/app/workers/tasks.py` | Thông báo privacy cố định, không ghi nội dung bị từ chối |
| H2 | `src/backend/tests/unit/test_cv_privacy_boundary.py`, `test_parse.py` | Kiểm payload, zero adapter call khi bị chặn, danh tính local |
| H2 | `src/backend/tests/api/test_cv_pipeline.py` | Giữ test rollback DB, chuyển dữ liệu provider quá dài sang current_title vì full_name nay lấy local |
| H2 | `src/backend/tests/unit/test_score.py`, `src/backend/tests/api/test_scoring.py` | Kỳ vọng payload sau chuẩn hóa khoảng trắng ở boundary; giữ kiểm tra nội dung và bằng chứng |
| M1 | `src/ai/hr_ats_ai/extract.py`, `src/backend/app/workers/tasks.py` | Giới hạn độ phức tạp, text và deadline |
| M1 | `src/backend/tests/unit/test_extract.py` | Hồi quy block/span/gutter/text/deadline |
| H3 | `automation/n8n/Dockerfile`, `docker-compose.automation.yml` | Bản vá n8n và digest cố định |
| L1 | `src/frontend/package.json`, `package-lock.json` | Overrides và ba bản vá transitive |
| Test | `src/backend/tests/conftest.py` | Cho phép TEST_REDIS_URL để dùng cổng test riêng khi Windows giữ 6379; mặc định CI không đổi |
| Spec | `docs/specs/04-ai-pipeline.md`, `open-questions.md`, `docs/ml/llm-contract.md` | Cập nhật contract đã thay đổi và giả định kỹ thuật |
| Kết quả | File này, `tasks/PROGRESS.md` | Bằng chứng và trạng thái chờ review/merge |

## Kiểm chứng

- VERIFIED: 13 ca H2/M1 mới fail trước sửa; nhóm kiểm tra sau sửa đạt.
- VERIFIED: các nhóm hồi quy H1/H2/M1 đạt; nhóm privacy/anonymize/score cuối
  đạt 133 passed. Các kỳ vọng payload scoring được cập nhật vì bước che lại
  chuẩn hóa dấu xuống dòng cuối; không bỏ assertion nội dung hoặc bằng chứng.
- VERIFIED: chạy riêng 12 ca OCR trên Linux có Tesseract thật: 12 passed.
  Windows thiếu Tesseract nên vẫn skip 12 ca này theo ngoại lệ có sẵn của T08.
- VERIFIED: đối chiếu thêm đầu vào `prepare_cv_for_ai` của 50 CV kỹ thuật số
  giả: không mất kỹ năng hoặc tên công ty nào so với nhãn kiểm chứng.
- VERIFIED: Ruff check/format backend và AI sạch; mypy app sạch 119 source files.
- VERIFIED: frontend lint, typecheck, 173 Vitest và production build đạt.
- VERIFIED: npm audit toàn bộ dependency báo 0 vulnerabilities.
- VERIFIED: build n8n 2.49.7 và chạy bốn workflow trên container mới; Telegram
  giả trong loopback. Kiểm sự kiện nghiệp vụ/gửi thử, chữ ký sai, timestamp cũ,
  ACK và replay đều đạt; không gửi chat bên ngoài.
- VERIFIED: backend toàn bộ trên mã cuối: **2244 passed, 12 skipped** trong
  745,24 giây. Cả 12 ca skip OCR đều đạt ở lượt Linux riêng nói trên.

Lệnh backend dùng PostgreSQL/Redis cô lập tại localhost:15432 và 16379,
không dùng database demo. Tại `src/backend/`:

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://hr:hr@localhost:15432/hr_ats'
$env:TEST_REDIS_URL = 'redis://127.0.0.1:16379/15'
uv run --no-sync pytest -q --tb=short
uv run --no-sync ruff check . ../ai
uv run --no-sync ruff format --check . ../ai
uv run --no-sync mypy app
```

Tại `src/frontend/`: `npm run lint`, `npm run typecheck`,
`npm test -- --reporter=dot`, `npm run build` và
`npm audit --ignore-scripts --package-lock-only` đều đạt.

NOT TESTED: LLM/SMTP/Telegram thật, dữ liệu ứng viên thật và tải production.
Các đầu ra/log kiểm tra local ở `src/backend/var/security-test/`, không commit;
`backend-full-final.log` là kết quả backend cuối, `ocr-linux.log` là lượt OCR.
