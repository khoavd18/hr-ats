# Hướng dẫn & Checklist nghiệm thu Staging / Production — `hr-ats`

Tài liệu này bổ sung cho [docs/deploy.md](deploy.md) để đội kỹ thuật, HR và pháp chế nghiệm thu từng hạng mục `NOT TESTED` trước khi đưa CV ứng viên thật vào hệ thống (mốc mã nguồn: migration head `0026_integration_secrets`).

> **Nguyên tắc bắt buộc**
> - Không dùng CV thật, email thật hoặc số điện thoại thật của ứng viên trong bước smoke test kỹ thuật; chỉ nạp dữ liệu giả hoặc CV đã được ẩn danh hoàn toàn và có sự cho phép.
> - Không tự ý gán ngưỡng độ chính xác AI, đơn giá USD hay thay đổi định nghĩa KPI; mọi mục `UNKNOWN` phải do người phụ trách ký duyệt.
> - Không dán `.env.prod`, API key, link `/reset-password#token=...` hay nội dung CV vào ticket/chat/log.

---

## 0. Cổng phê duyệt trước khi nạp dữ liệu thật (Bắt buộc)

| # | Hạng mục | Tài liệu đối chiếu | Chủ sở hữu | Trạng thái |
|---|---|---|---|---|
| G1 | Thẩm định tuân thủ Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 & Nghị định 356/2025/NĐ-CP (cơ sở pháp lý/đồng ý ứng viên, chuyển dữ liệu ra nước ngoài nếu dùng LLM cloud, thời hạn lưu `DATA_RETENTION_MONTHS`, marker HMAC ngắn hạn `erased_contacts` #110, và thời hạn lưu/xoá bản sao lưu #108) | [spec 07](specs/07-security-privacy.md), [open-questions.md](specs/open-questions.md) | Pháp chế (`UNKNOWN`) | [ ] Chưa duyệt |
| G2 | Rà soát bản quyền `PyMuPDF` (AGPL-3.0 hoặc license thương mại phù hợp mô hình vận hành) | `src/backend/pyproject.toml`, [deploy.md](deploy.md) | Pháp chế / Kỹ thuật | [ ] Chưa duyệt |
| G3 | Chốt nhà cung cấp LLM, `LLM_MODEL` cố định, `EMBEDDING_MODEL` và chính sách dữ liệu | [llm-contract.md](ml/llm-contract.md) | Kỹ thuật / Quản lý | [ ] Chưa duyệt |
| G4 | Chốt đơn giá `LLM_INPUT_COST_PER_1M_USD` và `LLM_OUTPUT_COST_PER_1M_USD` (hoặc giữ trống để hiển thị "Chưa cấu hình đơn giá") | [open-questions.md](specs/open-questions.md) (#124) | Vận hành / Tài chính | [ ] Chưa duyệt |
| G5 | Rà soát & duyệt 13 KPI tuyển dụng (`status: draft` → `approved`) cùng 2 báo cáo nháp `GET /reports/rejections` và `GET /reports/sources` | [kpi-list.md](metrics/kpi-list.md), [open-questions.md](specs/open-questions.md) (#94–#99, #125, #126) | Trưởng phòng HR | [ ] Chưa duyệt |
| G6 | Chốt các câu hỏi mặc định kỹ thuật của Đợt A & T46–T49 (10 phiên/tài khoản, cooldown reset 60s, thang điểm scorecard 1–5, chính sách auto-receipt `cv_received` với CV từ sàn tuyển dụng) | [open-questions.md](specs/open-questions.md) (#122–#126) | HR & Kỹ thuật | [ ] Chưa duyệt |

---

## 1. Cấu hình `.env.prod` & kiểm tra `preflight`

Tạo `.env.prod` trên máy chủ từ `.env.prod.example` (`chmod 600 .env.prod`, không commit vào git).

```bash
# Sinh 3 giá trị bí mật độc lập (chạy trực tiếp trên máy chủ)
python3 - <<'PY'
import secrets
print("SECRET_KEY=" + secrets.token_hex(32))
print("POSTGRES_PASSWORD=" + secrets.token_urlsafe(24))
print("REDIS_PASSWORD=" + secrets.token_urlsafe(24))
PY
```

Kiểm tra các mục sau trong `.env.prod`:
- [ ] `APP_ENV=prod` và `APP_TIMEZONE=Asia/Ho_Chi_Minh`.
- [ ] Không còn bất kỳ giá trị nào bắt đầu/chứa `THAY-BANG-` (từ bản hardening PR #4, `Settings` và `preflight` từ chối ngay trong `prod`).
- [ ] Mật khẩu trong `DATABASE_URL` khớp `POSTGRES_PASSWORD`; mật khẩu trong `REDIS_URL` khớp `REDIS_PASSWORD` (không để trống `redis://:@...`).
- [ ] `DOMAIN` và `FRONTEND_ORIGIN` (`https://<domain-thật>`) khớp nhau; `TRUSTED_PROXY_IPS` chỉ chứa CIDR mạng Docker nội bộ của Caddy (tuyệt đối không đặt `*`).
- [ ] `INSTALL_LOCAL_EMBEDDING=true` nếu dùng `EMBEDDING_PROVIDER=local`; đặt `API_WORKERS=1`, `WORKER_CONCURRENCY=1` cho máy chủ 8 GB RAM (tăng lên `2`/`2` khi có ≥ 16 GB RAM).
- [ ] Nếu bật `STORAGE_BACKEND=s3`, khai báo `S3_BUCKET` cùng đủ cặp `S3_ACCESS_KEY` + `S3_SECRET_KEY` (hoặc để trống cả hai nếu dùng IAM role).

Chạy dựng stack, migrate tới head và chạy `preflight`:

```bash
cd /srv/hr-ats
docker compose --env-file .env.prod -f docker-compose.prod.yml config --quiet
docker compose --env-file .env.prod -f docker-compose.prod.yml build
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d db redis
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api alembic upgrade head
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api alembic current
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
  python -m app.scripts.preflight --strict
```

- [ ] `alembic current` hiển thị `0026_integration_secrets (head)`.
- [ ] `preflight --strict` trả về JSON `"status": "ok"` (mã thoát `0`) cho đủ 11 mục (`credentials`, `origin`, `llm`, `embedding`, `ocr`, `storage`, `smtp`, `email_oauth`, `zalo_zns`, `database`, `redis`; hoặc 9 mục cấu hình cục bộ khi truyền `--skip-live-deps`), và **không** in giá trị secret ra stdout.

---

## 2. Hạ tầng, TLS, Healthcheck & Phân quyền container

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d
docker compose --env-file .env.prod -f docker-compose.prod.yml ps

# Kiểm tra HTTPS, healthcheck và header bảo mật
curl -fsS -I "https://${DOMAIN}/api/v1/health"
curl -fsS "https://${DOMAIN}/api/v1/health"

# Xác nhận db và web không chứa bí mật ứng dụng (SECRET_KEY / API key)
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T db env | grep -E 'SECRET_KEY|API_KEY|SMTP_PASSWORD' || echo "DB_ENV_CLEAN"
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T web env | grep -E 'SECRET_KEY|API_KEY|SMTP_PASSWORD' || echo "WEB_ENV_CLEAN"
```

- [ ] Toàn bộ service `db`, `redis`, `api`, `worker` ở trạng thái `healthy`; `beat`, `web`, `caddy` đang `Up`.
- [ ] `GET https://<DOMAIN>/api/v1/health` trả `200`, có TLS hợp lệ và các header `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, không lộ header `Server`.
- [ ] Cả `db` và `web` in `DB_ENV_CLEAN` / `WEB_ENV_CLEAN`.
- [ ] Chỉ mở cổng `80`/`443` ra ngoài; PostgreSQL (`5432`) và Redis (`6379`) không publish ra host.
- [ ] Thử upload tệp > 20 MiB tới route thường bị Caddy chặn `413`; upload lô PDF/DOCX hợp lệ (mỗi tệp ≤ 10 MiB, tổng > 20 MiB và ≤ 501 MiB) tới `POST /api/v1/cv-files` đi qua Caddy bình thường.

---

## 3. Nghiệm thu LLM thật & Local Embedding (`BAAI/bge-m3`)

```bash
# Smoke test provider LLM bằng text mô phỏng (không dùng CV thật)
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
  python -m app.scripts.llm_smoke --provider "${LLM_PROVIDER}" --model "<approved-model-id>"

# Làm ấm và kiểm tra dung lượng RAM khi nạp model embedding local (nếu EMBEDDING_PROVIDER=local)
docker stats --no-stream
```

- [ ] `llm_smoke` chạy qua cả 4 tác vụ (`parse_cv_basic`, `parse_cv_experience`, `parse_cv_skills`, `score_cv`) và trả mã thoát `0`.
- [ ] Nếu dùng `EMBEDDING_PROVIDER=local`, tạo 1 Job giả và tải lên 2 CV giả (PDF + DOCX + 1 ảnh scan tiếng Việt); xác nhận model tải vào volume `ai_models` (không tải lại sau khi `restart worker`), OCR trích xuất được tiếng Việt có dấu, và RAM khả dụng không chạm ngưỡng OOM.
- [ ] Đăng nhập `admin`, mở **Cài đặt → Giám sát hệ thống** (`/settings`):
  - Thấy độ sâu 3 hàng đợi xử lý nền (không báo lỗi kết nối).
  - Thấy số lượt gọi AI từ các CV giả vừa chấm; nếu chưa đặt đơn giá thì cột chi phí hiện "Chưa cấu hình đơn giá", nếu đã đặt thì khớp công thức theo bảng giá đã duyệt.
  - Tài khoản `lead` / `recruiter` không thấy tab này và gọi trực tiếp `GET /api/v1/settings/operations` nhận `403`.

---

## 4. Đánh giá chất lượng & thiên lệch AI (`T31`)

Chạy trước với bộ tổng hợp, sau đó chạy trên **100–200 CV cũ đã ẩn danh** ngoài repo (có nhãn kết quả tuyển dụng thật và đánh giá của recruiter).

```bash
# Chạy trong src/backend/ (hoặc container api tạm gắn thư mục dữ liệu đã ẩn danh :ro)
# 1. Bộ tổng hợp offline/smoke
uv run python -m hr_ats_ai.eval.run_parse_eval --provider "${LLM_PROVIDER}" --model "<approved-model-id>" --data synthetic
uv run python -m hr_ats_ai.eval.run_score_eval --provider "${LLM_PROVIDER}" --model "<approved-model-id>" --data synthetic
uv run python -m hr_ats_ai.eval.run_bias_check --provider "${LLM_PROVIDER}" --model "<approved-model-id>" --data synthetic

# 2. Bộ 100-200 CV lịch sử đã ẩn danh (để ngoài repo, không commit)
EVAL_DATA_DIR=/secure/anon-eval-set \
  uv run python -m hr_ats_ai.eval.run_score_eval --provider "${LLM_PROVIDER}" --model "<approved-model-id>"
```

- [ ] Lưu báo cáo sinh ra tại `src/ai/var/reports/` (không chứa CV thô/PII).
- [ ] Chỉ số đạt ngưỡng nghiệm thu do team chốt (`UNKNOWN` — ghi rõ vào [llm-contract.md](ml/llm-contract.md) trước khi mở rộng):
  - Parse: exact-match `name`/`title`/`location`/`yoe`, F1 `skills`.
  - Score: `precision@10`, Cohen's kappa, ma trận nhầm lẫn.
  - Bias: kiểm tra mọi nhóm tên có cảnh báo chênh lệch `> 5` điểm; xác nhận không lộ tên/giới tính/tuổi/địa chỉ sang provider.

---

## 5. Nghiệm thu SMTP, Tài khoản đa thiết bị & Đặt lại mật khẩu (`T46`)

- [ ] Tạo 3 tài khoản thử nghiệm (`admin`, `lead`, `recruiter`) qua `create_admin` / **Cài đặt → Người dùng**; kiểm tra phản hồi `GET /api/v1/users` có `Cache-Control: no-store`.
- [ ] Đăng nhập cùng tài khoản trên 2 trình duyệt/thiết bị khác nhau; mở `/account`, xác nhận thấy đủ 2 phiên, đăng xuất 1 phiên kia thành công trong khi phiên hiện tại vẫn dùng được.
- [ ] Thử quên mật khẩu tại `/forgot-password` với:
  - Email không tồn tại → nhận cùng thông báo `202`, không gửi email.
  - Email thử nghiệm đang hoạt động → nhận email đặt lại mật khẩu qua SMTP TLS; đường dẫn có dạng `https://<DOMAIN>/reset-password#token=...`.
  - Gửi lại ngay trong vòng 60 giây → vẫn trả `202` đồng nhất nhưng **không** gửi email thứ hai và không vô hiệu link đầu tiên.
- [ ] Mở link trong email → xác nhận trình duyệt xoá ngay `#token=...` khỏi thanh địa chỉ; đặt mật khẩu mới (12–128 ký tự) → đổi thành công, phiên cũ bị đăng xuất, mở lại link cũ bị từ chối.
- [ ] Kiểm tra log `api`, `worker`, `caddy`: **không** xuất hiện token đặt lại mật khẩu thô, mật khẩu mới hay địa chỉ email người nhận.
- [ ] Thử chức năng admin đặt lại mật khẩu cho user khác (thành công, cưỡng bức đăng xuất phiên cũ) và tự đặt lại cho chính mình (bị chặn `409`).

---

## 6. Nghiệm thu IMAP hộp thư tuyển dụng & Kênh Việt Nam (`T24`, `T44`, `T49`)

Nếu bật `IMAP_ENABLED=true`:
- [ ] Mở **Cài đặt → Hộp thư** bằng `admin`/`lead`, xác nhận lượt `poll_inbox` (mỗi 300 giây qua `beat`) ghi `last_read_at` mới và không có `last_error`.
- [ ] Gửi/chuyển tiếp email thử nghiệm đính kèm CV giả với:
  - Tiêu đề chứa mã `[JOB-XXXXXXXX]` → tự gắn đúng Job đang mở.
  - Tiêu đề chuyển tiếp kèm thẻ sàn (ví dụ `Fwd: [TopCV] <Tên Job>`, kể cả Unicode NFD từ Apple Mail) → tự gắn đúng Job nếu chỉ có 1 Job đang mở trùng tên.
  - Tên miền thật của các sàn đang dùng (`topcv.vn`, `vietnamworks.com`, `linkedin.com`, `itviec.com`, `careerviet.vn`, `glints.com`) → ghi nhận đúng cột `channel`.
  - CV giả chứa địa chỉ nhận dạng `noreply@...` / `no-reply@...` → hệ thống **không** gửi email xác nhận tự động `cv_received`.
- [ ] Mở `/reports` bằng `admin`/`lead`, bấm **Xem nguồn email CV** → hiển thị đúng phân bố theo 7 kênh; xác nhận tài khoản `recruiter` không thấy thẻ này và gọi trực tiếp `GET /api/v1/reports/sources` nhận `403`.
- [ ] Tải thử 1 CV giả có nhãn `CCCD`, `MST`, `BHXH` hoặc mã `BHYT` 15 ký tự → bị chặn trước khi gọi LLM và chuyển sang `/cv-review` (`Hàng đợi CV cần kiểm tra`).

---

## 7. Nghiệm thu luồng HR cốt lõi & Xoá dữ liệu cá nhân (`T29`, `T45`, `T48`)

- [ ] **Kanban & Hoàn tác (`T19–T20`):** đổi stage kéo thả + bấm hoàn tác trong toast; kéo sang *Không phù hợp* bắt buộc chọn 1 trong 6 lý do chuẩn.
- [ ] **Email có người duyệt (`T23`):** kiểm tra email mời phỏng vấn, từ chối và offer đều phải qua bước xem trước và HR bấm xác nhận mới gửi đi (không tự gửi khi kéo stage).
- [ ] **Scorecard & Lý do từ chối (`T48`):** 2 người có quyền Job cùng chấm một lịch phỏng vấn tại drawer ứng viên, kiểm tra điểm trung bình đúng và tải lại không mất dữ liệu; bấm **Xem phân bố lý do từ chối** tại `/reports` kiểm tra khớp số liệu.
- [ ] **Báo cáo AI có quản lý duyệt (`T45`):** tạo bản nháp tại `/reports/drafts`, kiểm tra AI chỉ tóm tắt 7 tổng số (không bịa số, không chứa PII), thử sửa nội dung, xem trước và bấm duyệt gửi email (hoặc Telegram nếu bật n8n).
- [ ] **Xoá theo yêu cầu (`T29`):** trên một ứng viên thử nghiệm đã có CV, email inbound và scorecard, tạo và thực thi yêu cầu xoá; xác nhận file CV vật lý bị xoá, `from_email`/`subject` của email inbound và `criteria_scores`/`strengths`/`concerns` của scorecard về `NULL`, nhưng cột danh mục `rejected_reason_code` và `inbound_emails.channel` vẫn giữ nguyên cho tính toàn vẹn schema.

---

## 8. Tích hợp tuỳ chọn (n8n, Telegram, Google Calendar, W6/W7, Email OAuth2, Zalo OA/ZNS)

Chỉ thực hiện từng mục tương ứng với tích hợp mà đơn vị bật:
- [ ] **n8n & cảnh báo nội bộ (W1, W2, W4, W5):** xác nhận truy cập trang quản trị `https://<N8N_DOMAIN>` từ IP **ngoài** `N8N_ADMIN_NETWORKS` bị Caddy chặn `403`; kiểm tra webhook HMAC/Telegram bằng nút **Gửi thử** trong **Cài đặt → Tích hợp** và đối chiếu log chỉ lưu metadata tối thiểu.
- [ ] **Google Calendar (W3 / `T41`):** thực hiện đầy đủ theo [docs/google-calendar-live.md](google-calendar-live.md) và [automation/n8n/README.md](../automation/n8n/README.md) trên lịch thử nghiệm (tạo → đổi giờ → huỷ lịch).
- [ ] **Đăng tin tuyển dụng thủ công (W7 / `T43`):** tạo token dịch vụ scope `jobs:publish`, bật kênh `job-publishing` trong **Cài đặt → Tích hợp**, thử đăng/gỡ tin từ tab **Thông tin** của 1 Job mẫu (qua hộp thoại xác nhận) và kiểm tra callback receipt không lộ khoảng lương hoặc liên hệ đơn vị tuyển dụng.
- [ ] **Nhận CV từ biểu mẫu ngoài (W6 / `T42`):** **giữ `INTEGRATION_CV_INTAKE_ENABLED=false` cho đến khi pháp chế duyệt** nội dung đồng ý và cửa sổ `consent_at` (#117) theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP; khi thử trên staging với CV giả, kiểm tra từ chối khi thiếu đồng ý, giữ quyền chống trùng `Idempotency-Key` và chặn tự gộp danh tính (`CV_IDENTITY_REVIEW_REQUIRED`).
- [ ] **Email OAuth2 `XOAUTH2` (`T50`, `T54`):** khi bật `SMTP_AUTH_MODE` / `IMAP_AUTH_MODE` sang `google_oauth2` hoặc `microsoft_oauth2` (dùng chung `EMAIL_OAUTH_*` hoặc tách riêng `SMTP_OAUTH_*` / `IMAP_OAUTH_*` nếu dùng 2 hộp thư/nhà cung cấp khác nhau), xác nhận `preflight --strict` qua mục `email_oauth` (bắt buộc `SMTP_TLS=true`), mở **Cài đặt → Giám sát hệ thống** bấm **Kiểm tra kết nối** cho SMTP/IMAP/Zalo (không gửi tin thật, trả `Kết nối tốt`), sau đó gửi thử 1 email xác nhận và nhận 1 lượt `poll_inbox` thành công mà không lộ token ra log.
- [ ] **Zalo OA nội bộ & Zalo ZNS (`T51`–`T52`):** **giữ `ZALO_ZNS_ENABLED=false` cho đến khi pháp chế duyệt** và mẫu ZNS được Zalo phê duyệt (#119). Với Zalo OA nội bộ qua n8n (`zalo-oa-notify.json`), xác nhận chỉ gửi thông báo có liên kết `/applications/{id}` không chứa PII. Với Zalo ZNS trên staging, kiểm tra tạo mẫu trong **Cài đặt → Mẫu Zalo**, tạo nháp + xem trước + xác nhận gửi từ drawer hồ sơ ứng viên có `consent_at`, kiểm tra refresh token xoay vòng được niêm phong trong bảng `integration_secrets` (sống sót sau khi khởi động lại Redis) và Beat `recover_stuck_zalo_messages` đang chạy mỗi 5 phút.

---

## 9. Diễn tập sao lưu, khôi phục & Kế hoạch rollback

```bash
# Chuẩn bị thư mục riêng cho backup file CV (quyền uid 1000 khớp USER app trong api Dockerfile)
mkdir -p src/backend/var/storage-backups
sudo chown 1000:1000 src/backend/var/storage-backups
chmod 700 src/backend/var/storage-backups

# Chạy sao lưu thử
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T db /backup/backup-db.sh
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps \
  -v "$(pwd)/src/backend/scripts/backup:/backup:ro" \
  -v "$(pwd)/src/backend/var/storage-backups:/backups" \
  --entrypoint bash api /backup/backup-storage.sh

# Kiểm tra quyền tệp archive CV phải là 600 (-rw-------)
stat -c '%a %n' src/backend/var/storage-backups/storage_*.tar.gz
```

- [ ] Đã cấu hình cron chạy hằng ngày (kèm bản sao mã hoá ra ngoài máy chủ/ổ đĩa khác).
- [ ] Đã diễn tập **khôi phục thật** cả cặp `hr_ats_*.sql.gz` + `storage_*.tar.gz` lên một môi trường/volume cô lập theo [docs/deploy.md](deploy.md#khôi-phục-database-và-file-cv), khởi động lại và mở được CV đã sao lưu.
- [ ] Đã xác nhận `restore-storage.sh` từ chối archive hỏng mà không xoá dữ liệu hiện có (đã được kiểm chứng trong bản hardening PR #4).
- [ ] **Quy tắc rollback khi gặp sự cố phát hành:** dừng cập nhật image và quay về tag `APP_VERSION` trước đó; **không** chạy `alembic downgrade` trên database production đã có dữ liệu mới (các migration `0015`–`0026` đều là additive). Khi có sự cố tích hợp/email/Zalo, tắt cờ `IMAP_ENABLED=false`, `INTEGRATION_WEBHOOKS_ENABLED=false`, `INTEGRATION_CV_INTAKE_ENABLED=false` hoặc `ZALO_ZNS_ENABLED=false` trước rồi điều tra log.

---

## 10. Ký duyệt Go / No-Go & Theo dõi 72 giờ đầu

| Vai trò | Họ tên | Kết luận | Ngày | Ghi chú |
|---|---|---|---|---|
| Vận hành / Kỹ thuật | | [ ] Go  [ ] No-Go | | |
| Trưởng nhóm HR | | [ ] Go  [ ] No-Go | | |
| Pháp chế / DPO | | [ ] Go  [ ] No-Go | | |

**Theo dõi bắt buộc trong 72 giờ đầu sau khi mở cho nhóm pilot nhỏ (khuyến nghị 1–2 tuần trước khi mở toàn team):**
- [ ] Kiểm tra **Cài đặt → Giám sát hệ thống** mỗi sáng: độ sâu hàng đợi, tỉ lệ lỗi CV (`needs_review`), lỗi email, lỗi webhook và mức dùng AI.
- [ ] Kiểm tra dung lượng đĩa (`df -h`), RAM/swap (`free -h`, `docker stats --no-stream`) và log cron backup DB + file CV.
- [ ] Thu thập phản hồi nút **"Không đồng ý"** với kết quả AI và điều chỉnh quy trình vận hành cùng HR trước khi mở rộng.
