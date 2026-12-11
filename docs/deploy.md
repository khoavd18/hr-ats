# Hướng dẫn triển khai hr-ats

## Yêu cầu máy chủ

| Mục | Tối thiểu | Khuyến nghị |
|---|---|---|
| CPU | 2 vCPU | 4 vCPU |
| RAM | 8 GB (khi dùng `BAAI/bge-m3` local với `API_WORKERS=1`, `WORKER_CONCURRENCY=1`) | 16 GB (khi `API_WORKERS=2`, `WORKER_CONCURRENCY=2`) |
| Ổ đĩa | 40 GB SSD | 100 GB SSD |
| OS | Ubuntu 22.04 / 24.04 LTS | Ubuntu 24.04 LTS |
| Docker | ≥ 25 | Docker Engine 27 |
| Docker Compose | ≥ 2.24 | Docker Compose 2.29 |

**Lưu ý:**
- Model embedding `BAAI/bge-m3` cần ~1.5 GB ổ đĩa (lưu trong volume `ai_models`, tải một lần) và **~2 GB RAM cho mỗi tiến trình** `uvicorn`/`celery` gọi embedding. Điều chỉnh `API_WORKERS` và `WORKER_CONCURRENCY` theo dung lượng RAM thực tế để tránh OOM.
- Nếu dùng Tesseract OCR với nhiều CV scan cùng lúc, cần thêm CPU.
- Trước khi dùng với dữ liệu ứng viên thật, cần rà soát bản quyền `PyMuPDF` (AGPL/commercial), chốt provider/model trong `docs/ml/llm-contract.md`, xác nhận pháp chế theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và hoàn tất từng mục trong [checklist nghiệm thu staging/production](go-live-checklist.md).

---

## Cài đặt lần đầu

### 1. Cài Docker

```bash
# Ubuntu
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# Đăng xuất và đăng nhập lại để áp dụng group
```

### 2. Clone repo

```bash
git clone https://github.com/<org>/hr-ats.git /srv/hr-ats
cd /srv/hr-ats
```

### 3. Cấu hình môi trường

```bash
cp .env.prod.example .env.prod
# Mở .env.prod và điền các giá trị bắt buộc:
#   SECRET_KEY, POSTGRES_PASSWORD, ANTHROPIC_API_KEY (hoặc OPENAI_API_KEY),
#   SMTP_HOST, SMTP_USER, SMTP_PASSWORD, DOMAIN
nano .env.prod
```

**Biến bắt buộc phải đặt trước khi chạy:**

| Biến | Mô tả |
|---|---|
| `SECRET_KEY` | Key bí mật JWT (tạo bằng `python -c "import secrets; print(secrets.token_hex(32))"`) |
| `POSTGRES_PASSWORD` | Mật khẩu PostgreSQL (đặt mạnh, ít nhất 16 ký tự; khớp `DATABASE_URL`) |
| `REDIS_PASSWORD` | Mật khẩu Redis (đặt mạnh, ít nhất 16 ký tự; khớp `REDIS_URL`) |
| `DOMAIN` | Domain của hệ thống (ví dụ: `ats.example.com`) |
| `LLM_PROVIDER` + `LLM_MODEL` + API key | Provider/model đã duyệt trong `docs/ml/llm-contract.md` (`anthropic` / `openai` / `ollama`) |
| `INSTALL_LOCAL_EMBEDDING` | Giữ `true` khi build image chạy `EMBEDDING_PROVIDER=local` (`BAAI/bge-m3`) |
| `TRUSTED_PROXY_IPS` | CIDR mạng Docker nội bộ của Caddy (mặc định `172.16.0.0/12,10.0.0.0/8,192.168.0.0/16`, không đặt `*`) |
| `SMTP_HOST` / `SMTP_USER` / `SMTP_PASSWORD` | Cấu hình SMTP để gửi email |
| `FRONTEND_ORIGIN` | URL đầy đủ của frontend (ví dụ: `https://ats.example.com`) |

### 4. Build image

```bash
cd /srv/hr-ats
docker compose --env-file .env.prod -f docker-compose.prod.yml build
```

### 5. Khởi động database trước

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d db redis
# Chờ db healthy (khoảng 10-20 giây)
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
```

### 6. Chạy migration

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
    alembic upgrade head
```

### 7. Tạo tài khoản admin đầu tiên

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
    python -m app.scripts.create_admin --email admin@example.com
```

Lệnh hỏi mật khẩu hai lần qua terminal và tạo user với role `admin`.

### 8. Chạy kiểm tra preflight trước khi mở dịch vụ

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
    python -m app.scripts.preflight
```

Lệnh kiểm tra cấu hình LLM/embedding/OCR, quyền ghi storage, kết nối PostgreSQL + extension `vector`/`unaccent`, trạng thái migration Alembic và kết nối Redis mà không in secret hay dữ liệu cá nhân. Thêm `--strict` nếu muốn coi cảnh báo (ví dụ SMTP/Redis) là lỗi.

### 9. Khởi động toàn bộ hệ thống

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d
# Kiểm tra tất cả services đang chạy
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
```

### 10. Kiểm tra hoạt động

```bash
# API health (khớp prefix /api/v1 của FastAPI)
curl -f https://ats.example.com/api/v1/health

# Logs
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f api
```

---

## T37 · Chạy n8n nội bộ

Compose mặc định chỉ chạy ATS. Khi dùng n8n, đặt các giá trị sau ở
`.env.prod` và chạy thêm overlay `docker-compose.automation.yml`.

- `N8N_DOMAIN` là tên miền riêng trỏ tới Caddy, ví dụ
  `automation.example.com`.
- `N8N_ADMIN_NETWORKS` là danh sách IP hoặc CIDR của quản trị viên và VPN,
  cách nhau bằng dấu cách. Caddy chỉ chuyển tiếp trang quản trị từ các
  mạng này, dựa trên IP kết nối trực tiếp. Cài tài khoản owner từ mạng
  được phép ngay sau khi khởi động.
- `N8N_POSTGRES_ADMIN_PASSWORD`, `N8N_DB_PASSWORD` và
  `N8N_ENCRYPTION_KEY` dùng ba giá trị ngẫu nhiên riêng. Giữ khóa mã hóa
  trong nơi lưu bí mật, cùng kế hoạch khôi phục. Mất khóa khiến n8n không
  đọc được credential trong bản backup.

```bash
automation() {
  docker compose --env-file .env.prod -f docker-compose.prod.yml \
    -f docker-compose.automation.yml --profile automation "$@"
}
automation config --quiet
automation up -d --wait
automation ps
```

Caddy cấp HTTPS cho tên miền n8n. Cổng n8n và PostgreSQL của n8n chỉ có
trong các mạng Compose phù hợp. Caddy cho phép POST dưới
`/webhook/hr-ats/` đến n8n. Chỉ publish workflow ATS đã kiểm xác thực.
Khi bật luồng HMAC, đặt `INTEGRATION_WEBHOOK_ORIGIN` bằng origin HTTPS
của n8n, điền `INTEGRATION_WEBHOOK_SECRET` và bật
`INTEGRATION_WEBHOOKS_ENABLED`. Cấu hình HMAC nằm trong
[spec tích hợp](specs/09-integrations.md).

Overlay tắt lưu execution, public API, community packages và quyền đọc
biến môi trường trong node. Các workflow và credential được lưu trong
database n8n. Khi có tích hợp cần gọi ngược ATS, xét allowlist đích riêng
cho flow đó. [Tùy chọn bảo mật n8n](https://docs.n8n.io/deploy/host-n8n/configure-n8n/basic-configuration/use-environment-variables/security/)

### Backup và kiểm tra khôi phục n8n

```bash
automation exec -T n8n-db sh /backup-n8n.sh
```

Lệnh in đường dẫn file thành công. Bản backup nằm trong
`src/backend/var/backups/n8n/`. Đặt lịch theo lịch backup của máy chủ và
lưu bản sao mã hóa ở nơi vận hành quản lý. Giữ riêng encryption key và
volume `n8n_state` để khôi phục cấu hình trên đĩa.

Trên một stack khôi phục cô lập với đúng phiên bản n8n, khởi động riêng
`n8n-db`. Đặt file backup vào thư mục tương ứng rồi restore vào database
vừa tạo. Sau khi kiểm tra, cấu hình workflow tích hợp trong môi trường
khôi phục trước khi chuyển lưu lượng.

```bash
automation up -d --wait n8n-db
automation exec -T n8n-db pg_restore -U postgres --dbname=n8n \
  --role=n8n --no-owner --no-privileges --exit-on-error "/backups/n8n_<timestamp>_<id>.dump"
```

Để dừng tích hợp, tắt `INTEGRATION_WEBHOOKS_ENABLED` trên worker/Beat rồi
chạy `automation stop n8n n8n-db`. Sau đó chạy lại Caddy với Compose cơ
bản nếu cần gỡ vhost n8n. Volume PostgreSQL và n8n được giữ cho lần bật lại.

## Backup database và file CV hằng ngày

Khi dùng `STORAGE_BACKEND=local`, cần sao lưu **đồng thời** PostgreSQL và volume `storage_data` (nếu chỉ sao lưu DB, bản khôi phục sẽ thiếu file CV gốc). Tạo thư mục riêng `src/backend/var/storage-backups` thuộc quyền ghi của container `api` (`uid 1000`: `mkdir -p src/backend/var/storage-backups && sudo chown 1000:1000 src/backend/var/storage-backups && chmod 700 src/backend/var/storage-backups`) tách khỏi `src/backend/var/backups` của `db`. Lưu ý pháp lý (`docs/specs/open-questions.md` #108): bản sao lưu giữ file tối đa 14 ngày; pháp chế cần xác nhận chính sách xoá backup đối với yêu cầu xoá dữ liệu cá nhân.

### Cài đặt tự động (cron trên máy host)

```bash
# Mở crontab
crontab -e

# Backup DB lúc 2:00 SA và backup file CV lúc 2:10 SA hằng ngày
0 2 * * * docker compose --env-file /srv/hr-ats/.env.prod -f /srv/hr-ats/docker-compose.prod.yml exec -T db /backup/backup-db.sh >> /srv/hr-ats/src/backend/var/backups/backup.log 2>&1
10 2 * * * docker compose --env-file /srv/hr-ats/.env.prod -f /srv/hr-ats/docker-compose.prod.yml run --rm --no-deps -v /srv/hr-ats/src/backend/scripts/backup:/backup:ro -v /srv/hr-ats/src/backend/var/storage-backups:/backups --entrypoint bash api /backup/backup-storage.sh >> /srv/hr-ats/src/backend/var/storage-backups/backup-storage.log 2>&1
```

### Chạy backup thủ công

```bash
# 1. Backup PostgreSQL
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T db /backup/backup-db.sh

# 2. Backup file CV (STORAGE_BACKEND=local, tạo archive quyền 0600 nhờ umask 077)
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps \
    -v "$(pwd)/src/backend/scripts/backup:/backup:ro" \
    -v "$(pwd)/src/backend/var/storage-backups:/backups" \
    --entrypoint bash api /backup/backup-storage.sh
```

### Kiểm tra các bản backup

```bash
ls -lh src/backend/var/backups/ src/backend/var/storage-backups/
```

Backup DB (`hr_ats_*.sql.gz`) lưu tại `src/backend/var/backups/` và backup file CV (`storage_*.tar.gz`) lưu tại `src/backend/var/storage-backups/`. Cả hai script tự dọn bản cũ hơn 14 ngày. Sao lưu ra ngoài máy chủ (mã hoá):

```bash
# Ví dụ copy cặp backup mới nhất ra thư mục mount ngoài
cp "$(ls -t src/backend/var/backups/hr_ats_*.sql.gz | head -1)" /mnt/backup/
cp "$(ls -t src/backend/var/storage-backups/storage_*.tar.gz | head -1)" /mnt/backup/
```

---

## Khôi phục database và file CV

> **Cảnh báo:** Khôi phục sẽ xoá toàn bộ dữ liệu hiện tại. Khi dùng `STORAGE_BACKEND=local`, cần khôi phục cả DB và file CV cùng thời điểm.

```bash
# 1. Dừng api, worker và beat (tránh ghi dữ liệu khi đang restore)
docker compose --env-file .env.prod -f docker-compose.prod.yml stop api worker beat

# 2. Xem danh sách backup
ls -lh src/backend/var/backups/

# 3. Khôi phục PostgreSQL
docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T db \
    /backup/restore-db.sh /backups/hr_ats_20260101_020000.sql.gz

# 4. Khôi phục file CV (nếu dùng STORAGE_BACKEND=local)
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps \
    -v "$(pwd)/src/backend/scripts/backup:/backup:ro" \
    -v "$(pwd)/src/backend/var/storage-backups:/backups:ro" \
    --entrypoint bash api /backup/restore-storage.sh /backups/storage_20260101_021000.tar.gz

# 5. Kiểm tra preflight và khởi động lại
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
    python -m app.scripts.preflight
docker compose --env-file .env.prod -f docker-compose.prod.yml start api worker beat
```

---

## Cập nhật phiên bản

Khi chuyển từ bố cục cũ, giữ lại các volume PostgreSQL và storage với cùng tên dự án Compose. Nếu cấu hình đã dùng đường dẫn tuyệt đối `/app/var/storage`, cập nhật nó thành `/app/src/backend/var/storage`. Chuyển các bản backup cần giữ từ `scripts/backup/` cũ vào `src/backend/var/backups/` và cập nhật lệnh cron theo phần trên.

```bash
cd /srv/hr-ats

# 1. Lấy code mới
git pull origin main

# 2. Build image mới
docker compose --env-file .env.prod -f docker-compose.prod.yml build

# 3. Chạy migration (nếu có thay đổi schema)
docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm api \
    alembic upgrade head

# 4. Khởi động lại services (rolling update)
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --no-deps api worker beat web

# 5. Kiểm tra
docker compose --env-file .env.prod -f docker-compose.prod.yml ps
docker compose --env-file .env.prod -f docker-compose.prod.yml logs --tail=50 api
```

---

## Mã hoá ổ đĩa

Khuyến nghị bật LUKS cho partition chứa dữ liệu trước khi cài đặt:

```bash
# Ví dụ mã hoá partition /dev/sdb (thực hiện trên máy chủ trước khi mount)
cryptsetup luksFormat /dev/sdb
cryptsetup open /dev/sdb sdb_crypt
mkfs.ext4 /dev/mapper/sdb_crypt
mount /dev/mapper/sdb_crypt /srv

# Thêm vào /etc/crypttab và /etc/fstab để tự mount khi khởi động
```

Với môi trường cloud, dùng encrypted volume của nhà cung cấp:
- AWS: EBS với KMS encryption
- GCP: Persistent Disk với CMEK
- Azure: Azure Disk Encryption

---

## Giám sát và log

```bash
# Xem log real-time
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f

# Xem log theo service
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f api
docker compose --env-file .env.prod -f docker-compose.prod.yml logs -f worker

# Dung lượng volumes
docker system df -v
```

---

## Khắc phục sự cố thường gặp

### Gói T41/T44 · CV cần kiểm tra và Google Calendar

VERIFIED: dùng migration additive mới 0015/0016; không sửa 0001–0014. Chạy lệnh
migrate chuẩn trước khi khởi động API/worker mới, build lại web và image n8n.
Không downgrade schema để rollback ứng dụng; giữ schema và tắt tích hợp khi
cần. Hướng dẫn OAuth, lịch riêng, service token và publish W3 ở
[automation/n8n/README.md](../automation/n8n/README.md#w3--google-calendar-t41).
Chi tiết hợp đồng và xóa dữ liệu ở [spec 10](specs/10-cv-review-calendar.md).
Google thật NOT TESTED trong lượt phát triển; cần kết nối tài khoản được duyệt
và đặt một lịch giả trước khi dùng cho lịch thật. Nút Gửi thử chỉ kiểm HMAC/ACK.

| Vấn đề | Kiểm tra | Giải pháp |
|---|---|---|
| API không khởi động | `logs api` | Kiểm tra `DATABASE_URL`, `SECRET_KEY` trong `.env.prod` |
| Worker không nhận job | `logs worker` | Kiểm tra `REDIS_URL`; thử restart worker |
| Email không gửi được | `logs api` tìm `SMTP` | Kiểm tra SMTP credentials và port |
| Tesseract lỗi | `logs worker` tìm `OCR` | Đảm bảo image đã cài `tesseract-ocr-vie` |
| Caddy không cấp TLS | `logs caddy` | Kiểm tra DNS đã trỏ đúng domain; port 80/443 mở |
| Hết dung lượng | `df -h` | Dọn Docker: `docker system prune`; xoá backup cũ |
