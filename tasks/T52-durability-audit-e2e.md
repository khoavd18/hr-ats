# T52 — Gia cố bền vững token Zalo, đóng 2 mục tồn đọng bảo mật/riêng tư, kiểm toán dependency, nâng CI Node 24 và E2E T43/T51

## Mục tiêu
1. **Đóng 2 mục tồn đọng mức riêng tư từ review T42/T43/T50/T51 (`tasks/reviews/review-t42-t43-t50-t51.md` §4):**
   - `cv_bank.merge()` giữ lại bằng chứng đồng ý (`consent_at`, `consent_note`) mới hơn khi gộp hai hồ sơ trùng.
   - `prune_erased_contacts()` giữ marker HMAC cho tới khi không còn CV `failed` chưa gắn ứng viên (`storage_key IS NOT NULL`) nhận trước mốc xoá chờ HR kiểm tra; bổ sung `sweep_abandoned_failed_files()` trong `enforce_retention()` để tự xoá CV lỗi bị bỏ quên quá 30 ngày (`UNLINKED_FAILED_RETENTION_DAYS = 30`).
2. **Bền vững token & phục hồi tin nhắn Zalo ZNS (#119):**
   - Migration `0026_integration_secrets` thêm bảng `integration_secrets` và `DbSecretStore` trong `app/zalo/client.py` lưu niêm phong Encrypt-then-MAC refresh token xoay vòng của Zalo OA trong PostgreSQL song song cache Redis; băm key theo `(app_id, env_refresh)` để nạp lại `.env` tự ghi đè token cũ.
   - Celery Beat `recover_stuck_zalo_messages` chạy mỗi 300 giây tự chuyển bản ghi `ZaloMessage` kẹt `status='sending'` quá lease 5 phút sang `failed` (`ZALO_WORKER_TIMEOUT`).
3. **Kiểm toán chuỗi cung ứng, nâng CI Actions Node 24 & đồng bộ tài liệu vận hành:**
   - Chạy `pip-audit` (backend) và `npm audit` (frontend) xác nhận trạng thái lỗ hổng dependency.
   - Nâng `.github/workflows/ci.yml` sang các bản GitHub Actions chạy Node 24 (`actions/checkout@v7.0.1`, `actions/setup-node@v7.2.0`, `astral-sh/setup-uv@v10.4.2`).
   - Đồng bộ `docs/go-live-checklist.md` (head `0026_integration_secrets`, 11 mục `preflight`, bổ sung nghiệm thu T42/T43/T50/T51), `docs/specs/13-email-oauth2-zalo.md` và `docs/specs/open-questions.md` (#119, #127).
4. **Kiểm thử E2E Playwright thật cho T43 & T51:**
   - Thêm `src/frontend/e2e/t43-t51-integrations.spec.ts` chạy trên Chromium thật + `next start` + FastAPI + PostgreSQL/Redis local (không gọi API Zalo/n8n thật, không dữ liệu thật).

## Tiêu chí hoàn tất (DoD)
- Migration `0001..0026` upgrade/downgrade/upgrade sạch và khớp model ORM (`test_database.py`).
- `ruff check`, `ruff format --check`, `mypy app`, bộ test mới & hồi quy backend đạt.
- `pip-audit` và `npm audit` trả kết quả sạch (0 lỗ hổng) hoặc ghi nhận rõ nếu có bản vá.
- `eslint --max-warnings=0`, `prettier --check`, `typecheck`, Vitest, `next build` và Playwright E2E `t43-t51-integrations.spec.ts` đạt trên trình duyệt thật (0 lỗi console/pageerror, 0 tràn ngang).
- Giữ mặc định `INTEGRATION_CV_INTAKE_ENABLED=false` và `ZALO_ZNS_ENABLED=false`.
