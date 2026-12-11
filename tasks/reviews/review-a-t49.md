# Independent Security & Fullstack Audit + Hardening: Phase A, T46–T49

**Ngày:** 2026-12-11  
**Phạm vi:** `2e6217e..27c1d50` (Đợt A `9b45e1b`, T46 `36a9f15`, T47 `0b2ff84`, T48 `a884dd5`, T49 `27c1d50`)  
**Nhánh vá:** `task/review-hardening-a-t49`  
**Verdict ban đầu (trước khi vá):** `CHANGES REQUIRED` (3 BLOCKER, 11 MAJOR, 16 MINOR)  
**Verdict sau vòng vá (từ các kiểm chứng bên dưới):** `APPROVE WITH NITS` — toàn bộ 3/3 `[BLOCKER]` và 11/11 `[MAJOR]` đã được sửa và có kiểm thử hồi quy; chờ chạy CI remote, review độc lập xác nhận lại vòng vá nếu muốn, và duyệt merge vào `main`.

## Checks run (`VERIFIED`)

- Baseline trước khi vá (`27c1d50`):
  - Frontend full: `eslint . --max-warnings=0 && prettier --check .`, `next typegen && tsc --noEmit`, `vitest run` — **27/27 tệp, 212/212 passed**.
  - Node n8n contracts: `node --test automation/n8n/tests/calendar.test.cjs automation/n8n/tests/report.test.cjs` — **18/18 passed**.
  - Backend full (trừ ma trận đầy đủ `test_permission_matrix.py`): `pytest -q --ignore=tests/api/test_permission_matrix.py` — **1747 passed, 12 skipped (Tesseract OCR Windows), 1 failed** (`tests/test_privacy_review_regressions.py::test_cv_download_audit_overlaps_authenticated_undo_without_deadlock`, do dựng JWT trực tiếp không tạo `UserSession` sau T46).
- Sau vòng vá (`task/review-hardening-a-t49`):
  - `docker compose config --quiet` (override `env_file` tạm chỉ cho `api`/`worker`/`beat`) — exit `0`.
  - Smoke test `backup-storage.sh` & `restore-storage.sh` trong `debian:bookworm-slim` (`umask 077` → mode `600`, từ chối archive hỏng/symlink mà giữ nguyên `live-cv`, giải nén tạm rồi hoán đổi sạch) — `BACKUP_RESTORE_OK`.
  - `ruff check . ../ai` và `ruff format --check . ../ai` — sạch (277 tệp).
  - `mypy app` — sạch (137 tệp nguồn).
  - `pytest -q tests/test_privacy_review_regressions.py -k "test_cv_download_audit_overlaps_authenticated_undo_without_deadlock"` — **1 passed**.
  - 14 tệp pytest hồi quy backend (`test_production_config`, `test_preflight`, `test_config`, `test_logging`, `test_llm`, `test_anonymize`, `test_cv_privacy_boundary`, `test_vn_sources_and_anonymize`, `test_auth`, `test_users`, `test_operations`, `test_scorecards_and_rejections`, `test_inbound_email`, `test_inbound_sources`) — **441/441 passed** (438 ca ngoài `test_operations` ở lượt đầu + 3/3 `test_operations` sau khi chỉnh assertion làm tròn `0.6667`).
  - `pytest -q tests/api/test_permission_matrix.py -k "reset-password or operations or scorecard or report-rejections or report-sources or inventory"` — **55/55 passed** (6 route mới × 9 principal + OpenAPI inventory).
  - Frontend: `eslint . --max-warnings=0 && prettier --check .`, `next typegen && tsc --noEmit`, 7 tệp Vitest trọng điểm (`profile-recruitment`, `reports`, `account-security`, `interview-scorecard`, `operations-settings`, `inbound-sources-card`, `i18n-usage`) — **30/30 passed**, `next build` — **17/17 route**.

## Findings đã sửa trên `task/review-hardening-a-t49`

### `[BLOCKER]` (3/3 đã sửa)
1. **T46 · Token đặt lại mật khẩu thô trong Celery `args`/log/Redis** (`api/auth.py`, `workers/password_reset.py`, `core/security.py`, `core/logging.py`):
   - Mã hoá xác thực `raw_token` bằng HMAC-SHA256-CTR + Encrypt-then-MAC (`seal_reset_token`/`open_reset_token`, tách khoá `enc_key`/`mac_key` từ `SECRET_KEY`, không thêm dependency mới), lưu tạm trong Redis (`hr-ats:pwreset:{token_id}`, TTL 30 phút) và tiêu thụ nguyên tử bằng `GETDEL` trong worker.
   - Celery task `send_password_reset_email(token_id)` chỉ nhận `token_id` kèm `argsrepr="('[redacted]',)"`.
   - Thêm `"args"`, `"argsrepr"`, `"kwargs"`, `"kwargsrepr"` vào `SENSITIVE_KEYS` ở `app/core/logging.py`.
2. **T49-F1 · ReDoS bậc hai trên dấu `•` lặp** (`src/ai/hr_ats_ai/anonymize.py`):
   - Bỏ `\u2022` khỏi `_ICON`, giới hạn `_LEAD = rf"(?:{_ICON}[ \t]*+){{0,4}}+"` (possessive, chỉ ngang hàng) và thay `\s*` sau anchor bằng `[ \t]*+`. Kiểm chứng hồi quy trên `10.000` ký tự `•`.
3. **T49-F2 · Lọt `MST`/`BHXH`/`CMND` không dấu `:` và `BHYT` 15 ký tự** (`src/ai/hr_ats_ai/anonymize.py`):
   - Tách nhãn mã định danh khỏi nhãn sức khoẻ trong `_RESTRICTED`, bổ sung lookahead `(?:[ \t]*[:：=\-]|[ \t]+(?=\d{6,}|\[phone\]|[a-z]{1,2}\d{7,15}\b)|[ \t]*$)` để chặn cả số 10 chữ số bắt đầu bằng `0` đã bị `redact_contacts()` đổi thành `[PHONE]`.
   - Thêm mẫu không nhãn `|\b[a-z]{2}\d{13}\b` cho thẻ `BHYT` 15 ký tự của Việt Nam mà không chặn nhầm văn bản nghề nghiệp thuế/bảo hiểm.

### `[MAJOR]` (11/11 đã sửa)
4. **Đợt A · Placeholder `THAY-BANG-` và mật khẩu Redis rỗng** (`app/core/config.py`, `app/scripts/preflight.py`): chặn `"thay-bang-"` (không phân biệt hoa thường) cho `SECRET_KEY` ở `prod`; thêm `_check_credentials` (luôn chạy kể cả `--skip-live-deps`) kiểm `secret_key`, mật khẩu `DATABASE_URL`, mật khẩu `REDIS_URL` (kể cả `""`) và `TRUSTED_PROXY_IPS=*`.
5. **Đợt A · Quyền tối thiểu `docker-compose.prod.yml`**: gỡ `env_file: .env.prod` khỏi service `db` và `web`.
6. **Đợt A · Healthcheck `worker` không bung `$$HOSTNAME`** (`docker-compose.prod.yml`): chuyển sang `CMD-SHELL` (và bọc ngoặc kép `$$POSTGRES_USER`/`$$POSTGRES_DB` ở `db`).
7. **Đợt A · `pipefail` + `SIGPIPE` và xoá sớm CV khi archive hỏng** (`src/backend/scripts/backup/restore-storage.sh`, `backup-storage.sh`): xuất `tar --force-local -tzf` / `-tvzf` ra tệp tạm với `trap cleanup EXIT`, chặn `realpath == "/"`, fail-closed `grep -Ev '^[-d]'`, thêm `umask 077`, `--no-same-permissions --no-acls --no-xattrs`, giải nén vào thư mục staging trên cùng volume rồi mới thay thế dữ liệu sống. `backup-storage.sh` thêm `umask 077`, kiểm tra `KEEP_DAYS` dạng số, ghi nguyên tử `mktemp` + `mv`, `-maxdepth 1 -type f`.
8. **T46 · Chống spam email reset** (`app/services/auth.py`, `app/api/rate_limits.py`, `app/workers/password_reset.py`): thêm cooldown 60 giây/tài khoản (vẫn trả `202` đồng nhất, không huỷ link đang hiệu lực), tách bucket IP riêng cho `forgot_password` và `reset_password`, áp trần giờ toàn hệ thống `email_rate_limit_per_hour` cho email reset.
9. **T47 · Độ trễ & số lỗi AI bị phồng khi retry HTTP** (`src/ai/hr_ats_ai/llm.py`, `app/services/operations.py`): lưu mốc bắt đầu của attempt HTTP cuối theo `threading.local()` để loại thời gian retry trước và `time.sleep` backoff; loại `retry_http`/`retry_network` khỏi tổng kết `total_calls`/`failed_calls`/`avg_duration_ms`.
10. **T48-F1 · Form scorecard hiện khi đang tải/lỗi** (`src/frontend/src/components/interview-scorecard.tsx`): chỉ render `<form>` khi `list.isSuccess && list.data && !list.isError` để tránh ghi đè phiếu đã lưu bằng giá trị mặc định.
11. **T49-F3 · Cắt `sender[:254]` trước `detect_inbound_channel()`** (`app/email/inbound.py`): phân loại trên `raw_sender` gốc trước khi cắt lưu `from_email`.
12. **T49-F4 · Thiếu chuẩn hoá NFC ở `clean_job_subject()`** (`app/email/sources.py`): chuẩn hoá `unicodedata.normalize("NFC", subject).strip()` trước khi gỡ `"Chuyển tiếp:"`.
13. **T49-F5 · `recover_intake()` khoá lặp vô hạn email `noreply`** (`app/email/inbound.py`, `app/email/sources.py`): lọc `NOREPLY_SQL_PATTERN` ngay trong SQL (vẫn tự khôi phục nếu HR sửa `candidate.email` sang email cá nhân) và giới hạn `.order_by(CvFile.created_at, CvFile.id).limit(200)`.
14. **T49-F6 · Bốn ca rò bố cục CV VN** (`src/ai/hr_ats_ai/anonymize.py`): xử lý icon riêng tư đứng riêng một dòng (`📍\n...`, `🎂\n...`), gỡ icon đầu dòng trước heuristic tên không nhãn (`👤 ...`), hỗ trợ tiêu đề sàn đảo vị trí (`TopCV - Lập trình viên Python - <Tên>`), bỏ cả khối `Người tham chiếu` nhiều dòng tới phần chuyên môn tiếp theo, và tách nhãn `Họ tên` theo `[|;•]`.

### `[MINOR]` & regression đã sửa kèm
- Sửa `tests/test_privacy_review_regressions.py::test_cv_download_audit_overlaps_authenticated_undo_without_deadlock` để tạo `UserSession` khớp contract T46.
- Thêm `permissions: { contents: read }` ở `.github/workflows/ci.yml` và thêm `src/.dockerignore`.
- Thêm kiểm tra `_check_origin`, `S3_CREDENTIALS_MISMATCH` và `smtp.example.com` trong `preflight.py`.
- Chuyển link đặt lại mật khẩu sang fragment `/reset-password#token=`, thêm `auth.passwordHint` tự phục vụ ở `vi.ts`, huỷ token reset khi vô hiệu hoá tài khoản ở `services/users.py`, ghi audit `auth.password_changed` ở `services/auth.py`, và đặt `Cache-Control: no-store` cho mọi endpoint `/api/v1/users`.
- Dùng `authorize(actor, "operations.view")` trong `services/operations.py`, lọc `cv_needs_review` theo `storage_key IS NOT NULL` và ứng viên còn hợp lệ như `cv_review.py`, trả `estimated_cost_usd = None` cho `fake`/`ollama` hoặc khi thiếu hoàn toàn token, ghi `parse_usage` với `job_id=None` trong nhánh `ErasedIntake`, sửa chuỗi `"Redis"` và đưa đơn vị `"ms"` vào `vi.ts`.
- Trả snapshot `upsert_my_scorecard()` từ `.returning(InterviewScorecard)` (`populate_existing=True`) trước `commit()` (`T48-F2`), bổ sung cờ `dirty` + reset state theo `interviewId` trong `interview-scorecard.tsx` (`T48-F3`), thêm hàng `Chưa phân loại mã lý do` trong `rejection-reasons-card.tsx` (`T48-F4`).
- Từ chối domain có dấu chấm đầu/`..`/local-part > 64 ký tự (`T49-F7`), kiểm `authorize(actor, "mailbox.view")` trực tiếp trong `queries.inbound_sources()` (`T49-F8`), sửa boundary `_SOCIAL_URL` để không hỏng `dropbox.com`/`nginx.com` (`T49-F11`), và đổi điều kiện `team` ở `reports.tsx` sang allowlist `user.role === "admin" || user.role === "lead"` (`T49-F10`).

## Cập nhật đóng `[MINOR]` bổ sung (PR #5 & `task/minor-hardening-ci-auth`)
- **Đã đóng ở PR #5 (`ca315f0`):** test Playwright E2E cho T46–T49 (`src/frontend/e2e/t46-t49-upgrades.spec.ts`, 2 passed 39,8s) và CI đầy đủ (`#48723428924`: backend 2759 passed / 0 skipped, frontend 213 passed, n8n 18/18 passed).
- **Đã đóng trên `task/minor-hardening-ci-auth`:** tăng `backend.timeout-minutes` trong `.github/workflows/ci.yml` từ `15` lên `25`; serialize refresh token liên tab bằng `navigator.locks` (`api.ts`); giới hạn tuổi phiên trượt tối đa tuyệt đối 30 ngày (`MAX_SESSION_SECONDS`); rate limit `POST /api/v1/auth/change-password` (10 lượt/phút/tài khoản); migration `0022_session_inbound_indexes` (`expires_at` trên `user_sessions`/`password_reset_tokens` và `received_at` trên `inbound_emails`) + dọn định kỳ `purge_expired_auth_records()` (giữ 30 ngày) trong `enforce_retention`; audit `user.updated` (metadata tên trường đổi); `Cache-Control: no-store` trên `error_response()`; so khớp `func.lower(InboundEmail.from_email)` khi purge T29; ánh xạ `INTERVIEW_ALREADY_COMPLETED` (`api.ts`/`vi.ts`); và test biên nửa đêm `Asia/Ho_Chi_Minh` (`17:00 UTC`) cho `/reports/rejections` và `/reports/sources`.

## Các `[MINOR]` nhỏ còn lại để theo dõi sau
- Pin IPAM subnet cố định cho `networks.internal` trong `docker-compose.prod.yml` và thu hẹp `TRUSTED_PROXY_IPS` theo hạ tầng thực tế.
- Gộp 11 `COUNT(*)` trong `services/operations.py` thành 3 truy vấn `FILTER`; kiểm tra `head_bucket` S3 thật khi `skip_live_deps=False`.
- Cân nhắc backfill `inbound_emails.channel` lịch sử từ `from_email` non-null (hiện áp dụng từ sau migration `0021_inbound_channel`), cân nhắc có tính bản ghi `purged:` vào `/reports/sources` hay giữ quy tắc loại `deleted_at`, và giữ hay bỏ làm tròn sớm 4 chữ số thập phân ở `/reports/rejections` & `/reports/sources`.
