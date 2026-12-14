# Tiến độ

| ID | Trạng thái | Ngày | Ghi chú |
|---|---|---|---|
| T01 | done | 2026-11-08 | Ba tiêu chí nghiệm thu đạt. MinIO (profile `s3`, tuỳ chọn) hoãn lại vì image không tải được; dùng `STORAGE_BACKEND=local`. Xem câu hỏi #8. |
| T02 | done | 2026-11-08 | Review lần 2: APPROVE WITH NITS, 76 test pass trên Postgres/Redis thật (tasks/reviews/T02.md). Nhắc việc N1→T05, N2→T14, N3→T26. |
| T03 | done | 2026-11-08 | VERIFIED: khung frontend Next.js 15, sáu trang tiếng Việt, API client và bộ component; 39 test pass, lint/typecheck/build sạch, smoke Chromium 1280px đạt. Chờ review và merge. |
| T04 | done | 2026-11-08 | VERIFIED: auth cookie JWT/CSRF, Argon2id, khoá đăng nhập, CLI admin và quản lý người dùng; 152 test backend, 47 test frontend, 2 E2E pass. Chờ Review T04 và merge. |
| T05 | done | 2026-11-08 | VERIFIED: 10 bảng lõi, migration/rollback, full-text không dấu, HNSW cosine, schema đọc, quyền DB owner/member, activity và che PII. 225 test backend pass; Ruff/mypy sạch. Chờ Review T05 và merge. |
| T06 | done | 2026-11-08 | VERIFIED: bộ sinh offline theo seed, 60 CV giả/60 nhãn, 5 Job/300 nhãn phù hợp, 6 nghề/6 bố cục; 9,76 MB. Backend 248 test pass, Ruff/mypy sạch; 22 test dữ liệu pass trên Linux, byte khớp Windows. Chờ Review T06 và merge. |
| T07 | done | 2026-11-08 | VERIFIED: storage local/S3, upload theo lô/chống trùng, quyền đọc/download/audit, ba queue Celery và worker tạm. 298 test backend pass (50 test T07), Ruff/mypy sạch; chờ Review T07, CI và merge. |
| T08 | done | 2026-11-08 | VERIFIED: review APPROVE; Fix round 1 sửa mypy Linux ở nhánh CREATE_NO_WINDOW bằng sys.platform. CI commit 7308023 xanh cả backend/frontend (run 42472261837), 419 test backend pass/0 skip gồm OCR thật; Ruff/mypy/migration sạch. Chờ merge. |
| T09 | done | 2026-11-08 | VERIFIED: bốn adapter JSON, schema parse/score, bốn prompt v1 tiếng Việt và CLI smoke; 136 test T09 pass, backend 543 pass/12 skip OCR Windows, Linux offline 257 pass/0 skip gồm OCR thật; Ruff/mypy/migration sạch. Chờ Review T09, CI và merge. |
| T10 | done | 2026-11-08 | VERIFIED: parse ba phần song song, dedupe email/SĐT/cosine và worker nguyên tử/idempotent; 586 test backend pass/12 skip OCR Windows, Linux offline 134 pass/0 skip gồm OCR thật; Ruff/mypy/migration sạch. Chờ Review T10, CI và merge. |
| T11 | done | 2026-11-08 | VERIFIED: ẩn danh trên 50 CV giả, fake/local embedding, hook pipeline/Job và CLI reembed nguyên tử; 691 test backend pass/12 skip OCR Windows, Linux offline 212 + 4 pass/0 skip; Ruff/mypy/migration sạch. Chờ Review T11, CI và merge. |
| T12 | done | 2026-11-08 | VERIFIED: chấm tiêu chí/bằng chứng, điểm tất định, worker và ba API có quyền/CSRF; 774 test backend pass/12 skip OCR Windows, Linux offline 242 pass/0 skip. Bộ mẫu 250/250 cặp đã chấm, 50/60 CV khớp cả 5 Job (83,3%); Ruff/mypy/migration sạch. Chờ Review T12, CI và merge. |
| T13 | done | 2026-11-08 | VERIFIED: API đơn vị/Job/members, quyền DB, validation, embedding và UI tiếng Việt; 819 backend pass/12 skip OCR cũ, 59 Vitest và 2 E2E pass, smoke T13 API thật 1280px đạt; lint/typecheck/migration/build sạch. Chờ Review T13, CI và merge. |
| T14 | done | 2026-11-08 | VERIFIED: API xếp hạng/thống kê đúng quyền, upload nhiều file/polling 3 giây và UI chi tiết Job tiếng Việt. 841 backend pass/12 skip OCR cũ, 69 Vitest và 3 E2E pass; lint/typecheck/migration/build sạch. Chờ Review T14, CI và merge. |
| T15 | done | 2026-11-08 | VERIFIED: API hồ sơ/audit, phản hồi AI upsert theo user, ghi chú và sửa ứng viên; drawer PDF/DOCX, tiêu chí/cờ Việt và lịch sử. 866 backend pass/12 skip OCR cũ, 77 Vitest và 4 E2E pass; lint/typecheck/migration/build sạch. Chờ Review T15, CI và merge. |
| T16 | done | 2026-11-08 | VERIFIED: kho CV tìm không dấu/theo nghĩa và bộ lọc, top-50 gợi ý theo Job, chọn nhiều tạo/chấm hồ sơ, gộp nguyên tử có xác nhận/giữ lịch sử. 893 backend pass/12 skip OCR cũ, 85 Vitest và 5 E2E pass; lint/typecheck/migration/build sạch. Chờ Review T16, CI và merge. |
| T17 | done | 2026-11-09 | VERIFIED: Fix round 1 sửa F1–F3; giữ cách escape an toàn của F4 theo review. Test export/migration PostgreSQL 8 pass, frontend 86 pass; lint/typecheck sạch. Xem nhật ký fix và tasks/reviews/T17.md. |
| T18 | done | 2026-11-09 | VERIFIED: seed dev idempotent chạy pipeline thật/FakeLLM, README Demo nhanh, M1 smoke với Celery/Redis thật và 6 E2E pass. Backend 908 pass/12 skip OCR sẵn có, frontend 86 pass; lint/typecheck/build sạch. M1 hoàn thành về chức năng; chờ review, CI và merge. |
| T19 | done | 2026-11-09 | VERIFIED: service move/undo nguyên tử, API pipeline tám cột và nhãn config; đủ 64 cặp stage, biên 24 giờ và quyền undo. Backend 1023 pass/12 skip OCR sẵn có, nhóm pipeline/core_data/system 184 pass; Ruff/mypy/migration sạch. Chờ Review T19, CI và merge. |
| T20 | done | 2026-11-09 | VERIFIED: Kanban dnd-kit chuột/bàn phím, cập nhật lạc quan/rollback, lý do từ chối, toast undo, drawer và email slot. Frontend 101 test và 7 E2E pass; lint/typecheck/build sạch. Chờ Review T20, CI và merge; sandbox chặn ghi .git nên thay đổi còn trong working tree. |
| T21 | done | 2026-11-09 | VERIFIED: Fix round 1 sửa F1, kiểm feedback theo interview ID thay vì vị trí theo UUID. Test F1 10/10 pass; toàn bộ backend 1052 pass/12 skip OCR cũ; Ruff/mypy sạch. Xem tasks/reviews/T21.md và nhật ký; chờ review lại, CI và merge. |
| T22 | done | 2026-11-09 | VERIFIED: Fix round 1 sửa race focus/caret khi chèn biến gây lỗi CI; regression tái hiện fail trước sửa, pass sau sửa. Review APPROVE WITH NITS; F1/F2 giữ nguyên có giải thích. Frontend 116 pass, T22 E2E 1 pass; lint/typecheck/build sạch. CI gốc backend xanh; chờ runner commit/push để kiểm CI bản sửa và merge vì sandbox chặn .git/index.lock. |
| T23 | done | 2026-11-09 | VERIFIED: nháp theo stage, xác nhận/huỷ/gửi lại, worker SMTP + ICS/retry/hạn mức toàn hệ thống và mục Email trong drawer; tiêu chí đạt với SMTP giả/Mailpit thật. Backend 1142 pass/12 skip OCR cũ, frontend 122 pass, 10 E2E pass; lint/typecheck/build/migration sạch. Chờ Review T23, CI và merge. |
| T24 | done | 2026-11-09 | VERIFIED: nhận CV qua IMAP giả/TLS, chống trùng, gắn Job, receipt tự động riêng cv_received, trạng thái hộp mail và mã Job. T24 24 pass; toàn backend 1160 pass/12 skip OCR cũ, frontend 127 pass, 11 E2E pass (2 workers); lint/typecheck/build/migration sạch. Chờ Review T24, CI và merge; sandbox chặn ghi .git. |
| T25 | done | 2026-11-09 | VERIFIED: model/migration/API task, hai quy tắc chống trùng, email nhắc 8:00 giờ Việt Nam, Việc của tôi và Tổng quan. Backend 1202 pass/12 skip OCR cũ, frontend 134 pass, 12 E2E pass; lint/typecheck/build/migration sạch. Chờ Review T25, CI và merge; sandbox chặn ghi .git. |
| T26 | done | 2026-11-09 | VERIFIED: 13 KPI draft, 5 endpoint và Excel, SQL nhóm theo recruiter/quyền Job, fixture tính tay/biên ngày Việt Nam. Backend 1257 pass/12 skip OCR cũ; bộ T26/config cuối 76 pass; Ruff/mypy/migration sạch. Chờ Review T26, CI và merge; sandbox chặn ghi .git. |
| T27 | done | 2026-11-09 | VERIFIED: báo cáo tiếng Việt, bộ lọc theo quyền, KPI/phễu/CV theo ngày/đồng thuận AI, bảng sắp xếp và Excel. Frontend 148 pass, API T26 61 pass; T27 E2E pass, hồi quy 12/13 rồi ca Kanban cũ pass khi chạy riêng. Lint/typecheck/build sạch; chờ review, CI và merge. Sandbox chặn ghi .git. |
| T28 | done | 2026-11-09 | VERIFIED: email báo cáo ngày/tuần đúng giờ Việt Nam, KPI T26 và so sánh tuần/top Job, chỉ lead/admin active, chống trùng/kiểm quyền trước SMTP; CLI dry-run HTML. Backend 1296 pass/12 skip OCR cũ, T28/Beat 36 pass; Ruff/mypy/migration sạch. Chờ Review T28, CI và merge; sandbox chặn ghi .git. |
| T29 | done | 2026-11-10 | VERIFIED: merged sau Fix round 4 (F1 CV trong hàng đợi trước lúc xoá không tạo lại người đã xoá, marker HMAC erased_contacts + migration 0010; F2 khoá lại actor FOR NO KEY UPDATE, hết deadlock 40P01). Backend 1352 pass (1 test byte .docx chỉ lệch ở môi trường cloud, cũng lệch trên main; CI pass); ruff/format/mypy/alembic sạch; CI backend+frontend xanh. Pháp chế cần xác nhận marker HMAC ngắn hạn (câu hỏi #110). |
| T30 | done | 2026-11-10 | VERIFIED: merged sau Fix round 1 (F1 URL API tương đối/CSP, F2 tách dữ liệu E2E). Giới hạn login/upload bằng Redis, chặn kích thước upload, header bảo mật web/API, ma trận quyền, kiểm log không PII, Pillow 13. Backend 2002 pass, frontend 172 pass, CI xanh. Xem tasks/reviews/T30.md và docs/security/review-2026-11-10.md. |
| T31 | done | 2026-11-10 | VERIFIED: eval harness offline với FakeLLM + 60 CV tổng hợp. Parse eval (name/title/location/yoe exact-match, skills F1), score eval (precision@10, Cohen's kappa, confusion matrix), bias check (6 nhóm tên × 3 fictitious names, cảnh báo delta > 5 điểm). 12/12 test pass (189s). Ruff/mypy sạch. Merged vào main. Xem tasks/reviews/T31.md. |
| T32 | done | 2026-11-10 | VERIFIED: Dockerfiles backend (Python 3.12-slim + Tesseract vie+eng, non-root app:1000) và frontend (Node 22-alpine + standalone Next.js, non-root nextjs:1001); docker-compose.prod.yml (db, redis, api, worker, beat, web, caddy); caddy/Caddyfile auto-TLS Let's Encrypt + security headers; scripts/backup/ (pg_dump+gzip 14 bản + restore an toàn); .env.prod.example; docs/deploy.md (9 bước + backup/restore/update/LUKS); docs/huong-dan-su-dung.md tiếng Việt 11 mục. Merged vào main. Xem tasks/reviews/T32.md. |
| T33 | done | 2026-11-19 | VERIFIED: đã review, CI xanh và merge. Toàn bộ Playwright 16/16 qua ba lượt sau review (58,0 s, 67,1 s, 57,9 s). Đã sửa deadlock tải CV/hoàn tác. Xem tasks/reviews/T33.md. |
| T34 | done | 2026-11-20 | VERIFIED: Celery/Redis → PostgreSQL → n8n local → Telegram với dữ liệu giả. Review độc lập, CI backend 2029 ca đạt và frontend xanh. Đã merge vào main. |
| T35 | done | 2026-11-25 | VERIFIED: migration, HMAC, retry, khóa worker, chống trùng và payload tối thiểu. 49 test tập trung đạt, Ruff và mypy sạch. Đã merge PR #3. |
| T36 | done | 2026-11-25 | VERIFIED: Bearer tách khỏi session, token băm/hết hạn/thu hồi, rate limit và audit. Tạo việc và báo cáo tổng hợp đã kiểm. Scope CV trả 403 tới khi T42 được duyệt. 46 test tích hợp và schema đạt. Đã merge PR #3. |
| T37 | done | 2026-11-25 | VERIFIED: profile automation chạy n8n và PostgreSQL riêng, Caddy trả 403 ngoài mạng quản trị, chuyển POST webhook tới n8n và khôi phục đủ 178 bảng. Đã merge PR #3. |
| T38 | done | 2026-11-25 | VERIFIED: Cài đặt → Tích hợp, API admin, nhật ký tối thiểu và E2E thật qua receiver giả. Ruff, mypy, lint và typecheck đạt. Đã merge PR #3. |
| T39 | done | 2026-11-25 | VERIFIED: W1 chấm hồ sơ, W2 stage/lịch, W5 việc quá hạn. 75 test backend đạt, 3 workflow import được và chạy trên n8n cô lập với Telegram giả, kiểm chữ ký sai, hết hạn và replay. Đã merge PR #3. |
| T40 | done | 2026-11-25 | VERIFIED: W4 báo cáo Telegram, một snapshot tổng hợp mỗi ngày Việt Nam. Workflow thứ tư đã import và kiểm chữ ký, ACK, replay với Telegram giả. Đã merge PR #3. |
| T41 | done | 2026-12-11 | VERIFIED: W3 Google Calendar một chiều, revision/ETag, callback có scope/quyền Job, đổi giờ/hủy/thử lại và xử lý freeze hồ sơ. 16 API lịch, 10 Node và toàn bộ 19 E2E đạt; đã merge PR #4 (`e275e35`, CI #48723428924 xanh). Google thật NOT TESTED; xem `docs/go-live-checklist.md`. |
| T42 | done | 2026-12-11 | VERIFIED: W6 nhận CV từ form ngoài, **tắt mặc định** (`INTEGRATION_CV_INTAKE_ENABLED=false`, trả `403` — **không bật production trước khi pháp chế duyệt**), migration `0024_cv_form_consent`, bắt buộc `consent_accepted`/`consent_at`/`consent_version`/`consent_note`, chống trùng HMAC `Idempotency-Key` + SHA-256 (`409 DUPLICATE_CV` khi khác nguồn/Job), chặn tự gộp danh tính `CandidateSource.form` (`CV_IDENTITY_REVIEW_REQUIRED`), xoá sạch cột `intake_*` khi purge T29, template n8n W6 (`cv-form-intake.json` + custom node). Đã vá theo `tasks/reviews/review-t42-t43-t50-t51.md` và merge PR #7 (`2132868`, CI #48804451682 xanh). Form live NOT TESTED. |
| T43 | done | 2026-12-11 | VERIFIED: W7 đăng tin tuyển dụng thủ công (tắt mặc định), bảng `job_publications` (`0023_job_publications`), scope `jobs:publish`, outbox `job.publication_changed` không PII, receipt kiểm tra `delivery_id`/`revision`/URL HTTPS công khai (chống parser differential & IPv4 ngụy trang), n8n W7 (`job-publishing.json` + custom node qua `this.helpers.httpRequest`) và thẻ tải lười `JobPublicationsCard` có `ConfirmDialog` cho `admin`/`lead`. Đã vá theo `tasks/reviews/review-t42-t43-t50-t51.md` và merge PR #7 (`2132868`, CI #48804451682 xanh). Kênh ngoài live NOT TESTED. |
| T44 | done | 2026-12-11 | VERIFIED: hàng đợi lỗi CV, xem/sửa văn bản, xác nhận đúng target, worker kiểm lại quyền/danh tính/PII và marker xóa. 17 API CV review, 182 Vitest và toàn bộ 19 E2E đạt với dữ liệu giả. Đã merge PR #4 (`e275e35`, CI #48723428924 xanh). |
| T45 | done | 2026-12-11 | VERIFIED: quản lý xem/sửa/duyệt báo cáo trước email/Telegram, phục hồi queued, migration 0017, giữ KPI draft. Đã merge PR #4 (`e275e35`, CI #48723428924 xanh: backend 2759 pass/0 skip, frontend 213 pass, n8n 18 pass). |
| T46 | done | 2026-12-11 | VERIFIED: tài khoản đa thiết bị (`user_sessions`, tối đa 10 phiên), xoay/chống phát lại refresh token, quên/đặt lại mật khẩu qua email (niêm phong Encrypt-then-MAC tạm trong Redis + `GETDEL`, link fragment `#token=`, cooldown 60s/tài khoản, trần giờ SMTP, chống dò email), admin đặt lại mật khẩu có audit và trang `/account`, `/forgot-password`, `/reset-password`. Migration `0018_sessions_password_reset`; đã vá theo `tasks/reviews/review-a-t49.md` và merge PR #4 (`e275e35`). |
| T47 | done | 2026-12-11 | VERIFIED: bảng metadata `llm_usage_events` (migration `0019_llm_usage_events`), `capture_llm_usage` ở `parse_cv`/`score_cv`/`report_narrative` (đo attempt HTTP cuối, loại retry khỏi tổng kết lỗi/độ trễ), API admin `GET /settings/operations?days=1..90` (`authorize("operations.view")`, chi phí ước tính chỉ tính khi cấu hình đơn giá USD và bỏ `fake`/`ollama`) và tab Giám sát hệ thống trong `/settings`. Đã vá theo `tasks/reviews/review-a-t49.md` và merge PR #4 (`e275e35`). |
| T48 | done | 2026-12-11 | VERIFIED: phiếu đánh giá phỏng vấn theo từng người (`interview_scorecards`, thang 1–5, khuyến nghị 5 mức, upsert nguyên tử trả `.returning(...)` trước commit, xoá tự do khi purge T29), mã lý do từ chối chuẩn hoá (`applications.rejected_reason_code` backfill từ `rejected_reason`, migration `0020_scorecards_rejections`), báo cáo nháp `GET /reports/rejections` và thẻ tải lười (ẩn form khi đang tải/lỗi, có cờ `dirty`). Đã merge PR #4 (`e275e35`). |
| T49 | done | 2026-12-11 | VERIFIED: nhận diện kênh email tuyển dụng VN theo tên miền/subdomain trên `raw_sender` gốc (`inbound_emails.channel`, migration `0021_inbound_channel`), làm sạch NFC tiền tố forward/thẻ sàn khi khớp tiêu đề Job, chặn auto-receipt `cv_received` và lọc SQL `noreply` ở `recover_intake()`, báo cáo nháp toàn hộp thư `GET /reports/sources?from=&to=` (chỉ `admin`/`lead`) kèm thẻ tải lười `InboundSourcesCard`, và ẩn danh CV VN mở rộng (chống ReDoS possessive, chặn fail-closed `MST`/`BHXH`/`CMND`/`BHYT` 15 ký tự, xử lý icon/tiêu đề đảo/`Người tham chiếu` nhiều dòng). Đã merge PR #4 (`e275e35`). |
| T50 | done | 2026-12-11 | VERIFIED: Gmail / Microsoft 365 OAuth2 (`XOAUTH2`) cho SMTP và IMAP, mặc định giữ `password`. Tổng quát hoá Encrypt-then-MAC `seal_scoped_secret`/`open_scoped_secret` (framing `v2:`, giữ `v1:` cho `pwreset`, cache Redis niêm phong domain `hr-ats:email-oauth`), endpoint ghim cứng không redirect & đọc streaming giới hạn byte, chặn trộn provider và SMTP `XOAUTH2` không TLS, regex chặt cho `EMAIL_OAUTH_TENANT_ID`, sửa continuation & retry `force_refresh=True` và preflight `_check_email_oauth`. Đã merge PR #7 (`2132868`, CI #48804451682 xanh). OAuth2/SMTP/IMAP live NOT TESTED. |
| T51 | done | 2026-12-11 | VERIFIED: Zalo OA nội bộ HR qua n8n (`zalo-oa-notify.json` + custom node qua `this.helpers.httpRequest` dùng lại sự kiện HMAC không PII) và Zalo ZNS gửi ứng viên **tắt mặc định** (`ZALO_ZNS_ENABLED=false` — **không bật production trước khi pháp chế duyệt**), migration `0025_zalo_zns_messages` (gồm `ck_zalo_messages_confirmed` và `ix_zalo_messages_rate_window`), bắt buộc `candidate.consent_at`, ràng buộc `to_phone` khớp hồ sơ (`PHONE_MISMATCH`), allowlist `param_keys`, luôn tạo nháp + xem trước + `ConfirmDialog`, worker 2 pha queue `email` chỉ nhận IDs, retry token `-124`, niêm phong token xoay vòng trong Redis, xoá sạch PII gồm `tracking_id` khi purge T29 và huỷ tin `queued` khi freeze. Đã merge PR #7 (`2132868`, CI #48804451682 xanh). API Zalo live NOT TESTED. |
| T52 | done | 2026-12-12 | VERIFIED: migration `0026_integration_secrets` (`DbSecretStore` niêm phong Encrypt-then-MAC refresh token xoay vòng Zalo OA trong PostgreSQL song song Redis, băm theo `(app_id, env_refresh)`), Celery Beat `recover_stuck_zalo_messages` mỗi 300s (lease 5 phút → `ZALO_WORKER_TIMEOUT`), đóng 2 mục riêng tư (`cv_bank.merge()` giữ `consent_at`/`consent_note` mới hơn; `prune_erased_contacts()` giữ marker cho CV `failed` chờ kiểm tra + `sweep_abandoned_failed_files()` dọn sau 30 ngày), kiểm toán `pip-audit` (0 lỗ hổng) & `npm audit` (0 lỗ hổng), nâng CI Actions Node 24 (`checkout@v7.0.1`, `setup-node@v7.2.0`, `setup-uv@v10.4.2`), đồng bộ `docs/go-live-checklist.md` (head `0026_integration_secrets`, 11 mục `preflight`) và thêm Playwright E2E thật `e2e/t43-t51-integrations.spec.ts` (2/2 pass trên Chromium). Đã merge PR #8 (CI Linux #48931357199 xanh 4/4: backend 2.917 pass / 0 skip, frontend 220 pass + 30/30 n8n + `next build`). API live NOT TESTED. |
| T53 | done | 2026-12-13 | VERIFIED: Nhân bản Job (`POST /jobs/{id}/clone` tạo nháp giữ thành viên active + embedding mới + audit `job.cloned`), chuyển bước hàng loạt & hoàn tác hàng loạt (`POST /jobs/{id}/applications/bulk-move` & `bulk-undo`, tối đa 50 hồ sơ, cô lập lỗi từng hồ sơ theo transaction ngắn chống deadlock, bắt buộc 1/6 lý do từ chối T20/T48, không tự gửi email), lọc `?source=` trên bảng ứng viên & export Job, xuất Excel tổng hợp bản nháp cho lý do từ chối (`GET /reports/rejections/export.xlsx`) & nguồn email sàn VN (`GET /reports/sources/export.xlsx`), UI tiếng Việt (`BulkStageBar`, `JobDetail` giữ 6 cột, `JobsList`, `RejectionReasonsCard`, `InboundSourcesCard`) và Playwright E2E `e2e/t53-hr-productivity.spec.ts`. Đã merge PR #9 (`ed280d9`, CI Linux #48979774762 xanh 4/4: backend 2.975 pass / 0 skip gồm 1.144 permission matrix & Tesseract OCR, frontend 223 pass + 30/30 n8n + `next build` 17/17). Playwright E2E cục bộ chưa chạy do Docker Desktop đang tắt. |
| T54 | done | 2026-12-13 | VERIFIED: tách cấu hình OAuth2 riêng cho SMTP (`SMTP_OAUTH_*`) và IMAP (`IMAP_OAUTH_*`, `#118`) tương thích ngược `EMAIL_OAUTH_*`, hỗ trợ trộn Google SMTP + Microsoft 365 IMAP với scope tối thiểu từng kênh & tách khóa cache Redis; bổ sung API & thẻ UI admin kiểm tra kết nối trực tiếp không phá hủy (`POST /settings/operations/connections/{target}/test`, `smtp`/`imap`/`zalo`, chỉ `NOOP` / `select(readonly=True)` / lấy token OA, không nhận host người dùng, chỉ trả mã ASCII cố định, giới hạn 10 lượt/phút/admin, audit không bí mật). Đã merge PR #10 (`bf63c3b`, CI Linux #49065186061 xanh 4/4: backend 2.988 pass / 0 skip gồm `test_t54_connection_diagnostics.py`, permission matrix 118/118 endpoint & Tesseract OCR, frontend 224 pass + 30/30 n8n + `next build` 17/17). Kết nối live SMTP/IMAP/Zalo NOT TESTED. |
| T55 | done | 2026-12-13 | VERIFIED: hợp đồng `GoldenEvalCase` + CLI quản trị xuất tập phản hồi HR đã ẩn danh (`app/scripts/export_golden_dataset.py`, bắt buộc `consent_at`, chỉ lấy nhãn `AiFeedback` đồng thuận, chạy lại `prepare_cv_for_ai` fail-closed + chặn danh tính tồn dư + lọc liên hệ trong JD + mã hoá HMAC `case_*`/`job_*`, tự tách xác định `eval`/`holdout` vào `src/ai/var/golden/` ngoài Git); nâng cấp `run_parse_eval`/`run_score_eval`/`run_bias_check` truyền đúng `--prompt-version` & hỗ trợ `--data golden:<jsonl>`; thêm `hr_ats_ai.eval.run_compare_eval` so sánh đa mô hình (`fake`/`openai`/`anthropic`/`ollama` hỗ trợ tag `:`, `--pricing`, `--repeats 1..5` mean ± std, P95 latency, USD/CV, bảng thắng/thua theo cặp và cổng hồi quy tuỳ chọn `--baseline`/`--max-kappa-drop`, giữ ngưỡng chấp nhận `UNKNOWN`). Đã merge PR #11 (`326493c`, CI Linux #49091145119 xanh 4/4: backend 2.993 pass / 0 skip gồm `test_t55_golden_export.py` trên PostgreSQL thật, `test_t55_eval_compare.py`, `test_eval_harness.py` & Tesseract OCR, frontend 224 pass + 30/30 n8n + `next build`). Benchmark trên model thương mại / Ollama live NOT TESTED. |
| T56 | done | 2026-12-13 | VERIFIED: mở rộng `GET /api/v1/interviews` tương thích ngược 100% (không thêm migration DB, trả `candidate_name`, `job_id`, `job_title`, `owner_id`, `owner_name`, `scorecard_count`, `calendar_meeting_url`, `has_conflict`, `conflict_count`, thêm lọc `?job_id=`, `?result=`, `?q=` escape wildcard, phát hiện trùng giờ `[start, end)` giữa các lịch `pending` thuộc phạm vi RBAC mà không lộ email/SĐT ứng viên); xây dựng trang tiếng Việt **Lịch phỏng vấn** (`/interviews`, `InterviewsHub`) gắn vào `AppShell` và `Overview` với bộ lọc nhanh giờ VN, cảnh báo **Trùng giờ**, tải `.ics`, link họp an toàn, mở nhanh drawer hồ sơ và chấm trực tiếp `InterviewScorecard`. Đã merge PR #12 (`0de9710`, CI Linux #49106282821 xanh 4/4: backend 2.996 pass / 0 skip gồm `test_t56_interviews_hub.py` trên PostgreSQL thật, `test_t56_interview_conflicts.py`, permission matrix 118/118 endpoint & Tesseract OCR, frontend 226 pass trên 31 tệp + 30/30 n8n + `next build` 18/18 trang). Playwright E2E cục bộ chưa chạy do Docker tắt. |
| T57 | done | 2026-12-13 | VERIFIED: soạn & gửi email hàng loạt có xem trước từng người nhận và xác nhận 2 bước (không thêm migration DB, khớp 120/120 OpenAPI permission matrix): thêm `POST /api/v1/jobs/{job_id}/emails/bulk-preview` (1–50 hồ sơ, kiểm `validate_template` 10 biến phẳng, tách `ready`/`skipped`, chống IDOR cross-job, không ghi DB/không gửi thư) và `POST /api/v1/jobs/{job_id}/emails/bulk-send` (bắt buộc `confirmed: true`, cô lập transaction ngắn từng hồ sơ, commit trước khi xếp hàng Celery dùng chung giới hạn 200/giờ & retry T23, audit `email.bulk_confirmed` chỉ metadata); thêm `BulkEmailDialog` gắn trong `BulkStageBar` (buộc xem trước lại khi sửa nội dung, xem từng người nhận trong iframe sandbox `EmailHtml`, bắt buộc `ConfirmDialog` và chỉ gửi danh sách `ready`). Đã merge PR #13 (`27d79a1`, CI Linux #49111827308 xanh 4/4: backend 3.018 pass / 0 skip gồm `test_t57_bulk_email.py` trên PostgreSQL thật, `test_t57_bulk_email_schema.py`, ma trận quyền 120/120 endpoint & Tesseract OCR, frontend 227 pass trên 32 tệp + 30/30 n8n + `next build` 18/18 trang). SMTP live và Playwright E2E cục bộ NOT TESTED. |
| T58 | done | 2026-12-13 | VERIFIED: báo cáo hiệu suất theo Đơn vị tuyển / Khách hàng (`GET /api/v1/reports/hiring-units` & `GET /api/v1/reports/hiring-units/export.xlsx`, không thêm migration DB, giữ KPI nháp T26, khớp 122/122 OpenAPI permission matrix, chống lộ tên đơn vị ngoài phạm vi `recruiter`, không trả `contact_name`/`contact_email`, xuất Excel chống chèn công thức OOXML `data_type="s"`); gắn thẻ tải lười `HiringUnitsReportCard` vào `/reports` và Việt hoá đầy đủ 45/45 mã `AuditLog` (T04–T57) trong `src/frontend/src/lib/audit-actions.ts` & `PrivacySettings`. Đã merge PR #14 (`06d9b37`, CI Linux #49122369696 xanh 4/4: backend 3.046 pass / 0 skip gồm `test_t58_hiring_unit_reports.py` trên PostgreSQL thật, ma trận quyền 122/122 endpoint & Tesseract OCR, frontend 229 pass trên 33 tệp + 30/30 n8n + `next build` 18/18 trang). Playwright E2E cục bộ NOT TESTED (Docker Desktop đang tắt). |
| T59 | done | 2026-12-14 | VERIFIED: Trung tâm Nhận việc & Bảo hành (`/placements`, `GET /api/v1/placements` & `GET /api/v1/placements/export.xlsx`, không thêm migration DB, head giữ `0026_integration_secrets`, khớp **124/124** OpenAPI permission matrix): tổng hợp 1 truy vấn SQL (số hồ sơ, đang bảo hành, hoàn tất, nghỉ trong bảo hành, sắp hết hạn ≤ 14 ngày theo giờ VN, tổng phí & số có/chưa có phí), ghép lương offer theo lô (không N+1), lọc đa chiều (`mine`/`status`/`guarantee_state`/`job_id`/`hiring_unit_id`/`from`/`to`/`q` escape wildcard), giữ chặt RBAC Job, không trả email/SĐT ứng viên hay email đơn vị; xuất `.xlsx` chống chèn công thức OOXML `data_type="s"` & ghi `AuditLog` (`candidate.export`, chỉ metadata); UI `PlacementsHub` gắn vào `AppShell` kèm thao tác **Hoàn tất bảo hành** có `ConfirmDialog` và drawer `CandidateProfile`. Đã merge PR #15 (`b54e5cb`, CI Linux #49128739994 xanh 4/4: backend 3.075 pass / 0 skip gồm `test_t59_placement_guarantee.py`, `test_t59_placements_hub.py` trên PostgreSQL thật, ma trận quyền 124/124 endpoint & Tesseract OCR, frontend 230 pass trên 34 tệp + 30/30 n8n + `next build` 19/19 trang). Playwright E2E cục bộ NOT TESTED (Docker Desktop đang tắt). |
| T60 | done | 2026-12-14 | VERIFIED: Dòng thời gian hoạt động tuyển dụng (`GET /api/v1/activities` & `/activities`, không thêm migration DB, head giữ `0026_integration_secrets`, khớp **125/125** OpenAPI permission matrix): lọc `job_id`/`application_id`/`actor_id`/`type`/`from`/`to` (nửa mở giờ VN)/`mine`, trả `{items, total, type_counts}` (1 query `GROUP BY`, không N+1), giữ chặt RBAC Job (`recruiter` chỉ xem Job có quyền hoặc hoạt động không gắn Job của mình; `job_id`/`application_id` ngoài quyền trả 403), loại hồ sơ/ứng viên xoá/gộp/purge/hết hạn, chỉ trả `meta` theo allowlist (không trả `payload` thô, không lộ nội dung `note` tự do, không email/SĐT); UI `ActivitiesHub` gắn vào `AppShell` nhóm theo ngày Việt Nam kèm chip lọc loại và drawer `CandidateProfile`. Đã merge PR #16 (`8ba2e63`, CI Linux #49231725803 xanh 4/4: backend 3.097 pass / 0 skip gồm `test_t60_activity_meta.py`, `test_t60_activities_feed.py` trên PostgreSQL thật, ma trận quyền 125/125 endpoint & Tesseract OCR, frontend 231 pass trên 35 tệp + 30/30 n8n + `next build` 20/20 trang). Playwright E2E cục bộ NOT TESTED (Docker Desktop đang tắt). |
| T61 | done | 2026-12-14 | VERIFIED: bổ sung bộ Playwright E2E `src/frontend/e2e/t54-t60-upgrades.spec.ts` phủ toàn bộ 6 luồng nâng cấp T54–T60 (kiểm tra kết nối Zalo T54, `/interviews` cảnh báo Trùng giờ + tải `.ics` + lưu Scorecard T56, gửi email hàng loạt có xem trước & `ConfirmDialog` T57, thẻ Hiệu suất đơn vị tuyển + tải `don-vi-tuyen-*.xlsx` & nhãn tiếng Việt Audit Log T58, `/placements` tải `nhan-viec-bao-hanh-*.xlsx` + xác nhận Hoàn tất bảo hành T59, `/activities` xác minh không lộ ghi chú tự do/email/SĐT + mở drawer hồ sơ T60). Đạt **2/2 lượt liên tiếp** trên Chromium thật (`19,0s` & `20,1s`, 0 `pageerror`, 0 tràn ngang), bộ 7 tệp pytest PostgreSQL T54–T60 **8/8 pass** (`18,88s`), `preflight.py` đạt 10/11 mục trên máy Windows (chỉ `ocr` `TESSERACT_NOT_FOUND` chạy trên Linux container), giữ nguyên 2 container gốc (`hr-ats-db-1`, `hr-ats-redis-1`). Đã merge PR #17 (`5bbbd62`, CI Linux #49240943859 xanh 4/4: backend 3.097 pass / 0 skip, frontend 231 pass trên 35 tệp + 30/30 n8n + `next build` 20/20 trang). |

## Nhật ký
<!-- Agent thêm mục mới ở đầu: ## Txx · YYYY-MM-DD · done|blocked, rồi tóm tắt -->

## T61 · 2026-12-14 · done

- VERIFIED: đã merge PR #17 (`5bbbd62`, nhánh `task/T61-e2e-t54-t60` giữ nguyên, không thêm migration DB, không phát sinh thêm container/image Docker mới) vào `main` và chuyển trạng thái `T61` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49240943859` (`backend` 14m12s: `ruff` sạch, `mypy` 149/149, `alembic upgrade head`, **3.097 passed / 0 failed / 0 skipped**; `frontend` 1m21s: `eslint`, `prettier`, `typecheck` gồm `e2e/t54-t60-upgrades.spec.ts`, Vitest **231 passed** trên 35 tệp, `n8n` contracts **30/30 passed**, `next build` 20/20 trang) và push run `#49240934562` (`backend` 11m50s, `frontend` 2m8s).
- Chi tiết kiểm thử (`VERIFIED`):
  - **Playwright E2E (`src/frontend/e2e/t54-t60-upgrades.spec.ts`):** chạy thực tế trên Chromium (viewport 1280×800, chặn mọi request ngoài `localhost`/`127.0.0.1`, kết nối FastAPI `:8000` + Next.js `:3000` + `hr-ats-db-1` + `hr-ats-redis-1`) đạt **2/2 lượt liên tiếp** (`19,0s` và `20,1s`, 0 `pageerror`, 0 tràn ngang) cho toàn bộ 6 luồng:
    1. **T54:** `/settings` → Giám sát hệ thống → **Kiểm tra** kênh Zalo trả trạng thái an toàn và ghi `operations.connection_test`.
    2. **T56:** `/interviews` → thấy cảnh báo **Trùng giờ**, tải `.ics` (`interview-*.ics`) và lưu trực tiếp `InterviewScorecard`.
    3. **T57:** `/jobs/{id}` → chọn nhiều ứng viên → **Soạn email hàng loạt** → **Xem trước** → xác nhận `ConfirmDialog` → xếp hàng `202` và ghi `email.bulk_confirmed`.
    4. **T58:** `/reports` → mở thẻ tải lười **Hiệu suất theo đơn vị tuyển / khách hàng**, tải `don-vi-tuyen-*.xlsx`; vào `/settings` → Lưu trữ dữ liệu → Nhật ký truy cập xác minh nhãn tiếng Việt (`Xác nhận gửi email hàng loạt`, `Kiểm tra kết nối dịch vụ`).
    5. **T59:** `/placements` → xem KPI & banner sắp hết hạn bảo hành, tải `nhan-viec-bao-hanh-*.xlsx`, xác nhận **Hoàn tất bảo hành** qua `ConfirmDialog`.
    6. **T60:** `/activities` → xác minh dòng thời gian tiếng Việt không lộ ghi chú bí mật (`Bí mật ghi chú T61 không được lộ`) hay email/SĐT ứng viên, và mở drawer `CandidateProfile`.
  - **Kiểm chứng cục bộ bổ sung (`VERIFIED`):**
    - Bộ 7 tệp pytest PostgreSQL T54–T60 (`test_t54`…`test_t60`): **8/8 passed** trong `18,88s` trên `hr-ats-db-1`.
    - `python -m app.scripts.preflight`: **10/11 mục OK** (`DATABASE_OK`, `REDIS_OK`, `EMAIL_OAUTH_UNUSED`, `ZALO_ZNS_DISABLED`…); chỉ `ocr` báo `TESSERACT_NOT_FOUND` trên Windows host (Tesseract chạy trong Linux Docker/CI).
- **NOT TESTED:** chạy `preflight.py` với `APP_ENV=prod`, SMTP/IMAP/Zalo/LLM live trên staging thật.

## T60 · 2026-12-14 · done

- VERIFIED: đã merge PR #16 (`8ba2e63`, nhánh `task/T60-activities-feed` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, đăng ký đầy đủ vào `test_permission_matrix.py` khớp **125/125** OpenAPI endpoints) vào `main` và chuyển trạng thái `T60` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49231725803` (`backend` 15m52s: `ruff` sạch, `mypy` 149/149, `alembic upgrade head`, **3.097 passed / 0 failed / 0 skipped** gồm `test_t60_activity_meta.py`, `test_t60_activities_feed.py` trên PostgreSQL thật, ma trận quyền 125/125 endpoint và Tesseract OCR; `frontend` 1m48s: `eslint`, `prettier`, `typecheck`, Vitest **231 passed** trên 35 tệp, `n8n` contracts **30/30 passed**, `next build` 20/20 trang gồm `/activities`) và push run `#49231714323` (`backend` 14m21s, `frontend` 2m3s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Backend (`app/schemas/tasks.py`, `app/services/activity.py`, `app/api/tasks.py`, `tests/api/test_permission_matrix.py`, `tests/unit/test_t60_activity_meta.py`, `tests/api/test_t60_activities_feed.py`):**
    - Thêm `GET /api/v1/activities` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`): lọc `job_id`, `application_id`, `actor_id`, `type` (10 `ActivityType`), `from`/`to` (khoảng nửa mở `[from, to)` theo múi giờ `Asia/Ho_Chi_Minh`, `from >= to` → 422), `mine`, phân trang `page`/`page_size`; trả `{items, total, type_counts}` (1 query `GROUP BY` + 1 query phân trang, không N+1).
    - Bảo mật & quyền riêng tư: chỉ trích `ActivityMeta` theo allowlist (`from_stage`/`to_stage`/`is_undo`, `verdict`/`corrected_level`, `ai_level`, `is_merge`), **không trả `payload` thô hay nội dung `note` tự do**, không trả email/SĐT; loại hoạt động/hồ sơ/ứng viên đã xoá, gộp, purge, chờ purge hoặc hết hạn lưu trữ (`aliased(Candidate)`); giữ chặt RBAC Job (`recruiter` truyền `job_id`/`application_id` ngoài quyền trả 403).
  - **Frontend (`activities-hub.tsx`, `app/activities/page.tsx`, `app-shell.tsx`, `i18n/vi.ts`, `activities-hub.test.tsx`):**
    - Gắn mục **Hoạt động** (`/activities`) vào menu `AppShell`.
    - Bộ lọc khoảng ngày Việt Nam (`Hôm nay`, `7 ngày qua`, `30 ngày qua`, `Tất cả`), chuyển `Toàn bộ phạm vi` / `Hoạt động của tôi`, lọc vị trí / người thực hiện (`/jobs/options`) / loại hoạt động (và chip đếm nhanh), nhóm dòng thời gian theo ngày Việt Nam và mở drawer `CandidateProfile`.
  - **Tài liệu:** cập nhật `docs/specs/03-api.md`, `docs/huong-dan-su-dung.md` (mục 15), `tasks/T60-activities-feed.md`, `tasks/README.md`.
- **NOT TESTED:** Playwright E2E trên trình duyệt cục bộ (Docker Desktop đang tắt).

## T59 · 2026-12-14 · done

- VERIFIED: đã merge PR #15 (`b54e5cb`, nhánh `task/T59-placements-hub` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, đăng ký đầy đủ vào `test_permission_matrix.py` khớp **124/124** OpenAPI endpoints) vào `main` và chuyển trạng thái `T59` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49128739994` (`backend` 14m14s: `ruff` sạch, `mypy` 149/149, `alembic upgrade head`, **3.075 passed / 0 failed / 0 skipped** gồm `test_t59_placement_guarantee.py`, `test_t59_placements_hub.py` trên PostgreSQL thật, ma trận quyền 124/124 endpoint và Tesseract OCR; `frontend` 2m13s: `eslint`, `prettier`, `typecheck`, Vitest **230 passed** trên 34 tệp, `n8n` contracts **30/30 passed**, `next build` 19/19 trang gồm `/placements`) và push run `#49128734191` (`backend` 14m33s, `frontend` 1m49s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Backend (`app/schemas/recruitment.py`, `app/services/recruitment.py`, `app/api/recruitment.py`, `tests/api/test_permission_matrix.py`, `tests/unit/test_t59_placement_guarantee.py`, `tests/api/test_t59_placements_hub.py`):**
    - Thêm `GET /api/v1/placements` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`): hỗ trợ lọc `mine`, `status` (`active|completed|left_in_guarantee`), `guarantee_state` (`expiring` ≤ 14 ngày / `expired` < hôm nay / `in_guarantee` ≥ hôm nay theo `Asia/Ho_Chi_Minh`), `job_id`, `hiring_unit_id`, `from`/`to` (nửa mở `[from, to)` theo `start_date`), `q` (escape `%`/`_`/`\`); trả `{items, total, summary}` (1 query tổng hợp + 1 query ghép `offer_salary` theo lô, không N+1); giữ chặt RBAC Job cho `recruiter` kể cả khi `mine=false`; không trả email/SĐT ứng viên hay email đơn vị.
    - Thêm `GET /api/v1/placements/export.xlsx`: workbook `.xlsx` 2 sheet (`Thông tin`, `Danh sách nhận việc`), header `no-store` & `nosniff`, ép OOXML string `data_type="s"` chống chèn công thức, ghi `AuditLog` (`action="candidate.export"`, `entity="placement"`, chỉ metadata `record_count` và `scope`).
  - **Frontend (`placements-hub.tsx`, `app/placements/page.tsx`, `app-shell.tsx`, `recruitment-types.ts`, `i18n/vi.ts`, `placements-hub.test.tsx`):**
    - Gắn mục **Nhận việc & Bảo hành** (`/placements`) vào menu `AppShell`.
    - Hiển thị 4 thẻ KPI tổng hợp, banner cảnh báo sắp hết hạn bảo hành 14 ngày, bộ lọc đa chiều, bảng tiếng Việt kiểu Excel, thao tác **Hoàn tất bảo hành** có `ConfirmDialog`, nút **Xuất Excel** và drawer `CandidateProfile`.
  - **Tài liệu:** cập nhật `docs/specs/03-api.md`, `docs/huong-dan-su-dung.md` (mục 14), `tasks/T59-placements-hub.md`, `tasks/README.md`.
- **NOT TESTED:** Playwright E2E trên trình duyệt cục bộ (Docker Desktop đang tắt).

## T58 · 2026-12-13 · done

- VERIFIED: đã merge PR #14 (`06d9b37`, nhánh `task/T58-hiring-unit-report-audit-vi` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, đăng ký đầy đủ vào `test_permission_matrix.py` khớp **122/122** OpenAPI endpoints) vào `main` và chuyển trạng thái `T58` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49122369696` (`backend` 18m29s: `ruff` sạch, `mypy` 149/149, `alembic upgrade head`, **3.046 passed / 0 failed / 0 skipped** gồm `test_t58_hiring_unit_reports.py` trên PostgreSQL thật, ma trận quyền 122/122 endpoint và Tesseract OCR; `frontend` 1m56s: `eslint`, `prettier`, `typecheck`, Vitest **229 passed** trên 33 tệp, `n8n` contracts **30/30 passed**, `next build` 18/18 trang) và push run `#49122363826` (`backend` 17m11s, `frontend` 2m0s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Backend (`app/schemas/reports.py`, `app/reports/queries.py`, `app/reports/service.py`, `app/reports/export.py`, `app/api/reports.py`, `tests/api/test_permission_matrix.py`, `tests/api/test_t58_hiring_unit_reports.py`):**
    - Thêm `GET /api/v1/reports/hiring-units` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`): tổng hợp `open_jobs`, `total_jobs`, `new_cvs`, `submitted`, `interviews`, `offers`, `placements`, `interview_to_offer_rate` (`null` khi `interviews = 0`) và `placement_revenue` theo từng `HiringUnit` dùng chung quy tắc KPI nháp T26 (`definition_status: "draft"`) và `_scope(...)` RBAC (không N+1; `recruiter` chỉ xem đơn vị thuộc phạm vi Job/hồ sơ của mình, truyền `hiring_unit_id` ngoài phạm vi trả `[]` không lộ tên đơn vị; không trả `contact_name`/`contact_email`).
    - Thêm `GET /api/v1/reports/hiring-units/export.xlsx` (`attachment; filename="don-vi-tuyen-<from>-<to>.xlsx"`, `no-store`, `nosniff`): workbook 2 sheet (`Thông tin`, `Hiệu suất đơn vị tuyển`) ghi toàn bộ văn bản qua `_sheet` với OOXML string `data_type="s"` chống chèn công thức.
  - **Frontend (`hiring-units-report-card.tsx`, `reports.tsx`, `audit-actions.ts`, `privacy-settings.tsx`, `i18n/vi.ts`, `hiring-units-report-card.test.tsx`):**
    - Thêm thẻ tải lười `HiringUnitsReportCard` vào trang `/reports` với bảng 10 cột tiếng Việt, huy hiệu Khách hàng / Phòng ban nội bộ / Ngừng hoạt động, định dạng VND & phần trăm, nút **Xuất Excel**.
    - Tập trung đầy đủ 45/45 mã `AuditLog` từ T04–T57 vào `src/frontend/src/lib/audit-actions.ts` và dịch tiếng Việt đầy đủ trong `src/frontend/src/i18n/vi.ts`, thay cho từ điển cứng 8 mục cũ ở `PrivacySettings`.
  - **Tài liệu:** cập nhật `docs/specs/03-api.md`, `docs/huong-dan-su-dung.md`, `tasks/T58-hiring-unit-report-audit-vi.md`, `tasks/README.md`.
- **NOT TESTED:** Playwright E2E trên trình duyệt cục bộ (Docker Desktop đang tắt).

## T57 · 2026-12-13 · done

- VERIFIED: đã merge PR #13 (`27d79a1`, nhánh `task/T57-bulk-email-preview` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, đăng ký đầy đủ vào `test_permission_matrix.py` khớp **120/120** OpenAPI endpoints) vào `main` và chuyển trạng thái `T57` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49111827308` (`backend` 15m6s: `ruff` 308 tệp, `mypy` 149/149, `alembic upgrade head`, **3.018 passed / 0 failed / 0 skipped** gồm `test_t57_bulk_email.py` trên PostgreSQL thật, `test_t57_bulk_email_schema.py`, `test_permission_matrix.py` 120/120 endpoint và Tesseract OCR; `frontend` 2m14s: `eslint`, `prettier`, `typecheck`, Vitest **227 passed** trên 32 tệp, `n8n` contracts **30/30 passed**, `next build` 18/18 trang) và push run `#49111801322` (`backend` 13m41s, `frontend` 1m40s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Backend (`app/schemas/email.py`, `app/services/email_messages.py`, `app/api/jobs.py`):**
    - `POST /api/v1/jobs/{job_id}/emails/bulk-preview` (`200`, quyền Job `emails.send`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`): nhận `application_ids` (1–50, loại trùng), `template_id`, tuỳ chọn `subject`/`body` (xác thực qua `validate_template` sandbox 10 biến phẳng T22), render từng hồ sơ thuộc đúng `job_id` mà không ghi DB hay gửi thư; tách `ready` (`to_email`, `subject`, `body_html`, `has_calendar`) và `skipped` (`NOT_FOUND` không lộ tên với hồ sơ ngoài Job, `EMAIL_NO_ADDRESS`, `EMAIL_MISSING_INTERVIEW_TIME`, `CANDIDATE_UNAVAILABLE`…).
    - `POST /api/v1/jobs/{job_id}/emails/bulk-send` (`202`, quyền Job `emails.send`, bắt buộc `confirmed: true`): cô lập transaction ngắn từng hồ sơ, commit `EmailMessage(status="queued")` trước khi gọi `send_email_message.apply_async` (dùng chung giới hạn 200/giờ & retry T23; lỗi broker trên 1 hồ sơ chỉ đánh dấu `failed` đúng hồ sơ đó), và ghi 1 dòng `AuditLog` (`email.bulk_confirmed`) chỉ metadata (`template_id`, `queued_count`, `failed_count`, không PII/không nội dung thư).
  - **Frontend (`bulk-email-dialog.tsx`, `bulk-stage-bar.tsx`, `email-types.ts`, `i18n/vi.ts`):**
    - Gắn nút **Soạn email hàng loạt** trên `BulkStageBar` (khi HR chọn 1–50 ứng viên ở `JobDetail`).
    - Quy trình 2 bước tiếng Việt chặt chẽ: chọn mẫu → tuỳ chọn chỉnh tiêu đề/nội dung → bấm **Xem trước cho từng ứng viên** (hiện danh sách sẵn sàng / bỏ qua kèm lý do, chuyển xem từng người nhận qua iframe sandbox `EmailHtml`; sửa nội dung sẽ vô hiệu hoá bản xem trước để buộc xem trước lại) → bấm **Gửi N email…** → xác nhận trong `ConfirmDialog` → chỉ gửi đúng các hồ sơ `ready` đã xem trước với `confirmed: true`.
  - **NOT TESTED:** gửi email hàng loạt qua SMTP live và Playwright E2E trên trình duyệt cục bộ (Docker Desktop đang tắt).

## T56 · 2026-12-13 · done

- VERIFIED: đã merge PR #12 (`0de9710`, nhánh `task/T56-interviews-hub` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, giữ nguyên 118/118 OpenAPI permission matrix) vào `main` và chuyển trạng thái `T56` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49106282821` (`backend` 18m27s: `ruff` 306 tệp, `mypy` 149/149, `alembic upgrade head`, **2.996 passed / 0 failed / 0 skipped** gồm `test_t56_interviews_hub.py` trên PostgreSQL thật, `test_t56_interview_conflicts.py`, `test_recruitment.py`, `test_permission_matrix.py` 118/118 endpoint và Tesseract OCR; `frontend` 1m39s: `eslint`, `prettier`, `typecheck`, Vitest **226 passed** trên 31 tệp, `n8n` contracts **30/30 passed**, `next build` 18/18 trang gồm `/interviews`) và push run `#49106276364` (`backend` 13m40s, `frontend` 2m7s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Mở rộng `GET /api/v1/interviews` (`app/schemas/recruitment.py`, `app/services/recruitment.py`, `app/api/recruitment.py`):**
    - Bổ sung `InterviewListItem(InterviewRead)` có `candidate_name`, `job_id`, `job_title`, `owner_id`, `owner_name`, `scorecard_count` (đếm theo lô 1 query `GROUP BY`, không N+1), `calendar_meeting_url`, `has_conflict` và `conflict_count` trên `InterviewList`; không trả `email`/`phone` ứng viên.
    - Bổ sung lọc tuỳ chọn `?job_id=`, `?result=pending|pass|fail|no_show`, `?q=` (escape `%`/`_`/`\`), giữ chặt phạm vi quyền Job của `recruiter`.
    - Thêm `detect_interview_conflicts()` phát hiện trùng khung giờ nửa mở `[start, end)` giữa các lịch `pending` thuộc phạm vi RBAC khi trùng người phụ trách (`owner_id`), ứng viên (`candidate_id`) hoặc người phỏng vấn (chuẩn hoá chữ thường/khoảng trắng); bỏ qua lịch kề biên hoặc đã hoàn tất/huỷ.
  - **Trang Lịch phỏng vấn tập trung (`/interviews`, `interviews-hub.tsx`, `app/interviews/page.tsx`, `app-shell.tsx`, `overview.tsx`, `vi.ts`):**
    - Gắn mục **Lịch phỏng vấn** vào menu bên trái `AppShell` và liên kết **Xem tất cả lịch phỏng vấn** trong khối lịch ở `Overview`.
    - Hỗ trợ chuyển nhanh khoảng ngày Việt Nam (`Hôm nay`, `7 ngày tới`, `30 ngày tới`, `Tất cả`) + `Từ ngày` / `Đến ngày` (tự cộng `+1 ngày` để khớp khoảng nửa mở `[from, to)` của API), chuyển `Lịch của tôi` / `Tất cả lịch`, lọc Job / Kết quả / tìm kiếm, nhóm thẻ lịch theo ngày Việt Nam, banner & huy hiệu **Trùng giờ**, tải tệp `.ics`, mở link họp HTTPS / Google Meet hợp lệ, mở drawer `CandidateProfile` và chấm trực tiếp `InterviewScorecard`.
  - **Tài liệu:** cập nhật `docs/specs/03-api.md`, `docs/huong-dan-su-dung.md` (mục 13), `tasks/T56-interviews-hub.md`, `tasks/README.md`.
  - **NOT TESTED:** Playwright E2E trên trình duyệt thật do Docker Desktop cục bộ đang tắt.

## T55 · 2026-12-13 · done

- VERIFIED: đã merge PR #11 (`326493c`, nhánh `task/T55-eval-compare-golden` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, giữ ngưỡng chấp nhận AI `UNKNOWN` theo `docs/ml/llm-contract.md`) vào `main` và chuyển trạng thái `T55` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49091145119` (`backend` 13m23s: `ruff` 304 tệp, `mypy` 149/149, `alembic upgrade head`, **2.993 passed / 0 failed / 0 skipped** gồm `test_t55_golden_export.py` trên PostgreSQL thật, `test_t55_eval_compare.py`, `test_eval_harness.py`, `test_permission_matrix.py` và Tesseract OCR; `frontend` 2m0s: `eslint`, `prettier`, `typecheck`, Vitest **224 passed** trên 30 tệp, `n8n` contracts **30/30 passed**, `next build`) và push run `#49091137849` (`backend` 17m54s, `frontend` 1m19s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Hợp đồng & CLI xuất tập phản hồi HR đã ẩn danh (`GoldenEvalCase`, `app/scripts/export_golden_dataset.py`):**
    - Truy vấn hồ sơ đang hoạt động (`deleted_at`/`purged_at`/`purge_pending_at`/`expired_at`/`merged_into_id` đều null, `retention_until >= today`), **bắt buộc `consent_at IS NOT NULL`** (đếm `skipped_no_consent` nếu thiếu), chỉ lấy các hồ sơ có phiếu `AiFeedback` đồng thuận rõ ràng (bỏ qua `skipped_ambiguous` khi các recruiter bất đồng).
    - Chạy lại chốt chặn `prepare_cv_for_ai(anonymized_text, full_name)` (fail-closed `skipped_privacy` nếu còn CCCD/MST/BHXH/sức khoẻ/ngân hàng), kiểm tra danh tính tồn dư (email, SĐT kể cả dạng `+84`/`09`, họ tên), lọc liên hệ email/SĐT khỏi JD, ẩn danh mã bằng HMAC (`case_*`, `job_*`), loại hoàn toàn comment tự do / lý do tự do / UUID gốc, và tách xác định `golden-eval.jsonl` (80%) + `golden-holdout.jsonl` (20%) trong `src/ai/var/golden/` (ngoài Git).
  - **Nâng cấp T31 & lệnh so sánh đa mô hình (`hr_ats_ai.eval.run_compare_eval`):**
    - Sửa truyền `--prompt-version` xuống `parse_cv`/`score_cv` trong `run_parse_eval.py`, `run_score_eval.py`, `run_bias_check.py`; bổ sung `--data golden:<tệp.jsonl>` cho `run_score_eval.py`.
    - Xây dựng `run_compare_eval.py` hỗ trợ nhiều `--spec` (`fake`, `openai/<model>`, `anthropic/<model>`, `ollama/<model:tag>`, kèm `@vN`), `--pricing`, `--repeats 1..5` (mean ± std), đo độ trễ `avg`/`P95` (ms) & token qua `capture_llm_usage()`, chi phí USD/CV (`$0.0000` cho `fake`/`ollama`, `Chưa cấu hình` khi chưa đặt giá), so sánh thắng/thua theo cặp (paired win/loss + danh sách mã mẫu tụt đã ẩn danh), xuất đồng thời `.md` và `.json` trong `src/ai/var/reports/`, kèm cổng chống hồi quy tuỳ chọn `--baseline` + `--max-kappa-drop`.
  - **NOT TESTED:** chạy benchmark trên LLM provider thương mại / Ollama thật.

## T54 · 2026-12-13 · done

- VERIFIED: đã merge PR #10 (`bf63c3b`, nhánh `task/T54-oauth-split-diagnostics` giữ nguyên, không thêm migration DB, head giữ `0026_integration_secrets`, tiếp tục giữ tắt `INTEGRATION_CV_INTAKE_ENABLED=false` và `ZALO_ZNS_ENABLED=false`) vào `main` và chuyển trạng thái `T54` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#49065186061` (`backend` 18m16s: `ruff` 300 tệp, `mypy` 148/148, `alembic upgrade head`, **2.988 passed / 0 failed / 0 skipped** gồm toàn bộ `test_t54_connection_diagnostics.py`, `test_permission_matrix.py` 118/118 endpoint, `test_email_oauth2.py` và Tesseract OCR thật; `frontend` 1m47s: `eslint`, `prettier`, `typecheck`, Vitest **224 passed** trên 30 tệp, `n8n` contracts **30/30 passed**, `next build`) và push run `#49065181083` (`backend` 17m40s, `frontend` 1m20s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Tách biến OAuth2 riêng cho SMTP và IMAP (`#118`):**
    - `app/core/config.py`: thêm `SMTP_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN,TENANT_ID}` và `IMAP_OAUTH_{CLIENT_ID,CLIENT_SECRET,REFRESH_TOKEN,TENANT_ID}` tuỳ chọn; cập nhật `validate_email_oauth_tenant` cho phép trộn `google_oauth2` (SMTP) và `microsoft_oauth2` (IMAP) khi có cấu hình riêng mà vẫn chặn trộn khi dùng chung `EMAIL_OAUTH_*`, đồng thời kiểm regex tenant Microsoft từng kênh.
    - `app/email/oauth2.py`, `app/email/smtp.py`, `app/email/inbound.py`, `app/scripts/preflight.py`: thêm `resolve_oauth_config(settings, channel)`, áp dụng scope Microsoft 365 tối thiểu từng kênh (`SMTP.Send` vs `IMAP.AccessAsUser.All`) khi cấu hình riêng, tách `scope_tag` trong khóa/AAD cache Redis niêm phong, giữ tương thích ngược hoàn toàn khi chỉ đặt `EMAIL_OAUTH_*`, và nâng `_check_email_oauth()` kiểm độc lập từng kênh.
  - **Kiểm tra kết nối trực tiếp chỉ dành cho `admin` (`SMTP` / `IMAP` / `Zalo`):**
    - `app/email/smtp.py` (`verify_connection`: STARTTLS + xác thực + `NOOP`, không gọi `send_message`), `app/email/inbound.py` (`verify_connection`: `IMAP4_SSL` + xác thực + `select(..., readonly=True)`, không đọc thư hay đổi cờ).
    - `app/services/operations.py`, `app/schemas/operations.py`, `app/api/operations.py`: thêm `POST /api/v1/settings/operations/connections/{target}/test` (`target ∈ {smtp, imap, zalo}`, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`), kiểm `authorize(actor, "operations.view")`, giới hạn tốc độ Redis `10` lượt/phút/admin (`ops_conn_test`), chỉ đọc cấu hình máy chủ (không SSRF), chuẩn hoá lỗi về tập mã ASCII cố định không lộ bí mật/mã HTTP thượng nguồn, và ghi `AuditLog` (`operations.connection_test`, chỉ metadata `target`/`status`/`code`).
    - Frontend (`connection-diagnostics-card.tsx`, `operations-settings.tsx`, `operations-types.ts`, `i18n/vi.ts`): thêm thẻ **Kiểm tra kết nối trực tiếp** trong **Cài đặt → Giám sát hệ thống**, tiếng Việt thuần (không jargon kỹ thuật), bấm nút thủ công từng kênh, hiển thị trạng thái, phương thức xác thực và độ trễ `ms`.
  - **NOT TESTED:** kết nối live tới máy chủ SMTP/IMAP/Zalo thật.

## T53 · 2026-12-13 · done

- VERIFIED: đã merge PR #9 (`ed280d9`, nhánh `task/T53-hr-productivity` giữ nguyên, không thêm migration DB) vào `main` và chuyển trạng thái `T53` sang `done`. GitHub Actions Linux xanh 4/4 check: PR run `#48979774762` (`backend` 18m29s: `ruff`, `mypy` 148/148, `alembic upgrade head`, **2.975 passed / 0 failed / 0 skipped** gồm toàn bộ `test_t53_hr_productivity.py`, 1.144 bài `test_permission_matrix.py` và Tesseract OCR; `frontend` 1m17s: `eslint`, `prettier`, `typecheck`, Vitest **223 passed** trên 30 tệp, `n8n` contracts **30/30 passed**, `next build` 17/17 trang) và push run `#48979770409` (`backend` 14m56s, `frontend` 1m55s).
- Chi tiết triển khai (`VERIFIED`, không thay đổi schema DB):
  - **Nhân bản Job (`POST /api/v1/jobs/{job_id}/clone`):** tạo bản sao trạng thái `draft` có hậu tố `" (Bản sao)"` (≤ 200 ký tự), xoá `deadline`/`opened_at`/`closed_at`, giữ đơn vị tuyển đang hoạt động, sao chép danh sách thành viên `is_active=True`, tính embedding mới trong cùng transaction, ghi audit `job.cloned` chỉ có `source_job_id`; gắn nút **Nhân bản** trên cả `JobDetail` và `JobsList`.
  - **Chuyển bước hàng loạt & Hoàn tác hàng loạt (`POST /api/v1/jobs/{job_id}/applications/bulk-move` và `bulk-undo`):** giới hạn tối đa 50 hồ sơ/lượt, loại trùng ID, commit ngắn từng hồ sơ (giữ đúng thứ tự khoá `Candidate → Application` tránh deadlock với `merge`/`purge`), chặn IDOR cross-job (`NOT_FOUND`), cô lập lỗi từng hồ sơ vào `failed`, bắt buộc chọn 1/6 lý do chuẩn khi chuyển sang `rejected` (lưu `rejected_reason` + `rejected_reason_code`) và tuyệt đối không tự gửi email từ chối/offer; UI `BulkStageBar` + checkbox giữ nguyên 6 cột chuẩn trên `JobDetail`, hộp thoại chọn lý do từ chối và nút **Hoàn tác hàng loạt**.
  - **Lọc nguồn CV trên bảng Job & xuất Excel theo nguồn:** bổ sung `source` trên `RankedApplication` và bộ lọc `?source=upload|email|form|import` cho `GET /api/v1/jobs/{job_id}/applications` và `GET /api/v1/jobs/{job_id}/export.xlsx`.
  - **Xuất Excel báo cáo Lý do từ chối (`T48`) và Nguồn email CV sàn VN (`T49`):** `GET /api/v1/reports/rejections/export.xlsx` và `GET /api/v1/reports/sources/export.xlsx` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, chống công thức OOXML `data_type="s"`, chỉ số liệu tổng hợp bản nháp không PII, đúng RBAC `admin`/`lead` cho `sources`), gắn nút tải ngay trên `RejectionReasonsCard` và `InboundSourcesCard`.
  - **Kiểm chứng cục bộ:** `ruff format --check . ../ai`, `ruff check . ../ai`, `mypy app` (148 tệp), kiểm tra khớp 117/117 endpoint OpenAPI với `test_permission_matrix.py`, `30/30` hợp đồng `n8n`, frontend `eslint . --max-warnings=0`, `prettier --check .`, `next typegen && tsc --noEmit`, **223/223** Vitest trên **30 tệp** (gồm `t53-hr-productivity.test.tsx`, `job-detail.test.tsx`, `i18n-usage.test.ts`) và `next build` (17/17 trang).
  - **NOT TESTED (cục bộ):** Playwright E2E `e2e/t53-hr-productivity.spec.ts` trên Chromium cục bộ do Docker Desktop trên máy đang tắt (toàn bộ 2.975 test backend DB/Redis đã được kiểm chứng xanh trên GitHub Actions Linux).

## T52 · 2026-12-12 · done

- VERIFIED: đã merge PR #8 vào `main` và chuyển trạng thái `T52` sang `done`. GitHub Actions Linux xanh 4/4 check không còn cảnh báo Node 20: PR run `#48931357199` (`backend` 12m53s: `ruff`, `mypy` 148/148, `alembic upgrade head` `0026_integration_secrets`, **2.917 passed / 0 failed / 0 skipped** gồm Tesseract OCR; `frontend` 2m01s: `eslint`, `prettier`, `typecheck`, Vitest **220 passed** trên 29 tệp, `n8n` contracts **30/30 passed**, `next build` 17/17 trang) và push run `#48931352287` (`backend` 13m25s, `frontend` 1m59s). Giữ nguyên nhánh `task/T52-durability-audit-e2e` và tiếp tục giữ tắt `INTEGRATION_CV_INTAKE_ENABLED=false`, `ZALO_ZNS_ENABLED=false` cho đến khi pháp chế duyệt.
- Chi tiết triển khai (`VERIFIED` cục bộ, tái sử dụng duy nhất cụm Docker chuẩn `hr-ats-db-1` / `hr-ats-redis-1`):
  - **Đóng 2 mục tồn đọng riêng tư (`tasks/reviews/review-t42-t43-t50-t51.md` §4):**
    - `app/services/cv_bank.py`: `merge()` truyền `consent_at`/`consent_note` mới hơn từ hồ sơ nguồn sang hồ sơ đích mà không ghi đè bằng chứng mới hơn của đích.
    - `app/services/erasure.py` & `app/services/privacy.py`: `prune_erased_contacts()` giữ marker HMAC khi còn CV `failed` chưa gắn ứng viên (`storage_key IS NOT NULL`) nhận trước mốc xoá chờ HR kiểm tra; thêm `sweep_abandoned_failed_files()` (`UNLINKED_FAILED_RETENTION_DAYS = 30`, ghi nhận ở câu hỏi mở #127) trong `enforce_retention()` để tự xoá file CV lỗi bị bỏ quên quá 30 ngày trước khi dọn marker.
  - **Bền vững token Zalo & phục hồi tin nhắn kẹt (`#119`):**
    - Migration `0026_integration_secrets` thêm bảng `integration_secrets` và `IntegrationSecret` ORM model.
    - `app/zalo/client.py`: thêm `SecretStore` / `DbSecretStore` (transaction PostgreSQL ngắn ngoài HTTP) lưu niêm phong Encrypt-then-MAC refresh token xoay vòng song song Redis; băm key theo `(app_id, env_refresh)` để sống sót qua flush/restart Redis đồng thời tự bỏ bản cũ khi vận hành nạp lại `ZALO_OA_REFRESH_TOKEN` trong `.env`.
    - `app/workers/zalo.py` & `app/workers/celery_app.py`: thêm `recover_stuck_messages()` (`FOR UPDATE SKIP LOCKED`) và lịch Beat `recover-stuck-zalo` (`recover_stuck_zalo_messages` mỗi `300.0` giây, queue `default`) tự chuyển bản ghi kẹt `status="sending"` quá lease 5 phút sang `failed` (`ZALO_WORKER_TIMEOUT`).
  - **Kiểm toán chuỗi cung ứng, nâng CI Actions Node 24 & đồng bộ tài liệu:**
    - `uvx pip-audit` (backend): `No known vulnerabilities found` (mã thoát `0`).
    - `npm audit` & `npm audit --omit=dev` (frontend): `found 0 vulnerabilities` (mã thoát `0`).
    - `.github/workflows/ci.yml`: nâng lên `actions/checkout@v7.0.1`, `actions/setup-node@v7.2.0`, `astral-sh/setup-uv@v10.4.2`.
    - Đồng bộ `docs/go-live-checklist.md` (head `0026_integration_secrets`, 11 mục `preflight`, bổ sung nghiệm thu T42/T43/T50/T51), `docs/specs/13-email-oauth2-zalo.md`, `docs/specs/open-questions.md` (#119, #127), `tasks/T52-durability-audit-e2e.md`, `tasks/README.md`.
  - **Kiểm thử tự động & Playwright E2E thật:**
    - Backend: `ruff format --check . ../ai` (298 tệp), `ruff check . ../ai`, `mypy app` (148 tệp), `alembic upgrade head` (`0026_integration_secrets`), **139/139** pytest qua 12 bộ (`test_database` `0001..0026`, `test_zalo_zns`, `test_t52_durability`, `test_privacy`, `test_cv_bank`, `test_cv_review`, `test_email_oauth2`, `test_job_publications`, `test_cv_form_intake`, `test_preflight`, `test_production_config`, `test_celery_app`), **127/127** `test_permission_matrix` nhóm tích hợp/riêng tư/Zalo, **30/30** `node --test` n8n contracts.
    - Frontend & E2E: `eslint . --max-warnings=0`, `prettier --check .`, `next typegen && tsc --noEmit`, **220/220** Vitest (29 tệp), `next build` (17/17 trang), và **2/2** Playwright E2E thật `src/frontend/e2e/t43-t51-integrations.spec.ts` trên Chromium (15.0s, 0 `pageerror`, 0 tràn ngang).
  - **NOT TESTED:** chạy full CI Linux trên GitHub Actions sau khi push nhánh và kết nối live tới Zalo / Gmail / Microsoft 365 / sàn tuyển dụng.

## Merge PR #7 · T42/T43/T50/T51 · 2026-12-11 · done

- VERIFIED: đã merge PR #7 (`2132868`, commit head nhánh `37f465f`) vào `main` và chuyển trạng thái `T42`, `T43`, `T50`, `T51` sang `done`.
  - Sửa CI ở `37f465f`: `app/api/upload_parser.py` đọc `MAX_FILES`/`MAX_BATCH_BYTES` lúc gọi (thay vì mặc định lúc import) và `tests/api/test_permission_matrix.py` thêm tiền tố `"job-unpub"` cho fixture `job-unpublish`.
  - GitHub Actions Linux xanh 4/4 check: PR run `#48804451682` (`backend` 16m54s: `ruff`, `mypy` 148/148, `alembic upgrade head` `0025_zalo_zns_messages`, **2.913 passed / 0 failed / 0 skipped** gồm Tesseract OCR; `frontend` 2m2s: `eslint`, `prettier`, `typecheck`, Vitest **220 passed** trên 29 tệp, `n8n` contracts **30/30 passed**, `next build`) và push run `#48804441534` (`backend` 12m46s, `frontend` 1m18s).
  - Các nhánh `task/T43-job-publishing`, `task/T42-cv-form-intake`, `task/T50-email-oauth2`, `task/T51-zalo-oa-zns` được giữ nguyên. Giữ tắt `INTEGRATION_CV_INTAKE_ENABLED=false` và `ZALO_ZNS_ENABLED=false` cho tới khi pháp chế duyệt theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP.

## Review & Hardening · T42/T43/T50/T51 · 2026-12-11 · review

- VERIFIED (commit hardening trên `task/T51-zalo-oa-zns`, báo cáo chi tiết tại `tasks/reviews/review-t42-t43-t50-t51.md`):
  - **1/1 `BLOCKER` đã đóng:** chặn tự gộp danh tính cho `CandidateSource.form` trong `app/services/dedupe.py` (đẩy về hàng đợi `CV_IDENTITY_REVIEW_REQUIRED` thay vì ghi đè hồ sơ và giả mạo `consent_at`).
  - **11/11 `MAJOR` đã đóng:** xoá `ZaloMessage.tracking_id=None` trong `purge_candidate()`; tách worker `send_zalo_message` sang 2 pha (`sending` lease 5 phút → HTTP ngoài DB/lock → finalize có kiểm `deleted_at IS NULL`, thống nhất thứ tự khoá `Application → Candidate → ZaloMessage`, so khớp `scheduled_for` UTC); thêm partial index `ix_zalo_messages_rate_window` và constraint `ck_zalo_messages_confirmed` trong `0025_zalo_zns_messages`; SHA-dedupe khác nguồn/Job trong `form_intake.py` trả `409 DUPLICATE_CV` và ghi chính xác `consent_persisted` trong audit; gắn `key` cho `CandidateProfile`/`ZaloCompose` và dùng trực tiếp SĐT đã lưu trên hồ sơ; chuyển cả 3 node n8n sang `this.helpers.httpRequest` (`disableFollowRedirect: true`, `timeout: 10000`, kiểm `atsint_` trong `execute()`); chặn SMTP `XOAUTH2` không TLS (`Settings` ở `prod`, `SMTPAuthenticationError 530` ngoài loopback); sửa callback IMAP `XOAUTH2` trả `b""` cho continuation challenge thứ 2 và bắt `imaplib.IMAP4.error` để chạy retry `force_refresh=True`; giới hạn byte streaming `64 KiB` (`256 KiB` snapshot W7) + `Accept-Encoding: identity` + deadline / `AbortSignal.timeout(10_000)` (+ bắt `httpx.StreamError`); đảo ưu tiên `credential.consentVersion`/`credential.sourceForm` trong `HrAtsCvIntake.node.js`; chặn URL parser differential / IPv4 bát phân-thập lục phân-rút gọn / `sub.localhost` / `\` / port `0` trong `publications.py` và `HrAtsJobPublishing.node.js`.
  - **Hardening bổ sung:** ràng buộc `to_phone` Zalo ZNS khớp `candidate.phone` (`422 PHONE_MISMATCH`); regex ASCII cho `consent_version`/`source_form`; từ chối multipart field và header `Idempotency-Key` trùng; chặn trộn `google_oauth2`/`microsoft_oauth2`; thêm `_check_zalo_zns` vào `preflight.py`; retry 1 lần `force_refresh=True` khi Zalo trả lỗi token `-124`; framing `v2:` kèm độ dài AAD trong `seal_scoped_secret`/`open_scoped_secret` (giữ tương thích `v1:` cho `pwreset`); thêm `purge_pending_at` vào `eligible_candidate()` và huỷ `ZaloMessage` đang `queued` trong `freeze_candidate()`; hoàn thiện `gcTime: 0`, polling 3s khi `queued`/`sending`, gợi ý lỗi, nhãn nút tách biệt và `aria-expanded` trên UI.
  - **Kiểm thử sau vá:** `ruff format`/`check . ../ai` (296 tệp), `mypy app` (148 tệp), `test_database` + `test_email_oauth2` + `test_zalo_zns` (27/27 pass), `test_job_publications` + `test_cv_form_intake` + `test_preflight` + `test_production_config` + `test_privacy` + `test_cv_pipeline` + `test_cv_review` (pass toàn bộ), `test_permission_matrix` (109/109 pass), `node --test` (30/30 pass), frontend `eslint --max-warnings=0`, `prettier --check .`, `typecheck`, Vitest (26/26 pass) và `next build` (17/17 trang).
  - **NOT TESTED:** `pip-audit`, `npm audit`, toàn bộ suite CI đầy đủ trên Linux và kết nối live tới các nhà cung cấp bên ngoài.

## T51 · 2026-12-11 · review

- VERIFIED (nhánh `task/T51-zalo-oa-zns`, tách từ `task/T50-email-oauth2`, **tắt mặc định** `ZALO_ZNS_ENABLED=false` — **không bật trên production trước khi pháp chế duyệt** theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP và mẫu ZNS được Zalo phê duyệt):
  - Zalo OA nội bộ HR (n8n): thêm `HrAtsZaloOa.credentials.js`, `HrAtsZaloOa.node.js` (endpoint
    ghim cứng `https://openapi.zalo.me/v3.0/oa/message/cs`, `redirect: "error"`, ẩn `access_token`
    khi lỗi), `automation/n8n/workflows/zalo-oa-notify.json` (`active: false`, không lưu execution
    payload) và `automation/n8n/tests/zalo-oa.test.cjs` (đưa vào `.github/workflows/ci.yml`).
  - Zalo ZNS ứng viên: migration `0025_zalo_zns_messages` (`zalo_templates`, `zalo_messages`),
    `app/zalo/client.py` (chuẩn hoá SĐT VN `84xxxxxxxxx`, OAuth v4 & ZNS endpoint ghim cứng không
    redirect, niêm phong access + refresh token xoay vòng trong Redis dưới domain
    `hr-ats:zalo-oauth`, xem câu hỏi #119), `app/schemas/zalo.py`, `app/services/zalo.py`,
    `app/workers/zalo.py` (queue `email`, chỉ nhận `message_id`/`tracking_id`/`scheduled_for`,
    khoá `pg_advisory_xact_lock(230051)` kiểm tra trần giờ `ZALO_ZNS_RATE_LIMIT_PER_HOUR`, kiểm
    tra lại `confirmed_by` và `candidate.consent_at`), `app/api/zalo.py` (7 endpoints gắn trong
    `app/main.py` với `Cache-Control: no-store`).
  - Xoá sạch `to_phone`, `template_data`, `external_message_id`, `error_code`, `scheduled_for`,
    đặt `status="cancelled"` và `deleted_at=now` trong `purge_candidate()` (T29).
  - Frontend tiếng Việt: `ZaloCompose` tải lười trong `CandidateProfile` (xem trước tham số +
    `ConfirmDialog` bắt buộc), tab **Mẫu Zalo** (`ZaloTemplatesSettings`) trong `/settings`, ánh
    xạ mã lỗi trong `api.ts`/`vi.ts` và test `zalo-compose.test.tsx`.
  - Spec & checklist: `docs/specs/13-email-oauth2-zalo.md`, `docs/go-live-checklist.md` (head
    `0025_zalo_zns_messages`), `tasks/T51-zalo-oa-zns.md`, `tasks/README.md`.
  - Kiểm thử tổng hợp đợt T43/T42/T50/T51: `ruff format`/`ruff check . ../ai` (296 tệp), `mypy app`
    (148 tệp), 65/65 pytest (`test_database` `0001..0025`, `test_job_publications`,
    `test_cv_form_intake`, `test_email_oauth2`, `test_zalo_zns`, `test_celery_app`,
    `test_production_config`, `test_preflight`, `test_test_safety`), 109/109 `test_permission_matrix`
    (`job-pub`, `service-pub`, `service-cv`, `zalo-`, `inventory`), hồi quy 126/126 email/privacy
    và 52/52 `test_auth` + `test_cv_files`, 30/30 `node --test` (đủ 5 bộ n8n); frontend
    `eslint . --max-warnings=0`, `prettier --check .`, `typecheck`, 55/55 Vitest (11 tệp gồm
    `i18n-usage`) và `next build` (17/17 trang).
  - NOT TESTED: gọi API Zalo OA v3, Zalo OAuth v4 và Zalo ZNS live.

## T50 · 2026-12-11 · review

- VERIFIED (nhánh `task/T50-email-oauth2`, tách từ `task/T42-cv-form-intake`, không migration, mặc định giữ `SMTP_AUTH_MODE=password` và `IMAP_AUTH_MODE=password`):
  - Tổng quát hoá helper Encrypt-then-MAC (`seal_scoped_secret`/`open_scoped_secret`) trong
    `app/core/security.py`, giữ nguyên tương thích byte và domain cũ cho `seal_reset_token`/
    `open_reset_token`.
  - Thêm `app/email/oauth2.py` (`google_oauth2` → `oauth2.googleapis.com`, `microsoft_oauth2` →
    `login.microsoftonline.com/{tenant}/oauth2/v2.0/token` với `MICROSOFT_TENANT_PATTERN` chặn
    path traversal/SSRF, `follow_redirects=False`, `trust_env=False`, cache access token niêm
    phong trong Redis với TTL `30..3300s`, chặn ký tự điều khiển `\r`/`\n`/`\x00`/`\x01`, lỗi vệ
    sinh `EMAIL_OAUTH_FAILED` không lộ secret/upstream body).
  - Tích hợp `AUTH XOAUTH2` (huỷ challenge `334`, thử lại tối đa 1 lần với `force_refresh=True`)
    vào `app/email/smtp.py` và `mailbox.authenticate("XOAUTH2", ...)` vào `app/email/inbound.py`
    (không yêu cầu `IMAP_PASSWORD` khi bật OAuth2).
  - Bổ sung `_check_email_oauth` trong `app/scripts/preflight.py`, mẫu biến trong `.env.prod.example`,
    spec `docs/specs/13-email-oauth2-zalo.md`, `tasks/T50-email-oauth2.md` và câu hỏi #118.
  - Kiểm thử: `ruff`, `mypy` (141 tệp), 28/28 unit test (`test_email_oauth2`, `test_preflight`,
    `test_production_config`). NOT TESTED: kết nối OAuth2/SMTP/IMAP live với Gmail / Microsoft 365.

## T42 · 2026-12-11 · review

- VERIFIED (nhánh `task/T42-cv-form-intake`, tách từ `task/T43-job-publishing`, **tắt mặc định** `INTEGRATION_CV_INTAKE_ENABLED=false` — **không bật trên production trước khi pháp chế duyệt** theo Luật 91/2025/QH15 & NĐ 356/2025/NĐ-CP):
  - Migration `0024_cv_form_consent` thêm 5 cột nullable `intake_consent_at`,
    `intake_consent_version`, `intake_consent_note`, `intake_source_form`, `intake_idempotency_hash`
    (partial unique index) trên `cv_files`.
  - Tham số hoá `app/api/upload_parser.py`, thêm `app/services/form_intake.py`, mở endpoint
    `POST /api/v1/integrations/cv-files` sau cờ `INTEGRATION_CV_INTAKE_ENABLED` (cả ở
    `require_scope` lẫn trong service layer; khi tắt vẫn trả `403` và ghi audit từ chối). Audit
    `integration.cv_uploaded` chỉ ghi metadata (`has_job`, `consent_version`, `deduplicated`).
  - Trong `app/workers/tasks.py`, lan truyền `consent_at`/`consent_note` sang `Candidate` chỉ khi
    đã qua `erased_before()` và `save_candidate()` (câu hỏi #117). Xoá sạch 5 cột `intake_*` trong
    `purge_candidate()` và `erase_unlinked_file()`.
  - Thêm `HrAtsCvIntake.credentials.js`, `HrAtsCvIntake.node.js`, template
    `automation/n8n/workflows/cv-form-intake.json` (`active: false`, không lưu execution data) và
    `automation/n8n/tests/cv-form-intake.test.cjs` (đưa vào `.github/workflows/ci.yml`).
  - Cập nhật `.env.prod.example`, `docs/specs/12-job-publishing-form-intake.md`, `tasks/T42-cv-form.md`.
  - Kiểm thử: `ruff`, `mypy` (140 tệp), `test_database`, `test_cv_form_intake`,
    `test_integration_tokens`, 10 ca `test_permission_matrix` (`service-cv`/`inventory`), 4/4 test
    `node --test`. NOT TESTED: gửi form live từ Google Form / Tally / n8n Form.

## T43 · 2026-12-11 · review

- VERIFIED (nhánh `task/T43-job-publishing`, tách từ `main` `1f3e594`, tắt mặc định):
  - Migration `0023_job_publications` thêm bảng `job_publications` và mở rộng constraint
    `ck_integration_token_scopes` thêm phạm vi `jobs:publish` (6 scopes).
  - Thêm `app/schemas/publications.py`, `app/services/publications.py`, quyền `jobs.publish`
    (`admin`/`lead` only), 3 route dưới `/api/v1/jobs/{job_id}/publications*` và 2 route service
    dưới `/api/v1/integrations/publications/{job_id}/{channel}*`. Không tự đăng khi tạo/sửa Job;
    snapshot loại bỏ khoảng lương, owner và liên hệ `HiringUnit` (xem câu hỏi #116).
  - Cập nhật `HrAtsNotification.node.js`, thêm `HrAtsJobPublishing.credentials.js`,
    `HrAtsJobPublishing.node.js`, template `automation/n8n/workflows/job-publishing.json`
    (`active: false`, không lưu execution payload) và `automation/n8n/tests/job-publishing.test.cjs`
    (đưa vào `.github/workflows/ci.yml`).
  - Thêm `JobPublicationsCard` tải lười có hộp thoại xác nhận trong tab thông tin Job, thêm nhãn
    `integrations.kind.job-publishing` và ánh xạ mã lỗi `INTEGRATION_DISABLED`/`JOB_NOT_OPEN`/
    `NOT_PUBLISHED`.
  - Spec: `docs/specs/12-job-publishing-form-intake.md`, `tasks/T43-job-publishing.md`.
  - Kiểm thử: `ruff`, `mypy` (139 tệp), 14 test backend (`test_database`, `test_job_publications`,
    `test_report_approvals`), 37 ca `test_permission_matrix` (`job-pub`/`service-pub`/`inventory`),
    23/23 test `node --test`. NOT TESTED: gọi live tới webhook đối tác / LinkedIn / Facebook API.

## Minor Hardening & CI · 2026-12-11 · review

- VERIFIED (nhánh `task/minor-hardening-ci-auth`, tách từ `main` `ca315f0`):
  - Tăng `backend.timeout-minutes` trong `.github/workflows/ci.yml` từ `15` lên `25` để tránh
    chạm trần thời gian trên runner GitHub Actions chậm.
  - Serialize làm mới phiên liên tab trong `src/frontend/src/lib/api.ts` qua
    `navigator.locks.request("hr-ats:auth-refresh", ...)` (bỏ qua `POST /auth/refresh` trùng nếu
    cookie `csrf_token` đã xoay trong lúc chờ lock) và ánh xạ mã lỗi `INTERVIEW_ALREADY_COMPLETED`
    sang `recruitment.alreadyCompleted` trong `src/frontend/src/i18n/vi.ts`.
  - Bổ sung rate limit riêng cho `POST /api/v1/auth/change-password` (`10` lượt/phút/`actor.id`),
    giới hạn tuổi phiên trượt tối đa tuyệt đối `30` ngày (`MAX_SESSION_SECONDS`), ghi `audit_log`
    `user.updated` (chỉ danh sách tên trường thay đổi, không PII) trong `services/users.py`, và
    đặt `Cache-Control: no-store` mặc định tại `app/core/errors.py:error_response()`.
  - Migration additive `0022_session_inbound_indexes` thêm 3 index `ix_user_sessions_expires_at`,
    `ix_password_reset_tokens_expires_at`, `ix_inbound_emails_received_at`; bổ sung
    `purge_expired_auth_records()` (giữ lại 30 ngày sau khi hết hạn/thu hồi/dùng) gọi trong tác
    vụ Beat `enforce_retention` hằng ngày (02:00 giờ Việt Nam).
  - Đổi so khớp `InboundEmail.from_email` trong `services/privacy.py:purge_candidate()` sang
    không phân biệt hoa/thường (`func.lower(...)`).
  - Cập nhật `docs/specs/03-api.md`, `docs/go-live-checklist.md` (head `0022_session_inbound_indexes`)
    và `tasks/reviews/review-a-t49.md`.
- VERIFIED kiểm chứng cục bộ: `ruff check` / `ruff format --check` (278 tệp), `mypy app` (137 tệp
  nguồn), **81/81 passed** qua 8 bộ pytest backend (`test_database` gồm upgrade/downgrade/upgrade
  `0022_session_inbound_indexes`, `test_auth`, `test_users`, `test_scorecards_and_rejections` gồm
  `undo()` + biên `17:00 UTC`, `test_inbound_sources` gồm `admin`/`job_id`/`hiring_unit_id`/biên
  `17:00 UTC`/purge email viết hoa-thường, `test_security_hardening`, `test_production_config`,
  `test_celery_app`); frontend `eslint --max-warnings=0`, `prettier --check`, `next typegen && tsc
  --noEmit`, **45/45 passed** Vitest (`api.test.ts` 40 ca, `vi.test.ts` 4 ca, `i18n-usage.test.ts`
  1 ca).
- NOT TESTED: chưa chạy `next build`, full backend ~2.760 ca (chỉ chạy 8 bộ trọng điểm cục bộ; sẽ
  chạy trọn bộ trên CI khi push) và chưa chạy thêm Playwright E2E cho refresh liên tab.

## E2E T46–T49 · 2026-12-11 · review

- VERIFIED: bổ sung `src/frontend/e2e/t46-t49-upgrades.spec.ts` (2 ca end-to-end, không sửa mã
  ứng dụng) và chạy bằng Chromium 1280×800 thật với `next start`, FastAPI eager, PostgreSQL 16
  (DB tạm migration `0001..0021`, tự xoá sau khi chạy), Redis 7 và fake SMTP cục bộ: **2 passed
  (39,8s)**.
  - Ca 1 (**T46**): đăng nhập 2 phiên độc lập, thu hồi phiên kia trên `/account` (kiểm tra `401`
    tức thì), admin đặt lại mật khẩu cho recruiter tại `/settings` (đá phiên cũ và đăng nhập bằng
    mật khẩu mới), gửi `/forgot-password` chống dò email, xác nhận tự xoá fragment `#token=` khỏi
    thanh địa chỉ với token sai, và hoàn tất trọn luồng quên → đọc token niêm phong `GETDEL` trong
    Redis → đặt lại mật khẩu `#token=` → đăng nhập lại.
  - Ca 2 (**T47–T49**): admin xem tab **Giám sát hệ thống**, đổi kỳ 7 ngày, không xuất hiện thuật
    ngữ kỹ thuật (`LLM`, `prompt`, `JSON`, `embedding`, `Redis`), xác nhận `lead` không thấy tab;
    upload 2 CV tổng hợp, lưu và kiểm tra giữ lại **Scorecard phỏng vấn** (`4/5` và ghi chú ở cả
    thẻ đã lưu lẫn ô nhập sau reload); mở tải lười **Phân bố lý do từ chối** (`Thiếu kỹ năng`) và
    **Nguồn email CV theo kênh** (`TopCV`, `LinkedIn`, không truyền `recruiter_id`/`job_id`/
    `hiring_unit_id`); xác nhận `recruiter` không thấy thẻ nguồn email. Không tràn ngang 1280px,
    `pageerror = []`.
- NOT TESTED: chưa chạy lại toàn bộ 18 spec E2E cũ của repo trong lượt này; CI GitHub Actions
  hiện không tự chạy Playwright.

## PR #4 · 2026-12-11 · done

- VERIFIED: đã merge [PR #4](https://github.com/khoavd18/hr-ats/pull/4) (`task/review-hardening-a-t49`
  `8302fdd` → `main` `e275e35`, merge commit lúc `2026-12-11T10:13:13Z`) theo xác nhận của người
  dùng, dựa trên CI [#48723428924](https://github.com/khoavd18/hr-ats/actions/runs/48723428924) xanh
  toàn bộ (`backend`: 2759 passed / 0 failed / 0 skipped gồm OCR Tesseract Linux `vie+eng` và toàn
  bộ ma trận phân quyền; `frontend`: 213 passed Vitest, 18/18 n8n contract tests, `next build` đạt).
- VERIFIED: chuyển trạng thái `T41`, `T44`, `T45`, `T46`, `T47`, `T48`, `T49` sang `done` (giữ
  `T42`, `T43` ở `todo`).
- VERIFIED: bổ sung hướng dẫn & checklist nghiệm thu staging/production tại
  `docs/go-live-checklist.md` và đồng bộ đường dẫn thư mục backup file CV riêng quyền `uid 1000`
  (`src/backend/var/storage-backups`) trong `docs/deploy.md`.

## Review & Hardening · Đợt A + T46–T49 · 2026-12-11 · review

- VERIFIED: thực hiện rà soát độc lập read-only toàn bộ diff `2e6217e..27c1d50` bằng 2 phiên
  chuyên biệt (Infra/Auth/Ops và Fullstack/Privacy), kết hợp chạy full frontend (**27/27 tệp,
  212/212 Vitest**), **18/18 Node n8n contract tests** và full backend trừ ma trận 982 ca
  (**1747 passed, 12 skipped OCR, 1 failed** do `test_cv_download_audit_overlaps_authenticated_undo_without_deadlock`
  dựng JWT trực tiếp thiếu `UserSession` sau T46).
- VERIFIED: trên nhánh `task/review-hardening-a-t49`, đã sửa lỗi test hồi quy nói trên cùng toàn
  bộ **3/3 `[BLOCKER]`** (niêm phong Encrypt-then-MAC `raw_token` trong Redis TTL ngắn + `GETDEL`,
  chỉ truyền `token_id` kèm `argsrepr` đã che và chặn `args`/`kwargs` trong `logging.py`; chặn
  ReDoS bậc hai dấu `•` bằng possessive bounded quantifier ở `anonymize.py`; chặn fail-closed
  `MST`/`BHXH`/`CMND` không dấu `:` kể cả chuỗi bắt đầu bằng `0` đã đổi sang `[PHONE]` và thẻ
  `BHYT` 15 ký tự), **11/11 `[MAJOR]`** (`THAY-BANG-` / mật khẩu Redis rỗng trong `config.py` &
  `preflight.py`; gỡ `env_file: .env.prod` khỏi `db`/`web`; healthcheck `worker` sang `CMD-SHELL`;
  sửa `SIGPIPE`/`pipefail` + staging restore ở `restore-storage.sh` và ghi nguyên tử `umask 077` ở
  `backup-storage.sh`; cooldown 60s/tài khoản, tách bucket rate limit và trần giờ cho email reset;
  đo `duration_ms` attempt HTTP cuối và loại `retry_http`/`retry_network` khỏi tổng kết AI; ẩn form
  `InterviewScorecard` khi đang tải/lỗi; phân loại kênh trên `raw_sender` trước khi cắt 254 ký tự;
  chuẩn hoá NFC trong `clean_job_subject()`; lọc `NOREPLY_SQL_PATTERN` + `limit(200)` trong
  `recover_intake()`; xử lý 4 ca rò bố cục CV VN) và các `[MINOR]` trọng yếu. Chi tiết đầy đủ ở
  `tasks/reviews/review-a-t49.md`.
- VERIFIED sau vá: `docker compose config --quiet` exit 0; smoke test `backup-storage.sh` /
  `restore-storage.sh` trong `debian:bookworm-slim` (`BACKUP_RESTORE_OK`, mode `600`); `ruff check`
  & `ruff format --check` (277 tệp); `mypy app` (137 tệp); `1 passed` ở test hồi quy deadlock;
  **441/441 passed** qua 14 tệp pytest backend trọng điểm; **55/55 passed** trên
  `test_permission_matrix.py` (6 route mới T46–T49 + OpenAPI inventory); frontend lint/typecheck,
  **30/30 Vitest** (7 tệp trọng điểm) và `next build` (**17/17 route**) đều đạt.
- NOT TESTED: chưa chạy lại trọn bộ ~1.748 ca backend và full 982 ca `test_permission_matrix.py`
  sau vòng vá (khuyến nghị đẩy nhánh lên remote để GitHub Actions CI chạy toàn bộ trên Linux kèm
  OCR Tesseract thật).

## T49 · 2026-12-10 · review

- VERIFIED: thêm `src/backend/app/email/sources.py` (`detect_inbound_channel`, `is_noreply_sender`,
  `clean_job_subject`) phân loại chặt 7 kênh (`topcv`, `vietnamworks`, `linkedin`, `itviec`,
  `careerviet` gồm cả `careerbuilder.vn`, `glints`, `direct_email`) theo khớp chính xác tên miền
  hoặc subdomain, chống giả mạo chuỗi con (`not-topcv.vn`, `topcv.vn.evil.invalid`).
- VERIFIED: migration additive `0021_inbound_channel` thêm cột `inbound_emails.channel`
  (`VARCHAR(24)`, mặc định `'direct_email'`, CHECK constraint 7 giá trị, có index);
  upgrade/downgrade/upgrade trên DB trống và `compare_metadata == []` đều đạt.
- VERIFIED: gắn vào `app/email/inbound.py`: lưu `channel` khi nạp thư, làm sạch tiền tố lặp
  (`Re:`, `Fwd:`, `FW:`, `Tr:`, `Chuyển tiếp:`) và thẻ `[TopCV]`/`[VietnamWorks]`/`[LinkedIn]`/
  `[ITviec]`/`[CareerViet]`/`[CareerBuilder]`/`[Glints]` trong `match_job()` khi không có mã
  `[JOB-XXXXXXXX]` (giữ quy tắc chỉ khớp một Job `open` duy nhất), và chặn gửi tự động
  `cv_received` tới địa chỉ nhận dạng `noreply`/`no-reply`/`do-not-reply`/`notifications`/
  `mailer-daemon`/`bounce`/`postmaster`. Khi purge T29, PII `from_email`/`subject`/`error` bị
  xoá trong khi cột danh mục `channel` được giữ nguyên.
- VERIFIED: báo cáo nháp `GET /api/v1/reports/sources?from=&to=` chỉ dành cho `admin`/`lead`
  (quyền `mailbox.view`, `Cache-Control: no-store`), từ chối 422 nếu gửi filter `recruiter_id`/
  `job_id`/`hiring_unit_id`, loại bản ghi có `deleted_at` và trả đủ 7 kênh (`processed`, `ignored`,
  `share`, `definition_status: "draft"`). UI thêm `InboundSourcesCard` tải lười trên `/reports`
  (chỉ hiện khi `team === true`, toàn bộ chữ qua `src/frontend/src/i18n/vi.ts`).
- VERIFIED: tăng cường `src/ai/hr_ats_ai/anonymize.py` cho bố cục CV TopCV/Canva/VietnamWorks:
  mở rộng nhãn metadata cá nhân (quốc tịch, quê quán, dân tộc, tôn giáo, chiều cao/cân nặng,
  người tham chiếu, tình trạng gia đình, facebook/zalo/linkedin/github/portfolio/website), hỗ trợ
  icon đầu dòng (`U+1F100–U+1FAFF`, loại dòng đứng riêng bắt đầu bằng icon sinh nhật/địa chỉ/giới
  tính), mở rộng tiêu đề phần chuyên môn, xử lý tiền tố tiêu đề `CV -`/`Resume:`/`TopCV -` mà
  không che mất chức danh trong thân CV, và chặn đóng sớm `CVPrivacyError` đối với nhãn `MST`/
  `mã số thuế`/`BHXH`/`BHYT`/`tax id`/`social insurance`/`health insurance` (không chặn nhầm câu
  mô tả kinh nghiệm thuế/bảo hiểm).
- VERIFIED: `ruff check`/`ruff format --check` (277 file; và kiểm tra lại `anonymize.py` sau khi
  mở rộng dải `_ICON` cho `U+1F194`), `mypy app` (137 source files); lượt chạy `test_database`,
  `test_inbound_email`, `test_inbound_sources`, `test_test_safety` đạt 42/42 (lượt đầu 216/217 chỉ
  trượt `🆔 CCCD: SYNTHETIC`), chạy lại `test_anonymize` (gồm 50 CV tổng hợp T06) +
  `test_cv_privacy_boundary` + `test_vn_sources_and_anonymize` đạt **175 passed**,
  `test_permission_matrix` lọc `report-sources or inventory` đạt **10 passed**; frontend
  `eslint`, `prettier --check`, `next typegen && tsc --noEmit`, 3 tệp Vitest (**16 passed**:
  `reports`, `inbound-sources-card`, `i18n-usage`) và `next build` (17/17 route) đều đạt.
- ASSUMED: giữ receipt tự động cho email cá nhân hợp lệ trích xuất từ CV sàn tuyển dụng và chỉ
  chặn địa chỉ nhận dạng `noreply`; báo cáo nguồn giữ `definition_status: draft` (xem
  `docs/specs/open-questions.md` #126).
- NOT TESTED: chưa thử IMAP thực tế từ TopCV/VietnamWorks/LinkedIn/ITviec/CareerViet/Glints,
  chưa chạy `T31` eval trên 100–200 CV thật đã ẩn danh, chưa chạy toàn bộ suite backend ~2000+ ca
  và Playwright E2E riêng cho thẻ `InboundSourcesCard`.

## T48 · 2026-12-10 · review

- VERIFIED: migration additive `0020_scorecards_rejections` bổ sung `applications.rejected_reason_code`
  (index, CHECK 6 mã chuẩn, backfill từ `rejected_reason` giữ tương thích ngược) và bảng
  `interview_scorecards` (duy nhất theo `(interview_id, reviewer_id)`, điểm tổng 1–5, khuyến nghị
  5 mức, `criteria_scores` JSONB mảng hoặc null). Upgrade/downgrade/upgrade trên DB trống và
  `compare_metadata == []` đều đạt (`7 passed`).
- VERIFIED: `GET /api/v1/interviews/{interview_id}/scorecards` và
  `PUT /api/v1/interviews/{interview_id}/scorecards/me` (`Cache-Control: no-store`), upsert nguyên
  tử bằng `on_conflict_do_update`, ghi `audit_log` chỉ chứa metadata (`interview.scorecard_saved`)
  không chứa nhận xét tự do. Trong `purge_candidate()` (T29), `criteria_scores`, `strengths` và
  `concerns` được xoá sạch; giữ lại số đếm/mã danh mục `rejected_reason_code`, `overall_score`,
  `recommendation`.
- VERIFIED: báo cáo nháp `GET /api/v1/reports/rejections` dùng lại `prepare()` và `_scope()` của
  T26, gắn `definition_status: "draft"` và điền đủ 6 mã chuẩn.
- VERIFIED: component tải lười tiếng Việt qua `vi.ts` gồm `InterviewScorecard` trong
  `profile-recruitment.tsx` và `RejectionReasonsCard` trong `reports.tsx`.
- VERIFIED: `ruff check`/`ruff format --check`, `mypy app` (136 file), `test_database.py` (7 ca),
  `test_scorecards_and_rejections.py` + `test_pipeline.py` (117 ca), `test_permission_matrix.py`
  lọc `scorecard or report-rejections or inventory` (28 ca), frontend `eslint`, `prettier --check`,
  `next typegen && tsc --noEmit`, 4 tệp Vitest (23/23 ca: `reports`, `profile-recruitment`,
  `interview-scorecard`, `i18n-usage`) và `next build` (17/17 route) đều đạt.
- ASSUMED: giữ định nghĩa phân bố lý do từ chối ở trạng thái `draft` và chọn thang điểm 1–5 cùng
  5 mức khuyến nghị (ghi ở `docs/specs/open-questions.md` #125).
- NOT TESTED: chưa chạy toàn bộ suite backend ~2000+ ca và Playwright E2E riêng cho phiếu đánh giá
  phỏng vấn / thẻ lý do từ chối.

## T47 · 2026-12-10 · review

- VERIFIED: migration additive `0019_llm_usage_events` thêm bảng `llm_usage_events` chỉ lưu
  metadata (`task`, `provider`, `model`, `outcome`, `input_tokens`, `output_tokens`, `duration_ms`,
  `job_id`), không lưu CV/prompt/PII. Upgrade/downgrade/upgrade trên DB trống và
  `compare_metadata == []` đều đạt.
- VERIFIED: bổ sung `capture_llm_usage()` trong `hr_ats_ai.llm` (kèm truyền context qua
  `ThreadPoolExecutor` ở `parse_cv`) và gắn vào cả 3 tác vụ AI (`process_cv_file`,
  `score_application`, `generate_draft`), ghi nhận cả lượt lỗi sau rollback savepoint.
- VERIFIED: `GET /api/v1/settings/operations?days=1..90` chỉ dành cho `admin` (`Cache-Control:
  no-store`), đọc độ sâu 3 queue Redis (`ai`, `email`, `default`) với fallback an toàn khi Redis
  lỗi, tổng hợp CV/email/webhook và mức dùng AI theo model & top 10 Job. Không gán cứng giá model:
  chỉ tính `estimated_cost_usd` khi cấu hình `LLM_INPUT_COST_PER_1M_USD` và
  `LLM_OUTPUT_COST_PER_1M_USD`.
- VERIFIED: tab `Giám sát hệ thống` chỉ hiện cho `admin` tại `/settings`, toàn bộ văn bản qua
  `vi.ts`, chọn kỳ 7/30/90 ngày và xử lý lỗi Redis/tải dữ liệu an toàn.
- VERIFIED: `ruff check`/`ruff format --check` (270 file), `mypy app` (135 source files),
  52 ca `test_database`/`test_cv_pipeline`/`test_scoring`/`test_operations`, 13 ca
  `test_operations` + `test_permission_matrix` (`operations-status` đủ 9 principal + OpenAPI
  inventory), frontend `lint`, `typecheck` và 20/20 Vitest tập trung (`operations-settings`,
  `i18n-usage`, `vi`, `account-security`, `auth-gate`) đều đạt.
- ASSUMED: quy tắc không tự điền đơn giá USD ghi ở `open-questions.md` #124.
- NOT TESTED: số liệu token/chi phí từ provider LLM thật và tải production.

## T46 · 2026-12-10 · review

- VERIFIED: migration additive `0018_sessions_password_reset` bổ sung `user_sessions` và
  `password_reset_tokens` nối sau `0017_report_approvals`; upgrade/downgrade/upgrade trên DB
  trống và `compare_metadata == []` đều đạt.
- VERIFIED: hỗ trợ đăng nhập nhiều thiết bị (tối đa 10 phiên/tài khoản, tự thu hồi phiên cũ nhất
  khi vượt hạn); JWT bắt buộc gắn `sid` và `sver`. Xoay refresh token độc lập theo từng phiên;
  phát hiện gửi lại refresh token cũ lập tức thu hồi phiên bị lộ mà không ảnh hưởng thiết bị khác.
  Đăng xuất thường chỉ huỷ phiên hiện tại; đổi mật khẩu, đặt lại mật khẩu, khoá 5 lần sai, đổi
  quyền/vô hiệu hoá và `POST /auth/logout-all` thu hồi toàn bộ phiên.
- VERIFIED: quên mật khẩu `POST /auth/forgot-password` (chống dò email, luôn 202, rate limit
  10/phút/client, chỉ lưu HMAC-SHA256 hiệu lực 30 phút, gửi email nền qua queue `email` không ghi
  token/email vào log) và `POST /auth/reset-password` (gỡ khoá, vô hiệu token cũ, thu hồi toàn bộ
  phiên, ghi `audit_log`).
- VERIFIED: `POST /users/{id}/reset-password` chỉ admin + CSRF, chặn tự đặt lại cho chính mình
  (409 `SELF_PASSWORD_RESET`), gỡ khoá, thu hồi phiên/token cũ và ghi `audit_log`; đã đưa vào
  ma trận phân quyền `test_permission_matrix.py`.
- VERIFIED: giao diện tiếng Việt qua `vi.ts` gồm `/forgot-password`, `/reset-password` (tự xoá
  token khỏi thanh địa chỉ), `/account` (đổi mật khẩu + quản lý/đăng xuất thiết bị cho mọi vai trò)
  và nút Đặt lại mật khẩu trong Cài đặt → Người dùng.
- VERIFIED: `ruff check`/`ruff format --check` (264 file), `mypy app` (131 source files),
  `test_database` + `test_users` + `test_security_hardening` + `test_celery_app` +
  `test_production_config` + `test_preflight`, `test_auth` + toàn bộ `test_permission_matrix`
  (**968 passed**), frontend `lint`, `typecheck`, **207/207 Vitest** (gồm `i18n-usage.test.ts` và
  `account-security.test.tsx`) và `next build` (17/17 route) đều đạt.
- ASSUMED: giới hạn 10 phiên/tài khoản, TTL 30 phút và rate limit 10/phút ghi ở `open-questions.md` #123.
- NOT TESTED: SMTP gửi email quên mật khẩu thật và Playwright E2E riêng cho trang `/account`/`/reset-password`.

## Đợt A · Production Readiness · 2026-12-10 · review

- VERIFIED: sửa 3 lỗi cấu hình production:
  1. Healthcheck ở `src/backend/Dockerfile`, `docker-compose.prod.yml`, `caddy/Caddyfile`
     và `docs/deploy.md` chuyển từ `/health` (404) sang `/api/v1/health` khớp FastAPI.
  2. `src/backend/Dockerfile` thêm `ARG INSTALL_LOCAL_EMBEDDING=false` (cài `--extra
     local-embedding` khi `true`) và `docker-compose.prod.yml` bật mặc định `true`,
     mount volume `ai_models:/app/src/ai/var/models` và tham số hóa `API_WORKERS`/`WORKER_CONCURRENCY`.
  3. `caddy/Caddyfile` mở `max_size 501MiB` riêng cho `POST /api/v1/cv-files` (khớp
     `MAX_BATCH_BYTES` của `upload_parser.py`) và giữ giới hạn `20MiB` cho mọi route khác.
- VERIFIED: gia cố hạ tầng và sao lưu production: bật `REDIS_PASSWORD` (`--requirepass` +
  healthcheck `REDISCLI_AUTH`), thay `--forwarded-allow-ips "*"` bằng `TRUSTED_PROXY_IPS`,
  thêm `no-new-privileges:true`, mount volume `beat_data:/app/src/backend/var/beat`,
  thay model placeholder `claude-haiku-5-5` trong `.env.prod.example`, bổ sung
  `backup-storage.sh`/`restore-storage.sh` (kiểm path traversal và symlink/hardlink) và
  CLI `app.scripts.preflight` kiểm cấu hình/extension/Alembic/Redis không lộ secret.
- VERIFIED: cập nhật `.github/workflows/ci.yml` chạy đủ cả `calendar.test.cjs` và
  `report.test.cjs`. Thêm `tests/unit/test_production_config.py` và `tests/unit/test_preflight.py`.
- VERIFIED: Ruff check/format (262 file), mypy (130 source files), 43 pytest tập trung
  (config/prod/preflight/system/hardening), 18/18 Node n8n contract tests, frontend
  lint + typecheck, `docker compose config --quiet` (cả prod và overlay automation),
  `caddy:2-alpine` validate cả `Caddyfile` và `automation.Caddyfile`, `preflight` chạy thật
  trên PostgreSQL/Redis local, và kiểm thử `backup-storage.sh`/`restore-storage.sh` (kể cả
  chặn symlink) trong container `debian:bookworm-slim`.
- ASSUMED: các giá trị kỹ thuật mặc định `API_WORKERS=2`, `WORKER_CONCURRENCY=2`,
  `KEEP_DAYS=14` ghi tại `docs/specs/open-questions.md` #122.
- NOT TESTED: build image Docker mới với `INSTALL_LOCAL_EMBEDDING=true`, LLM/SMTP/IMAP/Telegram/Google
  Calendar thật, tải production và review/CI/merge về `main`. Giữ thay đổi trên working tree
  chờ người dùng xác nhận commit/merge và chọn phạm vi Đợt B.

## T45 · 2026-12-10 · review

- VERIFIED: người dùng duyệt T45. Lịch 18:00 hằng ngày/08:30 thứ Hai chỉ tạo
  nháp; một snapshot cho mỗi loại/kỳ. AI nhận đúng bảy tổng số nguyên, dùng
  nhận xét trung tính được kiểm với snapshot; không có tên, CV, liên hệ hoặc
  định nghĩa KPI mới. Quản lý kiểm tra, sửa nhận xét, chọn đích và xác nhận gửi.
- VERIFIED: tám API quản lý và hai API dịch vụ, kiểm revision, bản đã duyệt
  bất biến, approve lặp cùng đích không tạo lượt gửi mới. Email kiểm lại quyền;
  W4 dùng `report.approved`, scope `reports:deliver`, claim trước Telegram và
  receipt sau gửi. Trạng thái không chắc chắn cần kiểm tra, không tự gửi lại.
  Migration `0017_report_approvals` nối sau 0016; không sửa migration lịch sử.
- VERIFIED: email queued được phục hồi khi duyệt lặp hoặc Beat mỗi 60 giây,
  tối đa 10 báo cáo đã duyệt mỗi lượt; worker giữ checkpoint chống gửi lặp.
  Rà soát độc lập sửa race receipt/timeout, lock Event → Delivery khi retry
  và khoảng trống commit/publish. Không tự retry trạng thái uncertain.
- VERIFIED: bộ backend nền 2.567 pass/1 CLI timeout/12 OCR skip. Nhóm cuối
  gồm 98 ca báo cáo/delivery/scheduler/Celery đều đạt, gồm CLI đó và các ca
  race/phục hồi mới; không sửa timeout CLI hoặc assertion. Trước đó 7 kiểm tra
  DB/schema và 92 ca quyền/inventory đạt. Không chạy lại toàn bộ suite sau
  các sửa cuối; xem phạm vi cụ thể trong biên bản bàn giao.
- VERIFIED: 201 Vitest, 20/20 Playwright không retry, 18 Node và 11 ca thực thi
  W4 trên n8n cô lập với ATS/Telegram giả đạt. Ruff/format 260 file, mypy
  129 source files và frontend lint/typecheck/build đạt. README có mô tả CV,
  kịch bản demo và ảnh thật từ kiểm thử. Các fixture HTTP dùng cổng cao an toàn
  với Node fetch; đã sửa giả định phân trang và đồng bộ/budget của test cũ.
- NOT TESTED: provider LLM/SMTP/Telegram/Google thật, tải production, triển khai
  doanh nghiệp và CI/review độc lập trên remote. Giữ trạng thái `review` đến
  khi duyệt/merge. [Biên bản và giới hạn](../docs/releases/ai-report-approval-2026-12-10.md)
  · [Hợp đồng](../docs/specs/11-ai-report-approval.md).

## T41/T44 · 2026-12-06 · review

T41 kết nối Google thật (yêu cầu tiếp theo): VERIFIED — chuẩn bị n8n named volume,
callback localhost:35678, bridge nội bộ và API/DB CV giả riêng; W3 đã gắn credential
riêng, endpoint ATS giữ tắt. Chờ người dùng tự cấp Google OAuth và lưu Calendar ID;
chưa xác nhận tạo/đổi/hủy trên Google thật. Hướng dẫn: `docs/google-calendar-live.md`.

VERIFIED 2026-12-08: khởi động lại ATS/n8n và các dependency local; health HTTP
200, bridge/HMAC/ACK/sai chữ ký đạt. Gia hạn token ATS cùng scope do token cũ hết
hạn; không thay Google credential. Đã chuẩn bị helper kiểm thử live có guard
fixture/CSRF/UUID và lưu bằng chứng an toàn. Chờ chủ tài khoản nhập Client ID,
cấp OAuth và Calendar ID lịch thử; Google tạo/đổi/hủy vẫn NOT TESTED.

- VERIFIED: người dùng duyệt gói Google Calendar và CV cần kiểm tra với CV giả.
  Giữ stack, các kiểm soát AppSec và workflow cố định; không dùng multi-agent.
- VERIFIED: hai migration mới 0015/0016; không sửa 0001–0014. Chỉ DB thử cô lập
  được migrate; không triển khai production hoặc gửi dữ liệu ra Google thật.
- VERIFIED: quyền 8 API mới được đưa vào đủ 9 principal của ma trận bắt buộc;
  nhóm API lịch/CV/privacy 59 ca đạt. 10 Node contract, 182 Vitest, 19 Playwright,
  lint/typecheck/build và npm audit 0 vulnerabilities đạt. 12 OCR thật và CLI
  FakeLLM 300/300 trên Linux không mạng đạt, không đồng nhất với chất lượng AI thật.
- VERIFIED: toàn bộ backend trên mã cuối **2349 passed, 12 skipped** trong
  970,63 giây. Cả 12 ca skip do thiếu Tesseract trên Windows đã đạt trong Linux;
  1 deprecation warning Starlette/httpx hiện hữu được giữ nguyên.
- VERIFIED: n8n 2.49.7 cô lập nạp/publish đủ năm workflow; W3 HMAC/ACK/sai chữ
  ký/timestamp cũ đạt. Bản demo có 2 CV cần kiểm tra và lịch Google mô phỏng.
- NOT TESTED: Google OAuth/tài khoản thật, LLM/SMTP/Telegram bên ngoài, tải
  production và CI/review độc lập. Chưa merge/push. Contract/spec và danh sách
  file, lệnh, bằng chứng ở `docs/releases/upgrade-cv-review-calendar-2026-12-06.md`.

## AppSec Phase 2 · 2026-12-06 · review

- VERIFIED: khắc phục H1–H3, M1, L1 trong phạm vi người dùng duyệt; giữ nguyên
  migration đã áp dụng. Không đổi trạng thái các task đã merge.
- VERIFIED: frontend lint/typecheck/build, 173 Vitest, audit 0 vulnerabilities;
  backend Ruff/mypy, nhóm hồi quy và 12 ca OCR trên Linux đạt; n8n 2.49.7 chạy
  bốn workflow cô lập với Telegram giả và kiểm HMAC/ACK/replay đạt.
- VERIFIED: backend toàn bộ 2244 passed/12 skipped (745,24 giây); 12 ca skip
  OCR trên Windows đều đạt khi chạy riêng trên Linux. Chi tiết và danh sách file:
  `docs/security/remediation-2026-12-06.md`. Chưa review/merge thay đổi này.

## T34 · 2026-11-25 · Hồi quy kiểm thử webhook n8n

- VERIFIED: [CI trên `main`](https://github.com/khoavd18/hr-ats/actions/runs/44769531392)
  lỗi ở bước đọc kết quả của test tích hợp webhook. Tái hiện cùng lỗi bằng
  `denied_join_result()` khi chạy test trên PostgreSQL cục bộ.
- VERIFIED: `tests/api/test_overdue_webhook.py` chạy tác vụ đã đăng ký bằng
  `apply(throw=True)` trong điều kiện Celery chặn chờ kết quả. Ca lỗi đạt sau sửa
  và vẫn đối chiếu payload, quyền tài khoản, trạng thái gửi và số lần gửi.
- VERIFIED: 75 ca webhook, cơ sở dữ liệu, việc cần làm, lịch Celery và cấu hình
  chạy đạt. Ruff check, Ruff format check và mypy cũng đạt.
- NOT TESTED: CI của bản sửa và lần gửi qua workflow n8n tới chat Telegram.
  Phép thử này dùng dữ liệu giả và receiver HTTP trên loopback.

## Tổ chức lại cấu trúc repo · 2026-11-20

- VERIFIED: chuyển API, web và mã AI sang `src/backend/`, `src/frontend/` và
  `src/ai/`. Cập nhật luồng chạy local, CI, Docker Compose và hướng dẫn triển khai.
- VERIFIED: bỏ `.agents/`, `.claude/`, các file giữ chỗ và 121 file CV mẫu sinh sẵn
  khỏi cây Git mới. Số file được theo dõi giảm từ 681 còn 477. Skill vẫn dùng được
  từ bộ cài cục bộ.
- VERIFIED: checkout sạch qua 38 ca pytest kiểm cấu hình và tự sinh lại bộ CV mẫu.
  Cả 121 checksum khớp bộ gốc. Báo cáo, dữ liệu AI, backup, build, log và ảnh E2E
  dùng thư mục của thành phần tương ứng.
- VERIFIED: Ruff, mypy, lint và typecheck frontend, Vitest 172/172 và build Next.js
  chạy đạt. Build cả hai Docker image, kiểm Compose dev/prod, lệnh Alembic sinh SQL
  đến head, OCR tiếng Việt trong image backend và trang đăng nhập standalone.
- VERIFIED: `uv run python ../frontend/scripts/test_e2e.py --runs 1` đạt 16/16
  trong 93,2 giây. Hai ca kéo thả đồng bộ thao tác với trạng thái nút và vị trí
  cột đích. Lượt kiểm thử lưu 23 ảnh dưới `src/frontend/test-results/`.
- VERIFIED: `uv run --frozen pytest -q` đạt 2017 ca. Máy Windows bỏ qua 12
  ca OCR do thiếu Tesseract. Smoke OCR tiếng Việt chạy đạt trong image Linux.
- VERIFIED: chuyển 45 file storage hiện có trên máy dev sang
  `src/backend/var/storage/`. README ghi cách nâng cấp kho local, hướng dẫn triển
  khai ghi đường dẫn volume và backup.
- NOT TESTED: CI trên GitHub và rollout production. Nhánh refactor thực hiện tại
  máy cục bộ.

## T34 · 2026-11-20 · done

- ASSUMED: gửi mỗi ngày lúc 8:00 giờ Việt Nam cho một tài khoản được chọn.
  Việc quá hạn gồm `todo` và `doing` có hạn trước thời điểm chụp số đếm.
- VERIFIED: migration `0011_overdue_webhook` đã chạy trên PostgreSQL dev
  mới. Ruff check/format, mypy và `uv audit --locked` đạt.
- VERIFIED: Redis và Celery worker thật chạy hai tác vụ trên PostgreSQL
  tạm, đếm 1 việc quá hạn và ghi nhận HTTP ACK từ receiver loopback.
- VERIFIED: workflow n8n local đã publish bản phản hồi JSON lấy ID từ
  node Webhook sau khi gửi Telegram.
- VERIFIED: workflow đang publish từ chối POST thiếu Header Auth (403).
  Phép thử Celery/Redis với dữ liệu giả, một việc quá hạn và một việc còn
  hạn, nhận HTTP 200 với đúng ID từ workflow sau node Telegram. Worker ghi
  nhận bản nhắc đã gửi trên DB tạm.
- VERIFIED: 74 ca nhắc việc, webhook, migration, cấu hình và lịch Celery
  chạy đạt trong lượt kiểm thử tập trung.
- VERIFIED: `uv run pytest -q` hoàn tất. 2016 ca đạt, 12 ca OCR bỏ qua
  vì máy Windows chưa cài Tesseract.
- VERIFIED: review độc lập phát hiện bản nhắc cũ có thể được gửi sau nửa đêm.
  Sửa điều kiện gửi theo ngày Việt Nam và bổ sung kiểm thử mốc 00:00.
  Chạy lại 75 test tập trung, Ruff và mypy đều đạt. Xem [review T34](reviews/T34.md).
- VERIFIED: [CI của commit b20bd45](https://github.com/khoavd18/hr-ats/actions/runs/44735416698)
  đạt cả backend và frontend, với 2029 ca backend đạt gồm OCR. Merge vào
  `main` tại commit `b998839`.
- NOT TESTED: lịch định kỳ với tài khoản ATS của người dùng. Cần chọn
  tài khoản và bật cấu hình theo spec 09.

## T33 · 2026-11-19 · done

- VERIFIED: review độc lập xác nhận bản sửa khoá PostgreSQL. Đã xử lý F1 về
  fixture Playwright mặc định và kiểm lại toàn bộ 16 ca, ba lượt liên tiếp.
- VERIFIED: CI backend/frontend của commit 5920abe đạt
  ([run 44549079502](https://github.com/khoavd18/hr-ats/actions/runs/44549079502)).
  Định dạng bốn file T31 trong commit riêng để khôi phục cổng Ruff.
- Đã merge vào main. Xem `tasks/reviews/T33.md`.

## T33 · 2026-11-19 · review

- VERIFIED: `frontend/e2e/t33-regression.spec.ts` thực hiện đủ tám bước với
  dữ liệu giả trên cùng Job, kiểm ba thư tại Mailpit (gồm lịch .ics), việc
  do Celery tạo, KPI, xoá hồ sơ và quyền recruiter khác.
- VERIFIED: `uv run python ../scripts/test_e2e.py` chạy toàn bộ 16 ca ba lượt,
  không retry, lần lượt 97,8 s, 86,6 s và 82,3 s. Mỗi lượt dùng DB/storage
  tạm mới, migrate và seed lại. Kiểm tra sau lượt cuối không còn DB fixture.
- VERIFIED: Playwright phát hiện deadlock khi tải CV ghi audit đồng thời với
  hoàn tác. Kiểm thử PostgreSQL ở `tests/test_privacy_review_regressions.py`
  tái hiện trước sửa và pass sau khi đổi khoá User sang `FOR NO KEY UPDATE`.
- VERIFIED: `uv run pytest -q --tb=short` trên PostgreSQL/Redis local:
  2.004 pass, 12 skip OCR do thiếu Tesseract trên Windows, 1 cảnh báo
  Starlette có sẵn. Log: `var/t33-backend-pytest.log`.
- VERIFIED: production build, 172 Vitest, lint/typecheck frontend, mypy và Ruff
  cho các file thay đổi đều pass. Ruff format toàn repo báo bốn file T31 có
  sẵn trên main cần định dạng lại.
- Đã bổ sung lệnh chạy vào README và cập nhật spec 07/08. Chờ review độc lập
  và merge trước khi chuyển trạng thái sang done.

## T30 · 2026-11-10 · review · Fix round 1

- VERIFIED: theo `tasks/_fix.md`, giữ nhánh `task/T30-security-hardening`.
  F1: hỗ trợ lại API `/api/v1` qua CSP `connect-src 'self'`; vẫn kiểm giao thức
  HTTP(S)/credentials với URL tuyệt đối. Ba regression URL tương đối fail trước
  sửa, toàn bộ 11 test CSP pass sau sửa; bộ nạp production config Next cũng pass.
- VERIFIED: F2 khôi phục đơn vị tuyển riêng và ID trả về trong E2E T25; file này
  khớp `main`, không đổi assertion báo cáo. SQL chỉ đọc sau E2E xác nhận đơn vị
  báo cáo có 2 CV/0 CV từ T25, đơn vị T25 có 1 CV và ID riêng.
- VERIFIED: `npm.cmd test` (VITEST_MAX_WORKERS=2) **172 passed**;
  `npm.cmd run lint`, `npm.cmd run typecheck`, `npm.cmd run build` pass;
  `npx.cmd playwright test --workers=2` **15 passed** với API thật, production
  web, fake AI và Mailpit local. `git diff --check` pass.
- VERIFIED: fixture chạy migration trên DB tạm; đã dừng API/web và dọn đúng
  DB/storage của lượt chạy. Không thay đổi backend/schema/dependency, không
  chạy lại bộ backend trong vòng sửa này. NOT TESTED: proxy/TLS production.
- Xem `tasks/reviews/T30.md`, mục `Fix round 1`, để biết lệnh và bằng chứng.
  Giữ `review`; chờ review độc lập, CI và merge trước khi chuyển `done`.
- VERIFIED: `git add` để commit `T30: fix review findings` bị sandbox chặn
  `.git/index.lock` (Permission denied). Theo ngoại lệ `tasks/_fix.md`, giữ
  thay đổi trong working tree trên task branch cho runner commit.

## T30 · 2026-11-10 · review

VERIFIED: theo `tasks/_implement.md`; T29 done, nhánh
`task/T30-security-hardening`, baseline `ae63ab2`. Áp dụng secure-code-review,
backend-api-engineer, software-testing và frontend-engineer. Chỉ T30; không đổi
schema, stack hoặc KPI. Giữ các file runtime có sẵn trong backend/var và thêm
gitignore; không xoá dữ liệu hay volume.

- VERIFIED: inventory spec 07 gồm 78 ca × 8 trạng thái (624 kiểm tra) và một
  test đối chiếu OpenAPI; dùng JWT/CSRF, membership và PostgreSQL thật. Bao
  owner/member/ngoài scope/thu hồi/inactive/anonymous, dữ liệu trả về có scope,
  kiểm tác dụng phụ cụ thể và queue khi bị từ chối.
- VERIFIED: pipeline HTTP upload → extract/parse → ẩn danh → embedding/score →
  đọc/download chạy với fake providers; log qua formatter/filter production
  không có tên/email/SĐT mẫu, prompt scoring và embedding chỉ có nội dung ẩn danh.
- VERIFIED: CSP/nosniff/no-referrer trên API/web gồm lỗi/preflight; Lua Redis
  nguyên tử với key HMAC/TTL, login 30 và upload 20 mỗi phút, 429/Retry-After,
  Redis lỗi trả 503. Multipart giới hạn luồng 501 MiB, header part 16 KiB và
  spool mỗi file 10 MiB+1 byte; giữ lỗi từng file, thêm 413 có thông báo Việt.
- VERIFIED: sửa hai ghi chú T24: IMAP_SIZE_READ_FAILED riêng; recovery lọc
  thiếu email/hồ sơ không eligible, kiểm >100 bản ghi và HR bổ sung email sau đó.
- VERIFIED: báo cáo `docs/security/review-2026-11-10.md` ghi hai finding High đã
  xử lý (upload không có giới hạn trước spool và Pillow PNG EXIF). Nâng riêng
  Pillow 13.0.0; audit runtime 61 package và npm đều không còn advisory đã biết.
  Không thêm thư viện runtime; review độc lập vẫn chờ phiên riêng.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Bộ test quyền pass | VERIFIED: đạt | 625 ca trong `test_permission_matrix.py`, gồm inventory; nằm trong full suite. |
| Không còn finding mức cao chưa xử lý | VERIFIED: đạt trong phạm vi tự review | Báo cáo bảo mật H1/H2 FIXED, regression upload/extraction và dependency audit sau sửa. |

### Kiểm chứng

| Lệnh | Kết quả |
|---|---|
| `uv run pytest` | 1991 passed, 12 skipped, 1 warning; 1291.95s. Skip T08 do thiếu Tesseract; exit 0. |
| Focused matrix/log/rate | 633 passed. |
| Bài đánh giá T12 + HTTP hardening + rate limit | 16 passed sau khi đặt quota riêng cho bài tải 50 CV. |
| `uv run ruff check .`, `uv run ruff format --check .` | Pass; 203 file đúng format. |
| `uv run mypy app`, `uv run alembic upgrade head` | Pass; mypy 122 source file; không có migration mới. |
| `npm test` | 163 passed. |
| `npm run lint`, `npm run typecheck`, `npm run build` | Pass. |
| `npx playwright test --workers=2` | 15 passed với API thật, web production, chỉ localhost; gồm header/CSP và các workflow cũ. |
| `uvx pip-audit --no-deps --disable-pip -r ../var/t30-requirements.txt`, `npm audit --json` | Exit 0 sau nâng Pillow; không có lỗ hổng đã biết trong phạm vi audit. |

VERIFIED: lượt full đầu phát hiện bài T12 tải 50 CV nhận 429 với mặc định mới
20/phút. Chỉ bài đánh giá đó dùng cấu hình quota 50, vẫn chạy Redis limiter thật;
không sửa ngưỡng chấm điểm, không bỏ test hoặc tắt kiểm soát. Lượt cuối ghi trong
bảng trên. Log kiểm chứng ở var/ (gitignored).

VERIFIED: PostgreSQL/Redis/Mailpit local qua Docker Desktop; Windows giữ cổng
5432/1025 nên dùng Compose override gitignored ở var/t30-compose.yml, cổng DB
15432 và SMTP 11025, giữ volume. UV_CACHE_DIR dùng var/uv-cache. Các fixture DB
và provider giả giữ nguyên nguyên tắc không gọi mạng ngoài. Các server browser
fixture/web đã dừng sau E2E; không dừng DB/Redis dùng chung.

ASSUMED: mặc định hạn mức/CSP và giới hạn multipart ghi câu hỏi #111–#113; nâng
Pillow theo advisory ghi #114. NOT TESTED: OCR thật trên Windows thiếu Tesseract
(12 skip T08 có sẵn), production proxy/TLS/tải lớn/provider thật; CI Linux cần
kiểm OCR. CSP cơ bản còn unsafe-inline; proxy chỉ tin nguồn cấu hình rõ ràng.
Không coi tự review này là chứng nhận an toàn production.

VERIFIED: đã thử stage để commit
`T30: harden permissions, uploads, rate limits and security headers`, nhưng
sandbox từ chối `.git/index.lock` (Permission denied). Theo ngoại lệ workflow,
giữ mọi thay đổi trên task branch để runner commit; chưa commit/merge/push.
Chờ Review T30 độc lập, CI và merge; chỉ sau đó mới chuyển `done`.

## T29 · 2026-11-10 · review · Fix round 1

VERIFIED: theo `tasks/_fix.md`, giữ nhánh
`task/T29-consent-retention-data-requests`; review có sẵn và chưa được Git theo
dõi được giữ nguyên, chỉ thêm Fix round 1. Áp dụng backend-api-engineer,
software-testing và secure-code-review; không đổi schema/dependency/UI/KPI.

- F1 — fixed: purge và producer nhắc việc giữ chung advisory transaction lock
  250026 từ trước lúc đọc task/lấy child lock đến commit; producer đến sau kiểm
  eligibility hiện tại. Test hai session dừng sau render chứng minh không còn
  snapshot PII khi cả hai xong, replay không tạo lại.
- F2 — fixed: helper khoá Candidate trước Application cho rescore/stage/undo/
  worker. Identity thay đổi thì rollback savepoint rồi đọc/khoá lại; freeze
  được kiểm trước khi lấy child lock. Bốn ca merge/writer, hai ca merge thắng
  trước khoá, một ca purge đang giữ child lock kiểm không deadlock/ghi lại PII.
- F3 — fixed: 409 DATA_REQUEST_OPEN chặn merge khi nguồn hoặc đích có yêu cầu
  xoá đang open, kiểm dưới Candidate lock chung với create_request. Giữ đúng
  đối tượng xác nhận và lịch sử; test API/service và cạnh tranh request/merge.
  Contract/lock/test cập nhật spec 03/07/08, mặc định ghi câu hỏi #109.
- VERIFIED: bảy ca tái hiện ban đầu fail trước sửa và pass sau sửa. Bộ liên
  quan `uv run pytest -p no:cacheprovider tests/test_privacy_review_regressions.py
  tests/api/test_privacy.py tests/api/test_scoring.py tests/api/test_pipeline.py
  tests/api/test_cv_bank.py -q --tb=short`: **197 passed**, gồm 14 ca mới.
- VERIFIED: lượt cuối `uv run pytest -p no:cacheprovider`: **1332 passed,
  12 skipped**, 438.13s. Skip T08 có sẵn vì thiếu Tesseract; giữ nguyên điều kiện.
  Gồm toàn bộ test KPI/purge, migration/schema/rollback, phân quyền và concurrency.
- VERIFIED: Ruff check/format (192 files), mypy (117 files), Alembic upgrade
  head trên hr_ats_test đạt. Dùng UV_CACHE_DIR trong backend/var, UV_OFFLINE=1,
  PYTHONDONTWRITEBYTECODE=1; không đổi/skip test, chỉ tắt cache pytest.
- VERIFIED: tự rà quyền, lock/rollback, freeze và snapshot/request/audit.
  NOT TESTED: pip-audit chưa cài; frontend/E2E không chạy lại trong vòng fix
  vì không sửa UI. Giữ yêu cầu review độc lập và CI trước khi merge/done.
- VERIFIED: `git diff --check` sạch. Đã thử stage để commit
  `T29: fix review findings`, nhưng sandbox chặn `.git/index.lock` (Permission
  denied). Theo ngoại lệ `tasks/_fix.md`, giữ mọi thay đổi trên task branch
  cho runner commit; chưa commit/merge/push.

## T29 · 2026-11-10 · review

VERIFIED: theo `tasks/_implement.md`; T18 done, working tree sạch khi bắt đầu,
nhánh `task/T29-consent-retention-data-requests`. Áp dụng backend-api-engineer,
database-engineer, frontend-engineer, software-testing và secure-code-review.
Chỉ T29, không thêm dependency, không đổi công thức/population KPI.

- VERIFIED: migration 0009 thêm data_requests, các mốc expired/pending/purged,
  nullable personal content và audit actor hệ thống. Trigger search đặt SQL NULL
  khi freeze; downgrade từ chối khi đã có lịch sử privacy, không dựng lại PII.
- VERIFIED: API consent cần timestamp offset và bằng chứng; ghi nhận đơn thuần
  không kéo dài hạn. Admin gia hạn một năm bằng đồng ý mới. Settings retention,
  data requests và audit chỉ admin, có phân trang/lọc, auth/CSRF và no-store.
- VERIFIED: Beat 02:00 giờ Việt Nam đánh dấu hết hạn, purge từ hạn +30 ngày.
  Freeze commit trước Storage; Storage lỗi giữ khoá truy cập, retry/Beat phục hồi
  yêu cầu open. Xoá mọi file/alias gộp, contact/text/vector/search, ghi chú/AI/
  email/Task và metadata inbox liên kết; giữ fact/stage/verdict và deleted_at của
  dữ liệu đếm KPI. Audit candidate.purge chỉ sau hoàn tất, replay không ghi trùng.
- VERIFIED: giao diện Việt trong drawer và Cài đặt > Lưu trữ dữ liệu; ghi consent,
  gia hạn, tạo yêu cầu, xem trước/xác nhận xoá và audit theo người/hành động/hệ
  thống. Trạng thái chờ/lỗi/huỷ giữ dữ liệu form; không tự xoá chỉ vì tạo yêu cầu.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Sau purge không còn file Storage và mọi trường cá nhân là null; số lượng KPI cũ vẫn đúng | VERIFIED — met | `test_purge_erases_storage_and_sql_nulls_preserving_all_kpis`: LocalStorage thật, PostgreSQL IS NULL gồm JSON/vector/search, đối chiếu toàn bộ báo cáo T26 trước/sau. E2E T29 kiểm download 404 và KPI Job không đổi. |

### Xác minh và tự review

- VERIFIED: `uv run pytest`: **1316 passed, 12 skipped**, 369.94s. Các skip
  T08 do thiếu Tesseract giữ nguyên. Sau lượt đầy đủ, bổ sung regression inbox
  có/chưa có Candidate và worker parse đến muộn; kiểm lại các nhóm liên quan
  bằng các lệnh bên dưới. Warning cache pytest/Starlette có sẵn, không lỗi test.
- VERIFIED: `uv run pytest tests/api/test_privacy.py tests/api/test_inbound_email.py
  tests/test_privacy_concurrency.py -q`: **45 passed** sau sửa thứ tự dọn inbox.
- VERIFIED: lượt cuối `uv run pytest tests/api/test_cv_worker.py
  tests/api/test_cv_pipeline.py tests/api/test_privacy.py
  tests/test_privacy_concurrency.py -q`: **50 passed**. `uv run ruff check .`,
  `uv run ruff format --check .` (191 files), `uv run mypy app` (117 source
  files): pass.
- VERIFIED: `npm test` với VITEST_MAX_WORKERS=2: **156 passed**.
  `npm run lint`, `npm run typecheck`, `npm run build`: pass.
- VERIFIED: `npx playwright test` đã chạy; các lần đầu lộ locator auth trùng
  navigation/overview và phím Kanban gửi trước cập nhật UI. Giới hạn đúng
  navigation, chờ aria-pressed/thông báo từng cột, không bỏ assertion hoặc tăng
  timeout. Fixture sạch + production web, `npx playwright test --workers=2`:
  **14 passed**, 44.2s. Ảnh var/t29-retention.png và t29-audit.png đã xem: tiếng
  Việt đọc rõ, 1280px không overflow/lỗi JavaScript.
- VERIFIED: `uv run alembic upgrade head`: pass. Bộ database **7 passed** gồm
  upgrade/downgrade/upgrade DB tạm và compare_metadata; test riêng từ chối
  downgrade khi có privacy history. Không purge/downgrade DB dev thật.
- VERIFIED: tự rà quyền, CSRF, SQL parameterization, nội dung log/audit, alias,
  lỗi Storage/retry, giao dịch/concurrency và tương thích T12/T16. Sửa lỗi đọc
  metadata inbox sau khi đã dọn Activity (regression tái hiện fail trước sửa),
  giữ xử lý scoring cũ cho expired/merged, chặn worker muộn ghi lại PII.
- VERIFIED: `git diff --check` sạch; kiểm chuỗi UTF-8 không có dấu lỗi encoding.
  API/schema/chính sách/test đã cập nhật tại spec 02/03/07/08.
- VERIFIED: đã thử `git add` để commit `T29: add consent retention and erasure
  workflows`; sandbox từ chối tạo `.git/index.lock` (Permission denied).
  Theo ngoại lệ workflow, giữ thay đổi trong working tree trên nhánh task cho
  runner commit; chưa commit/merge/push. Server API/browser fixture đã dừng và
  dọn đúng DB/storage tạm của lượt test; PostgreSQL/Redis dev được giữ nguyên.

ASSUMED: các mặc định nhỏ tại open-questions #105–#108. NOT TESTED: S3
versioning, xoá backup, thời gian migration ở quy mô production và pháp lý
triển khai thật; metadata thư forward legacy cần rà trước rollout. Không dùng
CV thật hay provider ngoài. T29 chờ review độc lập, CI và merge; chưa done.

## T28 · 2026-11-09 · review

VERIFIED: theo `tasks/_implement.md`; T23/T26 done, working tree sạch lúc bắt
đầu, đã ở nhánh `task/T28-scheduled-report-emails`. Áp dụng backend-api-engineer,
software-testing và tự rà secure-code-review. Chỉ triển khai T28, không đổi
schema/API/định nghĩa KPI/dependency/frontend hoặc mẫu email cần HR xác nhận.

- VERIFIED: `app/reports/scheduled.py` dựng bảng HTML từ queries T26 và roster
  nhóm. Ngày hiện tại, tuần thứ Hai–Chủ nhật vừa kết thúc và cột so tuần trước
  nữa; 13 nhóm KPI, bản nháp, null/zero, mẫu số, phí thiếu và thời điểm Việt Nam.
  Top 5 Job dùng chung query population với overdue KPI, deadline/UUID ổn định;
  không giả lập trạng thái trễ hạn lịch sử. Tên/URL escape, link `/reports`.
- VERIFIED: `app/workers/reports.py`, Beat 18:00 hằng ngày và 08:30 thứ Hai,
  timezone Asia/Ho_Chi_Minh, queue default → sender queue email. Chỉ lead/admin
  active; ID tất định user/loại/kỳ, advisory lock, commit trước publish. Worker
  kiểm marker/role/email lại, giữ snapshot qua retry/nửa đêm, dùng rate limit
  và checkpoint T23. Replay không gửi lại; payload/activity chỉ metadata ID.
  MIME text thêm dấu phân cách bảng để nội dung không dính liền.
- VERIFIED: CLI `app/scripts/send_report.py` với --daily hoặc --weekly,
  --dry-run ghi UTF-8 vào var/reports gitignored hoặc --output file mới,
  không EmailMessage/activity/publish/SMTP; không ghi đè file. Hai subprocess
  thật chạy đúng lệnh trên DB tạm, không dịch vụ/mạng ngoài.
- VERIFIED: 36 test T28/Beat pass (25.23s): fixture tính tay T26, HTML số/người,
  hai kỳ, top Job, null/zero/draft/escape, biên nửa đêm/thứ Hai/năm nhuận,
  role/email thay đổi, marker sai, replay/retry/rate limit/publish recovery,
  hai producer đồng thời và observer DB riêng kiểm commit trước publish.
- VERIFIED: `uv run pytest` **1296 passed, 12 skipped**, 324.96s. Skip OCR T08
  do thiếu Tesseract giữ nguyên; warning Starlette/httpx và pytest cache không
  ghi được trong sandbox đã có. Không giảm assertion, xóa hoặc skip test mới.
- VERIFIED: `uv run ruff check .`, `uv run ruff format --check .` (183 file),
  `uv run mypy app` (112 source), `uv run alembic upgrade head` và
  `git diff --check` pass. Suite bao migrate DB trống/downgrade/upgrade và
  compare_metadata; không sửa migration, không downgrade DB dev.
- VERIFIED: tự rà diff theo scope/quyền/HTML/metadata/concurrency; kiểm lại
  tên time-to-fill là thời gian tuyển trung vị, không hàm ý đủ headcount.
  Spec 06/08 cập nhật contract/kiểm thử; mặc định #102–#104 ở open-questions.

ASSUMED: kỳ ngày theo calendar T26 tại thời điểm lập, tuần trước hoàn chỉnh,
top 5 deadline cũ nhất, một thư/người/loại/kỳ như T25; KPI vẫn draft.
NOT TESTED: SMTP thật/hiệu năng production, audit dependency qua mạng (không
đổi dependency), frontend/browser vì không đổi UI. Chưa chạy worker/Beat để
gửi báo cáo thật. Review độc lập, CI và merge còn lại; chưa đánh dấu done.

VERIFIED: đã thử `git add` để commit `T28: add scheduled daily and weekly
report emails`; sandbox từ chối tạo `.git/index.lock` (Permission denied),
nên chưa thể commit. Giữ toàn bộ thay đổi trong working tree trên nhánh T28
cho runner commit theo ngoại lệ Git của `tasks/_implement.md`, không xin lại
quyền hoặc đổi nhánh.


## T27 · 2026-11-09 · review

VERIFIED: theo `tasks/_implement.md`; T26 done, working tree sạch lúc bắt đầu,
đã ở nhánh `task/T27-reports-ui`. Dùng frontend-engineer và software-testing;
tự rà diff theo quyền, dữ liệu giả, i18n, cancellation và scope. Không sửa API,
schema, công thức KPI hay backend; chỉ thêm Recharts đúng stack/task đã chốt.

- `/reports`: preset Hôm nay/7 ngày/Tháng này/Tuỳ chọn; ngày Việt Nam, ngày
  kết thúc inclusive chuyển sang `[from,to)` T26; kiểm 1–366 ngày và năm nhuận.
  Áp dụng bộ lọc rõ ràng, khoá export khi còn thay đổi chưa áp dụng.
- Recruiter cố định ID phiên; lead/admin có roster team. Job/đơn vị lấy đủ
  trang Job có quyền, không gọi danh mục rộng `/jobs/options`. Query key theo
  phiên/role/bộ lọc, huỷ request cũ; lỗi refresh ẩn dữ liệu cũ, có Thử lại.
- Thẻ KPI; phễu Recharts sáu bước và bảng đủ tám bước; CV theo ngày có bảng
  thay thế; tỷ lệ đồng thuận AI/tử/mẫu; bảng recruiter bảy cột sắp xếp số và
  null cuối; duration/activity mở rộng. Giữ nhãn Bản nháp, null khác zero,
  flow >100% không cap, số Việt Nam/phần trăm một chữ số, số mẫu thiếu rõ ràng.
- Excel dùng cùng filter/phiên, chống bấm lặp và download sau unmount; dọn
  blob URL. Không đưa CV/liên hệ vào UI báo cáo, test, log hoặc mã mới.
- Cập nhật spec 05/08 và mặc định ASSUMED #100–#101, không nâng KPI approved.

**Tiêu chí nghiệm thu:** VERIFIED — recruiter chỉ thấy số mình, lead thấy
team: `reports.test.tsx` kiểm request tự scope/row riêng, lead/admin/team,
đổi role không dùng cache team; E2E thật kiểm lead và recruiter, Job/đơn vị
ngoài quyền không xuất hiện, yêu cầu recruiter khác trả 403.

**Lệnh và kết quả:**
- `npm install recharts --cache ../var/npm-cache --no-audit --no-fund`: pass,
  Recharts 3.10.1 và lockfile, không thêm dịch vụ hay thư viện ngoài task.
- `npm test` với `VITEST_MAX_WORKERS=2`: **148 passed**, 18 file, 25.39s;
  nhóm T27 **14 passed**. Toàn bộ fake API, không mạng ngoài; Recharts thật,
  chỉ thay đo kích thước ở jsdom. Không bỏ/skip/giảm assertion bài cũ.
- `npm run lint`, `npm run typecheck`, `npm run build`: pass; route reports
  build thành công, First Load JS 258 kB. Không coi đây là benchmark production.
- `uv run pytest tests/api/test_reports.py tests/api/test_reports_access.py -q`
  với UV_CACHE_DIR=var/uv-cache: **61 passed**, 37.36s trên PostgreSQL thật.
  Hai warning sẵn có: Starlette/httpx deprecation và pytest cache sandbox.
- `npx playwright test e2e/reports.spec.ts`: **1 passed**, lần cuối 6.4s;
  API thật/DB tạm migrate 0001→0008/FakeLLM/FakeEmbedder, workbook thật,
  sắp xếp bằng Enter, 1280px không overflow/lỗi JS, 403 ẩn số cũ và retry.
  Đã xem ảnh `var/t27-reports-team.png`, `-own.png`, `-error.png` (gitignored).
- `npx playwright test`: lượt đầu **10 passed/3 failed** do fixture đã có
  nhiều user từ các lần T27 riêng, SMTP localhost:1025 không hoạt động và
  lỗi upload trong lượt 8 workers. Không thay test cũ để khớp lỗi.
- Dựng lại đúng fixture DB tạm, SMTP Mailpit riêng localhost:11025/18025;
  `npx playwright test --workers=2`: **12 passed/1 failed** (40.0s), chỉ
  Kanban cũ không mở hộp từ chối đúng lúc. `npx playwright test
  e2e/pipeline.spec.ts --workers=1`: **1 passed** (7.6s), giữ nguyên code và
  assertion. INFERRED: ca kéo thả/bàn phím nhạy timing khi chạy song song;
  không có lượt toàn bộ E2E xanh trong T27, cần theo dõi khi review/CI.
- Lượt T27 đầu sửa selector test: chọn combobox bằng accessible role vì
  getByLabel exact gộp option text; alert được scope vào main để không lẫn
  route announcer Next.js. Không đổi hành vi sản phẩm để làm test xanh.
- `git diff --check`: sạch. Git switch/add bị chặn `.git/index.lock`, không
  thể commit; theo ngoại lệ workflow, giữ thay đổi cho runner commit.
- VERIFIED: đã dừng web, API và container Mailpit tạm. Fixture cuối bị kẹt
  khi shutdown nên ngắt tiến trình, xác nhận không còn kết nối DB rồi chỉ
  xoá đúng DB UUID/storage tạm của lượt T27; giữ nguyên DB dev/test chung
  và các thư mục tạm từ lượt khác. Không còn stop marker của lượt này.

File chính: `frontend/src/components/reports.tsx`, `report-charts.tsx`,
`report-metrics.tsx`, `reports.test.tsx`, `frontend/src/lib/report-types.ts`,
route reports, `vi.ts`, package/lockfile, `frontend/e2e/reports.spec.ts`,
spec 05/08, open-questions và PROGRESS. NOT TESTED: full backend suite/lint/
mypy (backend không đổi), tải production, review độc lập/CI. Task đủ tiêu chí,
giữ `review` đến khi được duyệt và merge; không triển khai T28.

## T26 · 2026-11-09 · review

VERIFIED: theo `tasks/_implement.md`; T21 done, working tree sạch và đã ở
`task/T26-kpi-queries-reports-api` lúc bắt đầu. Git switch bị sandbox chặn
`.git/index.lock`; tiếp tục nhánh có sẵn theo ngoại lệ workflow. Áp dụng các
skill backend-api-engineer, kpi-metrics-engineer, software-testing và tự rà
soát secure-code-review; chưa chuyển done trước khi được review và merge.

- VERIFIED: `app/reports/queries.py` có hàm cho đủ 13 KPI, aggregate bằng SQL
  PostgreSQL count/sum/distinct/percentile_cont và lead cho duration. Kỳ ngày
  Việt Nam [from,to), giới hạn 1–366 ngày; thêm CV theo ngày gồm ngày 0. Query
  group theo người thực hiện/owner một lần cho cả roster, không N+1. Team
  recompute median/tử-mẫu từ fact; missing/zero tách biệt; giữ sample count,
  fee known/missing, user inactive và hàng hệ thống/unassigned.
- VERIFIED: năm GET summary/funnel/recruiters/ai-agreement/export.xlsx dùng
  cùng bộ lọc/quyền reports.view; recruiter chỉ của mình và Job hiện còn
  quyền owner/member. Kiểm cả explicit filter ngoài quyền khi không có số
  liệu; auth, user inactive, malformed/unknown query, 404 resource tường minh.
  DTO no-store, API/OpenAPI/spec rõ ràng, XLSX khai báo binary đúng MIME.
- VERIFIED: workbook tám sheet Việt có draft/kỳ/filter/as_of, số liệu cùng
  truy vấn, header đậm/freeze/filter, missing giữ blank; tên recruiter ép
  OOXML string và bỏ XML control trước ghi. Test =/+/-/@/tab/control không
  tạo formula. Không lấy tên/liên hệ ứng viên, nội dung CV, ghi chú hay payload.
- VERIFIED: APP_TIMEZONE thay TZ của OS trong Settings, mặc định/chỉ hỗ trợ
  Asia/Ho_Chi_Minh; giữ thuộc tính tz cho service cũ. Regression host TZ=UTC
  và America/New_York không đổi ngày nghiệp vụ, cấu hình không hợp lệ bị chặn.
  Cập nhật .env.example, README và spec 01/03/06/08, mapping hàm KPI giữ draft.
- VERIFIED: fixture PostgreSQL dựng tay gồm 2 Job/4 Application/13 stage
  events, thời gian tường minh, expected độc lập cho đủ KPI. CV=5, screen=2,
  submitted=3, interview=3, offer=2, placement=4; funnel [2,1,2,2,1,0,1,0];
  time-to-fill=4 ngày, AI=4/5=0.8, fee known=400 (3 biết/1 thiếu), 5 activity.
  Kiểm trước from 1 microsecond/đúng from/đúng to, nửa đêm Việt Nam, deadline,
  đi lại/entry new thiếu/zero duration, soft delete, thiếu opened_at/Job mở lại,
  không đổi thống kê chỉ vì CV hết hạn, filter và thu hồi quyền cả 5 endpoint.
- VERIFIED: `uv run pytest` **1257 passed, 12 skipped**, 409.94s; skip OCR
  T08 do thiếu Tesseract không thay đổi. Sau các bổ sung rà soát (thứ tự map,
  OOXML control và OpenAPI binary), lệnh
  `uv run pytest tests/api/test_reports.py tests/api/test_reports_access.py tests/unit/test_config.py -q`
  **76 passed**, 51.00s (61 test báo cáo, 15 cấu hình), bao cả 7 case bổ sung
  sau khi full suite đã được collect. Không xóa/skip hoặc giảm assertion cũ.
- VERIFIED: `uv run ruff check .`, `uv run ruff format --check .` (179 file),
  `uv run mypy app` (109 source), `uv run alembic upgrade head` và
  `git diff --check` pass. Full suite bao test migration từ DB trống,
  downgrade/upgrade và compare_metadata tới 0008; không đổi schema/migration
  và không downgrade DB dev. Không đổi frontend/dependency/stack/queue.
- VERIFIED: tự rà scope/parameter binding/null/rollup/PII/export; sửa thứ tự
  entry new ảo khi cùng timestamp với event thật, trường hợp tên chứa XML
  control, bảo đảm thứ tự stage/activity output ổn định và OpenAPI xlsx.
  Hai lỗi của lượt test đầu là tên thuộc tính AppError trong test và đo thêm
  truy vấn reload actor do expire sau commit; sửa fixture đo ngoài auth cho
  đúng boundary, vẫn giữ kiểm SQL count bằng nhau khi thêm 10 recruiter.

ASSUMED: các mặc định chưa chốt ghi #94–#99 trong open-questions và contract
draft T26/v1: flow funnel có thể >1 (không cohort), entry new ảo chỉ đọc,
Application owner hiện không có luồng đổi, CV dự phòng owner Job hiện tại,
feedback lấy verdict hiện tại theo created_at, snapshot deadline theo as_of.
Không triển khai KPI theo lý do loại nên chuẩn hoá rejected_reason theo nhắc
T20 hoãn tới trước KPI đó; không chặn tiêu chí T26. Chưa có KPI approved.

Môi trường: UV_CACHE_DIR dùng var/uv-cache; cảnh báo Starlette/httpx sẵn có
và pytest cache không ghi được trong sandbox, không ảnh hưởng test. Test chặn
mạng ngoài, chỉ PostgreSQL/Redis localhost và dữ liệu giả. NOT TESTED: tải
production, audit dependency qua mạng (pip-audit không cài, không thay
dependency), frontend/browser vì T26 chỉ API. Review độc lập/CI/merge chờ
workflow tiếp theo. Không có tiêu chí nghiệm thu còn thiếu.

Sandbox không cho ghi `.git`; thay đổi để trong working tree trên nhánh T26
cho runner commit theo ngoại lệ workflow.

## T25 · 2026-11-09 · review

VERIFIED: triển khai theo `tasks/_implement.md`; T21 done và working tree sạch
lúc bắt đầu trên `task/T25-tasks-reminders-overview`. Git switch bị sandbox
chặn `.git/index.lock`, giữ nhánh có sẵn theo ngoại lệ workflow. Áp dụng các
skill backend-api-engineer, database-engineer, frontend-engineer,
software-testing và tự rà soát secure-code-review. Chưa chuyển done trước
review và merge.

- VERIFIED: `0008_tasks` thêm bảng tasks/enum, FK không cascade, soft delete,
  CHECK title/completed_at/liên kết Job và index người nhận/trạng thái/hạn.
  API GET/POST/PATCH kiểm user/CSRF/Origin, người nhận active/quyền Job,
  Application eligible; recruiter chỉ tự giao/xem/sửa việc mình. Hoàn thành
  khoá hàng, task_done chỉ ID cùng transaction; done lặp không thêm activity,
  mở lại xoá completed_at, lỗi activity rollback toàn lượt.
- VERIFIED: generator mỗi giờ, screening >72h và không Activity Application
  trong 72h; interview pending quá >24h sau scheduled_at + duration, hồ sơ ở
  bước mở. Chỉ owner active/còn quyền Job; bỏ hồ sơ/ứng viên ẩn/gộp/hết hạn.
  Cùng Application/title chuẩn có todo/doing (kể cả tạo tay) không tạo thêm;
  cancelled/done cho tạo lại nếu vẫn đủ điều kiện. Advisory transaction lock
  và test hai kết nối độc lập chứng minh hai generator chỉ tạo một việc.
- VERIFIED: Beat 8:00 Asia/Ho_Chi_Minh gửi một thư/người/ngày cho task hôm nay/
  quá hạn, bỏ không hạn/done/cancelled và user inactive. Dùng EmailMessage ID
  tất định version4/marker nội bộ, commit trước publish, replay queued an toàn;
  worker kiểm lại quyền/người nhận/eligibility và dựng lại danh sách trước SMTP.
  Escape title, không lấy CV/liên hệ ứng viên, queue chỉ ID/checkpoint. Dùng
  chung SMTP/rate limit/retry T23; không đổi stage hoặc luồng duyệt offer/từ chối.
- VERIFIED: Việc của tôi nhóm ngày Việt Nam, phân trang/tick/trạng thái chờ và
  lỗi; form tìm/chọn Job/hồ sơ/người nhận, offset +07, giữ input/chặn bấm lặp/
  đóng khi pending. Drawer tạo việc cố định Application. Tổng quan có việc hôm
  nay/quá hạn, lịch hôm nay/ngày mai, Job open còn thiếu placement hết hạn trong
  7 ngày, số hồ sơ new chưa có audit xem của caller; quick upload dùng T14.
  Selector có htmlFor/id, có tải/rỗng/lỗi/thử lại; chuỗi mới ở vi.ts.
- VERIFIED: `uv run pytest` cuối **1202 passed, 12 skipped**, 566,08 giây;
  12 skip OCR T08 do thiếu Tesseract giữ nguyên, cảnh báo Starlette/httpx cũ.
  Bao gồm **35 test T25**, concurrency generator và lịch Beat; test database
  compare_metadata/upgrade→downgrade base→upgrade trên DB tạm tới revision 0008.
  `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app` và
  `uv run alembic upgrade head` pass; không downgrade DB dev.
- VERIFIED: `npm test` với VITEST_MAX_WORKERS=2 **134 passed**, `npm run lint`,
  `npm run typecheck`, `npm run build` pass. `npx playwright test --workers=2`
  **12 passed** trên production web/API fixture thật/FakeLLM và Mailpit localhost
  11025/18025. Đã xem ảnh var/t25-tasks.png và t25-overview.png ở 1280px; không
  overflow/lỗi JS. Dọn API/web, DB/storage fixture và đúng container Mailpit tạm.
- VERIFIED: kiểm thử phát hiện/sửa selector label bị lẫn option, checkbox phải
  hiện tick khi đang ghi, và định dạng deadline phải chỉ rõ múi giờ Việt Nam.
  Test retry SMTP dùng eager result.successful() thay get() vì get phụ thuộc
  trạng thái join task Celery từ bài trước; vẫn kiểm đầy đủ failed/checkpoint/
  retry/sent trong DB. Lượt pytest đầu 1199 pass/1 fail/12 skip; lượt cuối sạch.
  Các lượt Vitest chạy cùng full pytest có timeout bài cũ; chạy tuần tự với 2
  worker pass toàn bộ, không sửa assertion/timeout hoặc bỏ bài.
- VERIFIED: tự rà quyền, tính nguyên tử, retry/chống trùng, PII/log và HTML;
  không thêm dependency/dịch vụ triển khai, không sửa stack/KPI approved.
  Cập nhật spec 02/03/05/06/08, README và mặc định còn thiếu tại #90–#93.

Môi trường: UV cache mặc định bị chặn, dùng var/uv-cache; Vitest spawn EPERM
trong sandbox nên chạy với quyền tiến trình phù hợp. Mạng ngoài bị chặn trong
test, dữ liệu hoàn toàn giả. NOT TESTED: tải production/SMTP provider thật và
audit dependency qua mạng (không thay dependency/lockfile). Giới hạn SMTP
exactly-once giữ như T23; có thể chạy lại producer trong ngày khi publish lỗi.

Chờ Review T25/CI/merge; sandbox không cho ghi `.git`, giữ thay đổi trong
working tree cho runner commit. Không có acceptance criterion còn thiếu.

## T24 · 2026-11-09 · review

VERIFIED: triển khai theo `tasks/_implement.md`; T23 done và working tree sạch
lúc bắt đầu trên `task/T24-imap-inbound-cv`. Git switch bị sandbox chặn
`.git/index.lock`, giữ nhánh có sẵn theo ngoại lệ workflow. Chưa chuyển done
trước review và merge. Áp dụng backend-api-engineer, frontend-engineer,
database-engineer, software-testing và tự rà soát bằng secure-code-review.

- VERIFIED: IMAP4_SSL xác minh chứng chỉ/timeout, UID SEARCH UNSEEN,
  RFC822.SIZE/BODY.PEEK[], chỉ Seen sau commit; Beat mỗi 300 giây khi enabled,
  queue email, không chứa PII trong Celery args/log. Validator/storage/pipeline
  hiện có; nguồn email, uploaded_by null; Candidate mới kế thừa nguồn, không
  tạo consent hoặc đổi stage. Tệp lỗi không chặn tệp hợp lệ cùng thư.
- VERIFIED: migration 0007 thêm inbound_emails theo spec và cv_files.source
  task yêu cầu, default upload/enum cũ. Marker/file commit nguyên tử, khoá theo
  Message-ID và hash (sort), hai kết nối nhận cùng thư chỉ một marker/hai file.
  Không body email trong DB; thiếu Message-ID dùng SHA-256 MIME. Không trùng
  file đã upload, không tự thay Job/quyền của record cũ. Lỗi storage rollback;
  poll sau phục hồi pending parse/queued receipt khi publish lỗi.
- VERIFIED: gắn Job open duy nhất qua mã 8 hex đầu UUID hoặc toàn tên chuẩn hoá;
  không rõ/trùng thì vào kho chung. UI hiển thị mã; tab Cài đặt → Kết nối hộp
  mail chỉ admin/lead đọc enabled/thời điểm/mã lỗi an toàn từ Redis; không trả
  cấu hình bí mật. Chuỗi mới ở vi.ts, có trạng thái lỗi/retry và giờ Việt Nam.
- VERIFIED: sau parse done tạo duy nhất receipt/file có email từ CV; chỉ mẫu
  cv_received đang bật/không yêu cầu duyệt, worker kiểm lại nguồn/eligibility/
  địa chỉ/feature flag. Dùng SMTP/rate limit/retry T23; actor activity null,
  không thay luồng duyệt offer/từ chối. Tests chặn gửi khi xoá Candidate, đổi
  email/nguồn/mẫu sang offer hoặc tắt IMAP. Không tạo bằng chứng đồng ý.
- VERIFIED: tiêu chí T24 qua mock imaplib + MIME/DOCX giả, storage/extract/parse/
  PostgreSQL thật, FakeLLM/FakeEmbedder, SMTP bộ nhớ: hai attachment → hai file;
  đọc lại không tăng record/receipt; thư không attachment → ignored/count=0.
  Tổng bộ T24 cuối **24 passed** (bao gồm 6 case bổ sung sau lượt full).
- VERIFIED: lệnh chuẩn `uv run pytest` **1160 passed, 12 skipped**, warning
  Starlette/httpx đã có; skip OCR T08 do thiếu Tesseract. `uv run ruff check .`,
  `uv run ruff format --check .` (163 file), `uv run mypy app` (97 source),
  `uv run alembic upgrade head` pass. Test database bao gồm schema comparison
  và upgrade/downgrade/upgrade DB trống tới 0007; không downgrade DB dev.
- VERIFIED: `npm test` **127 passed**, `npm run lint`, `npm run typecheck`,
  `npm run build` pass. `npx playwright test --workers=2` **11 passed** trên
  fixture DB/storage mới, production web, Mailpit local 11025/18025; không sửa
  assertion/timeout. Đã xem ảnh var/t24-mailbox.png và t24-job-code.png ở 1280px,
  kiểm không overflow/lỗi JS. Lượt mặc định 8 workers trước đó 8 pass/3 fail ở
  bài cũ; cả ba pass trên fixture mới với 2 workers. INFERRED: tranh chấp tài
  nguyên khi chạy cùng full pytest, không tái hiện khi giảm concurrency.
- VERIFIED: tự rà diff về quyền endpoint, TLS, tệp/magic bytes/macro/path,
  rollback/concurrency, duplicate/receipt, luồng xác nhận và PII. Không thêm
  dependency/dịch vụ triển khai, không sửa stack, fixture hoàn toàn giả.
  Cập nhật spec 02/03/04/06/08 và README; mặc định chưa rõ ghi #86–#89.

Môi trường: UV cache và pytest temp mặc định bị chặn quyền, Vitest spawn EPERM;
đã chạy kiểm thử với quyền môi trường phù hợp và giữ kiểm soát chặn mạng ngoài.
Đã dọn đúng ba thư mục scratch tạo nhầm do lượt pytest sandbox. Compose DB/Redis
đang chạy; Mailpit mặc định cổng 1025 không bind được nên dùng container tạm
hr-ats-t24-mailpit cho E2E, dọn cùng API/DB/storage fixture và web sau kiểm tra.

NOT TESTED: IMAP/tài khoản/provider thật, hiệu năng production và audit dependency
qua mạng (không thay lockfile/dependency). SMTP giữ giới hạn exactly-once T23.
Chờ Review T24/CI/merge; Git không ghi được `.git` trong sandbox, thay đổi để
trong working tree cho runner commit. Không có acceptance criterion còn thiếu.

## T23 · 2026-11-09 · review

VERIFIED: triển khai theo `tasks/_implement.md`; T20/T21/T22 đều done, working
tree sạch lúc bắt đầu trên `task/T23-email-sending-confirm`. `git switch` bị
sandbox chặn `.git/index.lock`; giữ nhánh hiện có theo ngoại lệ workflow.
Chưa chuyển done trước review và merge.

- VERIFIED: move trả nháp chưa lưu và mã thông báo Việt khi thiếu liên hệ/biến;
  submitted dùng email đơn vị. API message tạo draft, send xác nhận riêng,
  cancel/list/template selector/preview kiểm Job từ DB và CSRF. Content escape,
  không render Jinja lần hai hoặc nhận status/body_html từ client.
- VERIFIED: worker queue email, commit trước publish, Message-ID/lượt hẹn chặn
  delivery/retry cũ, kiểm lại quyền/eligibility, SMTP timeout/STARTTLS, text/HTML,
  .ics từ calendar T21, email_sent chỉ ID. Retry 60/300/900 giây; hạn mức giờ trượt
  toàn hệ thống mặc định 200 qua PostgreSQL advisory lock, không thêm schema,
  dependency hoặc dịch vụ. Đã kiểm cạnh tranh hai session/worker chỉ một thư.
- VERIFIED: dialog sửa người nhận/subject/body, Gửi/Không gửi, giữ draft ID khi
  queue lỗi, chống lặp/đóng khi chờ. Drawer Email có lịch sử, iframe sandbox/CSP,
  retry/huỷ, soạn mẫu/tự do. Chuỗi mới ở vi.ts; response muộn không gửi tiếp.
- VERIFIED: tiêu chí 1 qua API/memory SMTP + E2E/Mailpit thật: kéo interview chưa
  có message, Gửi mới có sent/.ics; thiếu email không gợi ý, UI báo rõ. Tiêu chí
  2 qua test đủ bốn mẫu: tạo nháp/preview/worker trực tiếp không thể gửi nếu
  chưa send; cancelled/job cũ/thu hồi quyền không gửi.
- VERIFIED: **21 test T23** (18 API, 1 cạnh tranh, 2 SMTP) trong lượt backend
  cuối **1142 passed / 12 skipped**. Frontend **122 passed**; lint,
  typecheck/build pass. E2E toàn bộ **10 passed** trên fixture DB trống migrate
  tới 0006 + FakeLLM, production web, Mailpit thật localhost 11025/18025. Đã xem
  ảnh var/t23-email-preview.png và t23-email-history.png, không tràn ngang/lỗi JS.
  Bài E2E mới dùng ứng viên thiếu email riêng để không bị T16 gộp khi chạy song song.
- VERIFIED: tự rà soát bằng secure-code-review: quyền từng endpoint/worker,
  CSRF, header injection, HTML/sandbox, không nội dung/liên hệ trong task args,
  activity hoặc log SMTP. Không đổi dependency; chưa audit registry qua mạng.
- VERIFIED: cập nhật spec 01/02/03/06/08 và câu hỏi #82–#85. ICS dùng lịch hiện
  tại khi gửi và UI báo rõ; giới hạn exactly-once của SMTP được ghi ở spec 06.
  Assertion T22 cũ về endpoint chưa tồn tại đổi 404→422 theo contract T23, giữ
  mọi assertion quyền; T20 E2E bổ sung Không gửi sau từ chối, kiểm 0 message.

VERIFIED: lượt cuối `uv run pytest`: **1142 passed, 12 skipped, 1 warning**,
271,29 giây. 12 skip là ngoại lệ OCR T08 do Windows thiếu Tesseract; warning
httpx upstream có sẵn. Lượt trước có một lỗi test vector T05 trả [] trên DB
test tái sử dụng; chạy riêng core_data **60 pass**. INFERRED: HNSW/plan trên DB
test đã qua nhiều rollback làm kết quả không ổn định. Không sửa test/thuật toán
ngoài T23; VACUUM ANALYZE candidates/jobs trên hr_ats_test, không xoá bản ghi
đang dùng, rồi chạy lại toàn bộ lệnh chuẩn đạt. Không nới assertion hoặc thêm skip.

Lệnh cuối và kết quả:
- `uv run pytest`: **1142 passed / 12 skipped** như trên.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 160 file.
- `uv run mypy app`: pass, 96 source files.
- `uv run alembic upgrade head`: pass; API fixture mới migrate DB trống đến 0006.
- `npm test`: **122 passed / 15 files**; `npm run lint`, `npm run typecheck`,
  `npm run build`: pass.
- `npx playwright test`: **10 passed** trên API/web thật; bài mới đã được kiểm
  cùng cả bộ sau sửa fixture riêng, giữ mặc định tám worker.
- Kiểm raw MIME bằng API Mailpit localhost: text/HTML UTF-8, Message-ID,
  đúng một phong-van.ics, giờ Việt Nam 09:30/thời lượng 60 phút: pass.
- `docker compose up -d db redis mailpit`: DB/Redis chạy, Mailpit bị Windows
  giữ cổng 1025; dùng `docker compose run` tạo đúng container tạm
  hr-ats-t23-mailpit với host 11025/18025. Đã stop/remove container này sau kiểm,
  dừng API fixture qua stop file (dọn DB/storage riêng) và web, không còn listener
  8000/3000/11025/18025. Giữ DB/Redis dev, không xoá volume hoặc dữ liệu dev.
- `git diff --check`: pass; 37 file thay đổi/mới UTF-8/LF, không BOM/newline cuối.

File chính: backend/app/services/email_messages.py, app/workers/email.py,
app/email/smtp.py, app/api/email_messages.py, schemas/email.py; frontend
email-compose.tsx, profile-email.tsx, pipeline-email-preview.tsx; test API,
concurrency/SMTP, Vitest và E2E email-messages; các spec và PROGRESS.md.

Việc còn lại: Review T23, CI và merge do quy trình tiếp theo thực hiện. Chưa
audit dependency qua registry/provider bên ngoài; không đổi dependency ở T23.
Không triển khai T24. VERIFIED: `git add -A` bị sandbox chặn tạo
`.git/index.lock` (Permission denied), nên không chạy được commit
`T23: add human-confirmed email delivery`. Theo ngoại lệ `tasks/_implement.md`,
giữ toàn bộ thay đổi trong working tree trên nhánh task để runner commit;
không xin thêm quyền ghi .git hoặc đánh dấu done sớm.

## T22 · 2026-11-09 · review (Fix round 1 — CI)

VERIFIED: theo `tasks/_fix.md`; review APPROVE WITH NITS, không có BLOCKER/MAJOR.
Run GitHub CI `42591794171` tại `dd9829e` chỉ lỗi frontend Tests; backend đã xanh.
Callback requestAnimationFrame của lần chèn nội dung có thể chạy sau lúc HR
chuyển sang tiêu đề, kéo lại focus và khiến biến tiếp theo chèn sai ô. Lưu ô/
caret bằng ref và khôi phục trong useLayoutEffect ngay sau commit draft.

- VERIFIED: thêm regression giữ animation frame, tái hiện lỗi focus trước sửa;
  sau sửa pass, gồm chuyển ô, bàn phím/Enter và gõ tiếp đúng caret. Test cũ giữ
  nguyên, không đổi timeout, skip hoặc cấu hình CI.
- VERIFIED: `npx vitest run src/components/email-templates-settings.test.tsx`:
  **6 passed**; `npm test`: **116 passed / 14 files**, không skip.
- VERIFIED: `npm run lint`, `npm run typecheck`, `npm run build` và
  `git diff --check` đều pass. Chỉ sửa hai file component/test frontend.
- VERIFIED: API fixture `uv run python -m tests.ranking_browser_server` migrate
  DB tạm trống tới 0006, PostgreSQL thật/dữ liệu giả/FakeLLM; production web
  `npm run start` và `npx playwright test email-templates.spec.ts`: **1 passed**.
  Kiểm 1280px/script escape/lỗi Việt/không gửi thư/không đổi stage; đã xem ảnh
  var/t22-email-templates.png. Không tràn ngang hoặc lỗi JS.
- VERIFIED: F1 giữ Markdown đã được review chấp thuận theo spec 06; F2 giữ cách
  lấy cùng get_settings vì chỉ khác phong cách. Chi tiết và bằng chứng trong
  `tasks/reviews/T22.md`, mục Fix round 1. Không đổi contract/spec hoặc dependency.
- VERIFIED: git add bị sandbox chặn `.git/index.lock`; theo ngoại lệ workflow
  giữ thay đổi trong working tree để runner commit `T22: fix review findings`.
  NOT TESTED: CI trên bản sửa chưa chạy vì chưa commit/push được. Giữ trạng thái
  review tới khi CI xanh và merge, không đánh dấu done sớm.

## T22 · 2026-11-09 · review

VERIFIED: theo `tasks/_implement.md`; T19 đã done, working tree sạch khi bắt
đầu và đang ở nhánh `task/T22-email-templates`. Thử git switch bị sandbox chặn
`.git/index.lock`; tiếp tục trên nhánh hiện tại theo ngoại lệ workflow. Giữ
trạng thái review cho tới khi được duyệt và merge.

- VERIFIED: thêm EmailTemplate/EmailMessage và migration 0006 với enum/default/
  FK/index/soft delete cho message, unique key và CHECK xác nhận. Migration
  seed đúng năm mẫu mặc định; seed_catalog bổ sung bằng ON CONFLICT DO NOTHING,
  giữ mọi chỉnh sửa/ngừng dùng của HR. cv_received có thông báo xử lý dữ liệu,
  cách yêu cầu xoá và không thay thế bằng chứng đồng ý.
- VERIFIED: render Jinja2 SandboxedEnvironment + StrictUndefined, chỉ 10 biến
  chuỗi; chặn attribute/call/filter/loop/include và cú pháp tính toán trước
  parse, không truyền ORM/callable/globals. Thiếu/null/trắng báo tên biến Việt;
  kiểm giới hạn trước render và chặn xuống dòng tiêu đề. Markdown escape trước
  HTML, chỉ p/br/strong/em/ul/li, không link/ảnh/raw HTML và không render lại
  nội dung biến. Không có provider hoặc mạng bên ngoài trong kiểm thử.
- VERIFIED: API GET/POST/PATCH và preview chỉ admin/lead, kiểm CSRF/Origin,
  pagination/no-store, input whitelist và unique conflict. Ngừng dùng bằng
  is_active=false, key bất biến; không xoá cứng. Selector chỉ tên/vị trí còn
  hiệu lực; preview nhận bản đang soạn, kiểm Job/eligibility, không lưu message,
  đổi stage hoặc gửi thư. Context dùng owner hồ sơ, lịch/offer mới nhất và
  tên hiển thị SMTP_FROM; không điền thông tin giả còn thiếu.
- VERIFIED: tab Mẫu email, hộp soạn tiếng Việt, tên/bước/tiêu đề/nội dung/tình
  trạng; mã mới tự sinh. Mười nút chèn đúng selection/caret ở cả hai ô, tìm và
  phân trang chọn hồ sơ preview. Iframe sandbox/CSP không quyền; lỗi giữ input,
  khoá thao tác/đóng khi pending và huỷ/bỏ qua response muộn khi unmount.
  Mọi chuỗi mới ở vi.ts, mã lỗi ánh xạ cục bộ không dùng raw server message.
- VERIFIED: tự rà theo secure-code-review về quyền, CSRF, template injection,
  output encoding, giới hạn tài nguyên, log/PII và phạm vi; đã bổ sung giới hạn
  trước parse/render và dùng closeDisabled cho nút Đóng của Dialog. Không thêm
  dependency hoặc service. NOT TESTED: review độc lập/CI và tải production.
- ASSUMED: mặc định và giới hạn ở câu hỏi #78–#81; cập nhật spec 02/03/05/06/08.
  Giữ whitelist 10 biến khi mẫu cần người phỏng vấn/hạn phản hồi/link cụ thể;
  HR bổ sung nội dung, không tự bịa người/ngày/link. Gửi thư/đính kèm thuộc T23.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Render đủ biến | VERIFIED — đạt | test_all_ten_variables_and_plain_subject_markdown_body; test_context_uses_application_owner_real_business_fields_and_missing_values; năm mẫu render được |
| Thiếu biến có lỗi Việt nêu tên | VERIFIED — đạt | test_missing_or_blank_variables_are_named_in_vietnamese: đủ 10 biến × missing/blank/null; API và E2E kiểm thiếu interview_time/offer_salary |
| Nội dung có script bị escape | VERIFIED — đạt | test_scripts_and_context_values_are_escaped_and_never_rerendered; API preview và E2E iframe hiện script như text, không tạo script node |
| Sandbox chặn thuộc tính nguy hiểm | VERIFIED — đạt | test_sandbox_rejects_attribute_calls_filters_code_and_unknown_variables: __class__/__mro__/call/filter/include/loop/computed syntax; API từ chối mẫu sai khi lưu |

### Lệnh và kết quả

- VERIFIED: `uv run pytest tests/unit/test_email_render.py tests/api/test_email_templates.py tests/api/test_database.py -q`:
  **76 pass** trước khi nối UI; gồm upgrade→downgrade base→upgrade, SQL offline
  và compare_metadata trên PostgreSQL thật. Cảnh báo cache pytest do sandbox.
- VERIFIED: `uv run pytest`: **1121 passed, 12 skipped, 1 warning / 1133 collected**
  trong 496,84 giây. Chỉ skip OCR T08 vì chưa cài Tesseract; cảnh báo Starlette/
  httpx có sẵn. Không thêm skip, xoá test hoặc nới tiêu chí. Chạy với quyền được
  duyệt để tránh khoá thư mục tạm Windows; cache uv ở var/uv-cache, offline.
- VERIFIED: `uv run ruff check .`, `uv run ruff format --check .` (153 file),
  `uv run mypy app` (92 file) pass; `uv run alembic upgrade head` nâng DB dev
  0005→0006 thành công. Model/schema so khớp trong test migration.
- VERIFIED: `npm test`: **115 pass / 14 file**; `npm run lint`,
  `npm run typecheck`, `npm run build` pass. Lượt Vitest mặc định bị sandbox
  chặn spawn EPERM; chạy lại với quyền được duyệt. Sửa lỗi import type và
  assertion chọn nhiều nút Đóng; giữ kiểm tất cả nút đều disabled khi pending.
- VERIFIED: `npx playwright test` lượt 8 worker: 6 pass, 3 timeout ở bài cũ
  auth/profile/recruitment, T22 pass. Kiểm snapshot cho thấy request còn pending;
  không đổi assertion/timeout. Khởi tạo lại fixture sạch, chạy
  `npx playwright test --workers=1`: **9 pass / 1,4 phút**. T22 pass cả hai lượt.
  Đã xem ảnh var/t22-email-templates.png ở 1280px; không overflow/lỗi JS.
- VERIFIED: fixture API chạy bằng `uv run python -m tests.ranking_browser_server`,
  web bằng `npm run start`; đã dừng cả hai, fixture tự xoá đúng DB/storage do
  lượt chạy tạo, giữ DB dev/test và volume.
- VERIFIED: `docker compose up -d db redis mailpit` xác nhận DB/Redis Running;
  Mailpit lỗi bind 1025 do Windows giữ cổng (vấn đề có sẵn từ T21).
  NOT TESTED: Mailpit runtime, không thuộc tiêu chí T22; test dùng outbox bộ nhớ.
- VERIFIED: `git diff --check` sạch; thay đổi chỉ thuộc T22 và tài liệu contract.

### Bàn giao

VERIFIED: chức năng và tiêu chí đạt; còn review độc lập, CI và merge. Chỉ sau
khi merge main mới đổi trạng thái done. `git add` và `git commit -m
"T22: implement safe email templates and preview"` đều bị chặn tạo
`.git/index.lock` (Permission denied). Theo ngoại lệ workflow, giữ toàn bộ
thay đổi trong working tree trên `task/T22-email-templates`; runner cần stage
và commit với thông điệp trên. Không sửa metadata Git hoặc push/merge.

## T21 · 2026-11-09 · fix round 1 · review

VERIFIED: làm theo `tasks/_fix.md` trên nhánh
`task/T21-interviews-offers-placements`; review có duy nhất F1 (BLOCKER).
Tái hiện assertion feedback lỗi do hai interview trùng scheduled_at nhưng ID
ngẫu nhiên quyết định thứ tự. Sửa `backend/tests/api/test_recruitment.py` để tìm
interview vừa PATCH theo ID trước khi kiểm feedback; giữ cả hai lịch trùng giờ
và toàn bộ assertion stage/history/ICS/quyền riêng tư/không gửi thư.

- VERIFIED: test nghiệm thu chạy riêng trước sửa có 2 pass rồi 1 fail tại
  assertion cũ; sau sửa chạy 10 lần độc lập liên tiếp đều pass.
- VERIFIED: `uv run ruff check .`, `uv run ruff format --check .` (143 file)
  và `uv run mypy app` (85 file) đều pass.
- VERIFIED: `uv run pytest` **1052 passed, 12 skipped, 1 warning / 1064 collected**
  trong 251,28 giây; gồm 29 recruitment, 115 pipeline và 7 migration test.
  Chỉ 12 test OCR T08 skip vì thiếu Tesseract theo ngoại lệ cũ; cảnh báo
  Starlette/httpx có sẵn. Không thêm skip, xoá test hoặc nới tiêu chí.
- VERIFIED: cache uv chuyển vào `var/uv-cache`, bật `UV_OFFLINE=1`. Lượt full
  đầu dừng vì sandbox chặn khoá thư mục tạm pytest; chẩn đoán xác nhận lỗi
  setup này. Chạy lại lệnh chuẩn với quyền được duyệt đã pass toàn bộ.
- NOT TESTED: frontend/E2E không chạy lại vì chỉ sửa assertion backend và hồ sơ task.
- VERIFIED: không đổi runtime, API, schema hoặc frontend; trạng thái giữ review
  đến khi được duyệt và merge. Chi tiết finding ở `tasks/reviews/T21.md`.
- VERIFIED: `git diff --check` pass. `git add` trước commit bị chặn
  `.git/index.lock` (Permission denied); theo ngoại lệ `_fix.md`, giữ thay đổi
  trong working tree trên nhánh T21, runner cần commit `T21: fix review findings`.

## T21 · 2026-11-09 · review

VERIFIED: đọc workflow `_implement.md`, task/spec 02/03/05 và quy định kiểm thử;
T19 đã done, working tree sạch khi bắt đầu. Nhánh có sẵn
`task/T21-interviews-offers-placements`; thử switch báo .git/index.lock
Permission denied. Theo ngoại lệ workflow, tiếp tục trên đúng nhánh hiện tại,
không tạo worktree hoặc sửa metadata Git. Giữ review đến khi được duyệt/merge.

- Thêm Interview/Offer/Placement và migration 0005: FK, soft delete, defaults,
  CHECK round/duration/status/tiền/ngày bảo hành/sent_at, UNIQUE placement theo
  Application kể cả đã ẩn và index cho drawer/khoảng lịch. Không sửa migration cũ.
- Service khoá Application và đọc lại record; thao tác nghiệp vụ/stage/event/
  activity cùng savepoint và commit. pipeline.move có commit=False cho caller
  ghép transaction, mặc định API T19 giữ nguyên. submitted→interview khi đặt
  lịch, interview→offer khi ghi sent, offer→hired khi nhận việc; cùng bước đích
  chỉ bổ sung record. Bước khác 409, không nhảy bước. Kết quả phỏng vấn và
  accepted/declined không tự loại/đổi stage; không AI hoặc gửi email.
- API tạo/sửa đủ ba thực thể, GET lịch [from,to) theo ngày Việt Nam/timestamp có
  offset, mine theo Application.owner_id cùng scope Job, pagination. Mở rộng
  profile có interviews/offers/placement, chỉ bản còn hiệu lực. Quyền Job từ DB,
  CSRF/Origin, input whitelist và no-store; Application owner không vượt Job.
- ICS bằng icalendar 6.3.2 (dependency duy nhất thêm, khóa uv.lock): VTIMEZONE,
  TZID Asia/Ho_Chi_Minh, UID ổn định từ UUID, DTSTAMP UTC, DTSTART/END và escape/
  fold UTF-8. Chỉ vòng/thời điểm/thời lượng/địa điểm, không CV/liên hệ ứng viên,
  feedback hay attendee. Không mở endpoint gửi thư hoặc tự gửi offer.
- Drawer form đặt lịch, kết quả/nhận xét, tải ICS, draft/sent/accepted/declined,
  nhận việc/phí/bảo hành/tình trạng. Chuỗi mới ở vi.ts; lỗi giữ input, khoá ghi
  khi chờ, refresh các query liên quan, toast undo và nút trong focus trap.
  Undo chỉ stage, giữ record để sửa; đóng drawer dọn toast và response muộn
  không tạo lại cache/toast. Render text escape, không truy cập URL do HR nhập.
- Seed mới thêm 5 interview/10 offer/5 placement giả cùng initial history và
  stage hired; seed lặp giữ ID/count/AI/stage HR sửa. Không sửa ngược hồ sơ có
  lịch sử từ trước hoặc sinh consent. Cập nhật spec 02/03/05/08 và câu hỏi #74–77.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Tạo interview chuyển stage đúng và ghi stage_events | VERIFIED — đạt | test_interviews_stage_history_results_and_ics_round_trip, test_no_stage_skipping_or_history_on_invalid_create, test_pipeline_and_record_roll_back_together; E2E drawer tạo/undo trên API thật |
| File .ics hợp lệ và parse lại được | VERIFIED — đạt | Calendar.from_ical kiểm TZID, giờ Việt Nam/UTC, 75 phút, UID, folding/ký tự đặc biệt và không injection; E2E tải đúng tên tệp |
| Placement duy nhất cho mỗi Application | VERIFIED — đạt | test_offer_draft_sent_accepted_and_placement_are_atomic kiểm API trùng/constraint SQL/undo giữ record; test_simultaneous_placements_have_one_winner với hai session PostgreSQL độc lập; E2E POST trùng 409 |

### Lệnh và kết quả

- `docker compose up -d db redis mailpit`: DB/Redis Running; Mailpit thất bại
  bind SMTP 1025 do Windows giữ cổng (vấn đề có sẵn). NOT TESTED: Mailpit runtime,
  không thuộc tiêu chí T21; mọi test dùng email_outbox bộ nhớ và không gửi thư.
- `uv add 'icalendar>=6,<7>'`: pass sau khi cấp quyền cache/mạng. Lần thử
  `--offline=false` bị uv từ chối cú pháp, không sửa dependency. `uv sync`: pass.
- `uv run alembic upgrade head`: pass DB local từ 0004→0005. Test DB tạm migrate
  trống→head→base→head và compare_metadata: **7 passed**; không xoá dữ liệu dev.
  `uv run alembic upgrade head --sql`: pass. Rollout/rollback có ghi trong spec 02.
- `uv run pytest tests/api/test_recruitment.py tests/api/test_pipeline.py -q`:
  **144 passed**, gồm 29 T21 và 115 pipeline. `uv run pytest`:
  **1052 passed, 12 skipped / 1064 collected**, một cảnh báo Starlette/httpx cũ.
  Chỉ 12 OCR T08 skip vì Windows thiếu Tesseract; không thay điều kiện skip,
  xoá test hoặc nới tiêu chí. Seed CLI thật trên DB tạm cũng pass trong bộ này.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, **143 files**.
  `uv run mypy app`: pass, **85 source files**.
- `npm ci`: pass, **539 package**, audit **0 vulnerabilities**. Cảnh báo
  deprecation whatwg-encoding/eslint có sẵn, không đổi thư viện frontend.
- Lượt test T21 đầu: 5 assertion pass nhưng Sonner có unhandled pointer capture
  thiếu trong jsdom; thêm hỗ trợ API trình duyệt như test board hiện có. Sửa
  locator Testing Library không hỗ trợ exact trước khi chạy typecheck cuối.
- `npm test`: **106 passed / 13 files**, gồm 5 test T21. `npm run lint`,
  `npm run typecheck`, `npm run build`: **pass** sau format Prettier. Không gọi
  mạng ngoài từ tests; giữ Sonner thật và chỉ mock API boundary/pointer capture.
- `uv run python -m tests.ranking_browser_server` + `npm run start` từ production
  build: pass trên DB/storage tạm, FakeLLM/FakeEmbedder/eager worker.
  `npx playwright test recruitment.spec.ts`: **1 passed**; lệnh chuẩn
  `npx playwright test`: **8 passed** trong 28,3s, gồm mọi bài cũ. Tài khoản T21
  riêng, DOCX giả cv_0044 chỉ thêm ZIP comment transport, không sửa mẫu gốc.
- Đã xem ảnh var/t21-recruitment.png ở 1280px: hai cột/drawer/form vừa chiều
  ngang; E2E kiểm không overflow/lỗi JavaScript, persistence sau reload và
  undo từ focus trap. Ảnh/trace/runtime không track. Đã dừng API/web, fixture
  tự dọn đúng DB/storage dùng một lần và stop file; giữ DB/Redis dev.
- Tự review theo secure-code-review: auth/scope/CSRF đầy đủ, query bind, ID header
  từ UUID, không log nội dung/names/feedback, không HTML thô hoặc fetch link HR,
  không gửi thư, rollback và concurrency có bằng chứng test. Schema/API/KPI
  ngoài T21 được giữ; không có dữ liệu thật hoặc thay đổi skill files.
- `git diff --check`: pass. Ghi Git bị sandbox chặn .git/index.lock; runner cần
  commit `T21: implement interviews offers and placements` từ working tree.

### Câu hỏi / việc còn lại

ASSUMED: #74–#77 về stage/undo, DTO/vòng đời, mine/khoảng lịch/ICS và seed.
NOT TESTED: benchmark production, SMTP/provider thật, CI hoặc review độc lập.
Không có tiêu chí T21 bị chặn; chờ Review T21, CI và merge, chưa tự chuyển done.

## T20 · 2026-11-09 · review

VERIFIED: T19 đã done, working tree sạch khi bắt đầu và nhánh có sẵn là
`task/T20-kanban-ui`. Triển khai đúng T20 theo `_implement.md`; giữ review cho
đến khi được duyệt và merge main.

- Tab Quy trình dùng `@dnd-kit/core` (đã chỉ định trong spec 01/T20). Bảy cột
  mặc định, withdrawn trong Xem thêm, cuộn ngang riêng ở 1280px. Thẻ hiện tên,
  mức/trạng thái AI, số ngày ở bước và tooltip thời điểm Việt Nam; nhấn tên mở
  drawer T15, đóng trả focus. Tay nắm dùng chuột hoặc Space/Enter và mũi tên;
  toàn bộ hướng dẫn/nhãn trình đọc màn hình và chuỗi mới nằm trong vi.ts.
- Move cập nhật thẻ/count/timestamp trước response; lỗi khôi phục snapshot và
  báo tiếng Việt. Khoá thao tác ghi/polling trong lúc chờ, cùng cột/Escape/thả
  ngoài cột không gọi API. Rejected bắt chọn một trong sáu lý do T19, huỷ không
  gửi; đang lưu không đóng/bấm lặp, lỗi giữ lý do. Không kéo tiếp từ stage kết
  thúc; API T19 vẫn là nơi kiểm quyền và quy tắc chuyển bước.
- Toast thành công có Hoàn tác POST /undo, cập nhật từ response và làm mới
  pipeline/xếp hạng/lịch sử. Giữ board sau khi mở tab lần đầu để undo vẫn hoạt
  động khi đổi tab; tab ẩn dừng polling. Mỗi hồ sơ chỉ giữ toast lần chuyển mới
  nhất. Dọn toast có tên khi rời trang; response về sau unmount không khôi phục
  dữ liệu cache hay hiển thị tên sau khi đăng xuất. Có test hồi quy.
- Email slot chỉ mở dialog khi suggested_email khác null, giữ payload opaque
  vì T19 chưa có contract nháp. Không render payload hoặc gửi email; form sửa
  và xác nhận gửi thuộc T23. Cập nhật spec 05/08 và câu hỏi #72–#73, không đổi
  schema, endpoint hoặc backend runtime.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Kéo thẻ gọi API đúng | VERIFIED — đạt | pipeline-board.test.tsx dùng DndContext/KeyboardSensor thật, kiểm POST/body một lần và thẻ đổi cột khi response còn chờ; E2E chuột trên API thật |
| Lỗi API → thẻ về cột cũ và thông báo | VERIFIED — đạt | Test request chờ rồi reject kiểm tên/count/timestamp cũ, không lộ exception; E2E new→submitted nhận 409 và hiển thị lỗi Việt |
| Hoàn tác hoạt động | VERIFIED — đạt | Component test POST undo và cập nhật cột/lịch sử, lỗi 24h không đổi thẻ; E2E đổi tab rồi undo, từ chối có lý do rồi undo/reload vẫn đúng |

### Lệnh và kết quả

- `npm install @dnd-kit/core`: lần đầu ENOTCACHED do cache-only sandbox; chạy
  với quyền mạng và `--offline=false` thành công. Dependency thêm chỉ core và
  hai dependency MIT của dnd-kit. `npm ci`: pass, 539 package; audit **0 lỗ hổng**.
  Giữ warning deprecation có sẵn của whatwg-encoding/eslint, không đổi stack.
- `npm test`: **101 passed / 12 files**, gồm 11 test board mới và 4 test dịch
  mã lỗi pipeline. Vitest ban đầu bị sandbox Windows chặn spawn EPERM; chạy
  với quyền tạo tiến trình thì pass. Giữ DndContext/sensor/Sonner thật; mock
  API boundary, geometry và pointer capture còn thiếu của jsdom.
- Lượt test đầu phát hiện toast undone dùng lại ID toast vừa bị Sonner đóng;
  sửa code dùng ID mới, không nới assertion. Bài regression undo pass cùng bộ
  cũ. `npm run lint`, `npm run typecheck`, `npm run build`: **pass**.
- `docker compose up -d db redis`: pass sau khi cấp quyền Docker pipe.
  `uv run python -m tests.ranking_browser_server`: pass trên DB/storage tạm,
  migrate từ trống qua revision 0004, FakeLLM/FakeEmbedder/eager worker.
- `npx playwright test pipeline.spec.ts`: **1 passed**, kiểm chuột/bàn phím,
  reject/undo/rollback, menu/drawer/focus và không tràn trang. Lượt chuẩn bị đầu
  sửa locator Playwright, rồi thay CV scan 0042 bằng DOCX giả 0043 vì Windows
  thiếu OCR; không đổi điều kiện skip, dữ liệu gốc hoặc tiêu chí của test cũ.
- `npx playwright test` với dev server: **4 passed / 3 failed** ở timeout điều
  hướng các bài cũ. Log Next.js xác nhận compile lạnh route mất 6–8 giây, quá
  assertion 5 giây. Dừng dev, `npm ci` và `npm run build`, chạy `npm run start`
  rồi tạo lại fixture sạch: lệnh chuẩn `npx playwright test` **7 passed** với
  6 worker trong 25,2 giây. Không tăng timeout, sửa hoặc bỏ bài test cũ.
- Đã xem ảnh var/t20-pipeline.png và var/t20-rejection.png ở 1280px. Tự review
  theo secure-code-review: giữ cookie/CSRF client, không log dữ liệu, render text
  escape, không gửi email, dọn dữ liệu khi rời trang; audit dependency không có
  finding. Ảnh/trace/runtime không track trong repo.
- `git diff --check`: pass. `git add` bị từ chối tạo .git/index.lock do sandbox
  chỉ đọc .git; theo ngoại lệ `_implement.md`, giữ nguyên nhánh và mọi thay đổi
  trong working tree để runner commit. Chưa push/merge, chưa có kết quả CI/review
  độc lập. Backend test/lint/mypy không chạy lại vì không sửa backend/schema;
  migration và API thật được kiểm qua fixture E2E.

### Câu hỏi / việc còn lại

- ASSUMED #72: ngày tròn mỗi 24 giờ, cột withdrawn bật trong menu và thao tác
  bàn phím; #73: slot giữ bản nháp opaque đến contract T23.
- Chờ Review T20, CI và merge; runner cần commit `T20: implement pipeline kanban`.
  Không có tiêu chí nghiệm thu T20 bị chặn.

## T19 · 2026-11-09 · review

VERIFIED: T18 đã done, working tree sạch khi bắt đầu, nhánh đã có sẵn là
`task/T19-pipeline-service-api`; triển khai đúng một task theo `_implement.md`.
Giữ T19 ở review đến khi được duyệt và merge main.

- `services/pipeline.py` kiểm ma trận bước kế/lùi và kết thúc, khoá/đọc lại
  Application trước khi kiểm quyền và ghi. Move/undo cùng transaction với
  StageEvent và activity stage_changed, giữ owner/AI, rollback toàn bộ khi lỗi.
  Undo chỉ lần đổi gần nhất trong 24 giờ, đúng actor hoặc admin/lead, ghi event
  mới và metadata undo_of; không xoá lịch sử hoặc cho undo event hoàn tác.
- API move trả ApplicationRead cùng suggested_email=null; undo trả
  ApplicationRead. Lý do từ chối bắt buộc trong sáu chuỗi chuẩn. Pipeline trả
  đủ tám cột/card tối thiểu, cùng quyền Job/eligibility T14; config thêm nhãn
  theo spec 02 và HIRING_UNIT_LABEL. Không gọi AI, queue hoặc gửi email.
- Lượt hồi quy đầu phát hiện log_activity nhận nhầm một phần UUID ngẫu nhiên
  thành SĐT, cũng ảnh hưởng stage_event_id/undo_of mới. Đã tái hiện bằng ba
  test thất bại trước sửa. Sửa hẹp helper nhận diện UUID v4 canonical chỉ ở
  *_id/undo_of, giữ kiểm PII/khoá nhạy cảm cho dữ liệu khác; test âm và toàn bộ
  fixture/assertion core_data cũ được giữ. Không đổi bộ lọc log chung.
- Cập nhật contract spec 02/03, kiểm thử spec 08 và câu hỏi #68–#71; không thêm
  migration, dependency, UI hoặc nghiệp vụ interview/offer/placement của T21.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Mọi cặp chuyển stage hợp lệ/không hợp lệ | VERIFIED — đạt | test_all_64_stage_pairs_and_undo_valid_changes: 64 cặp, ma trận kỳ vọng độc lập từ spec, undo mọi move hợp lệ và kiểm event/activity gốc còn nguyên |
| Undo quá 24 giờ bị từ chối | VERIFIED — đạt | test_undo_24_hour_boundary: 24h ±1 microsecond, đúng 24h, mốc tương lai; đúng biên được phép, quá hạn bị UNDO_EXPIRED |
| Recruiter khác người đổi bị từ chối undo | VERIFIED — đạt | test_other_recruiter_cannot_undo_but_lead_and_admin_can: recruiter member cùng Job nhận UNDO_FORBIDDEN, lead/admin có quyền hoàn tác |

### Lệnh và kết quả

- `docker compose up -d db redis mailpit`: DB/Redis local running; Mailpit
  không bind được SMTP 1025 do Windows giữ cổng như T18. NOT TESTED: Mailpit
  runtime; T19 kiểm không gửi email với outbox trong bộ nhớ.
- `uv sync`: pass; `uv run alembic upgrade head`: pass, schema không đổi.
- Trước sửa UUID: nhóm pipeline/system **116 passed**; core_data riêng
  **60 passed**. Lượt `uv run pytest` đầu **1014 passed, 12 skipped, 1 error**
  ở fixture core_data do UUID, không phải assertion được nới để bỏ qua.
- `uv run pytest tests/api/test_pipeline.py -k uuid_metadata -q`: **3 failed**
  trước sửa, tái hiện đúng lỗi #71. Sau sửa,
  `uv run pytest tests/api/test_pipeline.py tests/api/test_core_data.py tests/api/test_system.py -q`:
  **184 passed**, một cảnh báo Starlette/httpx có sẵn.
- `uv run pytest` sau sửa: **1023 passed, 12 skipped** (1035 collected),
  một cảnh báo Starlette/httpx có sẵn. Chỉ 12 OCR T08 skip do thiếu Tesseract
  trên Windows; giữ nguyên điều kiện skip. Toàn bộ test cũ và mới pass.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 137 file.
  `uv run mypy app`: pass, 81 source file. `git diff --check`: pass.
- Tự review theo secure-code-review: service kiểm quyền từ DB, auth/CSRF,
  input whitelist, query bind, DTO tối thiểu, note chỉ ở event DB nghiệp vụ,
  không log CV/ghi chú; rollback và hai session PostgreSQL độc lập kiểm move/
  undo đồng thời chỉ ghi một lượt. Không thay điều kiện skip hoặc xoá test cũ.
- `git add backend/app/services/pipeline.py` không tạo được `.git/index.lock`
  (Permission denied). Theo fallback `_implement.md`, giữ toàn bộ thay đổi
  trong working tree trên nhánh T19 để runner commit
  `T19: implement pipeline service and APIs`.

ASSUMED: mặc định về single undo, response shape, note/lý do và thứ tự card ở
#68–#70. NOT TESTED: tải/hiệu năng production, giao diện kanban T20, provider
thật. Review T19, CI và merge còn chờ; không tự chuyển trạng thái done.
Fixture test đã tự dọn DB tạm; không khởi động API/worker/web hoặc xoá dữ liệu
dev trong lượt này. Frontend/E2E không chạy vì T19 chỉ thay backend và spec.

## T18 · 2026-11-09 · review

**M1 hoàn thành** — VERIFIED về chức năng: tạo Job, tải CV, xếp hạng có lý do,
phản hồi AI, tìm Kho CV và xuất Excel đã có kiểm chứng. T18 giữ `review` cho
đến khi review/CI/merge; chưa tự chuyển task sang `done`.

VERIFIED: bắt đầu trên nhánh `task/T18-seed-and-first-e2e`, working tree sạch,
T16/T17 đều `done`; triển khai theo `tasks/_implement.md`.

- `app/scripts/seed.py` tạo 4 tài khoản giả, 3 đơn vị tuyển, 5 Job từ jobs.json,
  40 CV kỹ thuật số/hồ sơ qua upload → extract → parse → ẩn danh → embedding →
  chấm điểm thật với fake provider. CLI dùng task eager và kết nối worker độc
  lập, kiểm done trước khi thành công; upload web tiếp tục dùng Celery/Redis.
- Seed từ chối prod/provider thật/DB ngoài localhost/storage từ xa, không reset
  password/quyền hoặc suy diễn consent. Lặp lại giữ ID/score/lịch sử/stage HR
  đã sửa; phục hồi lượt dở dang. Lịch sử stage được tạo rõ là dữ liệu giả.
  Không thêm migration; các bảng module tương lai theo câu hỏi #66.
- FakeLLM bổ sung đọc một dòng danh sách kỹ năng sau tiêu đề riêng dòng; có
  test chống nuốt mục sau. Không sửa nhãn/prompt/công thức score/provider thật
  hoặc suy đoán tên từ header. Câu hỏi #67 ghi lỗi tái hiện và lựa chọn này.
- `m1-smoke.spec.ts` đăng nhập recruiter, tạo Job kế toán bằng form từ nhãn
  jobs.json, thả 5 CV, đối chiếu cả thứ tự mức AI (dòng đầu high), gửi/mở lại
  phản hồi khác mức, tìm bookkeeping và kiểm ứng viên thuộc batch vừa tải.
  ZIP/PDF comment chỉ thay hash payload để chạy lại trên dev mà giữ file gốc.
- README **Demo nhanh** ghi đầy đủ cài đặt/migrate/seed/API/worker/web/trình
  duyệt, tài khoản giả, E2E và fallback cổng Mailpit. Fixture trình duyệt T14
  tái sử dụng catalog T18; selector link T14 xác định đúng ID Job khi có tên
  trùng, giữ mọi assertion cũ. Đã xem screenshot Kho CV ở 1280px, không tràn
  ngang hoặc lỗi JavaScript; screenshot/artifact chỉ ở thư mục bị gitignore.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Từ repo sạch làm theo Demo nhanh chạy được và E2E pass | VERIFIED — đạt | CLI subprocess trên DB trống đã migrate, seed hai lần không tăng số row/file hoặc ghi đè stage; `uv run python -m app.scripts.seed` trên DB dev thành công; smoke với API/worker Redis thật **1 passed**; `npx playwright test` trên DB/storage tạm mới **6 passed** |
| Đánh dấu mốc M1 hoàn thành | VERIFIED — đạt | Mốc ở đầu nhật ký này và dòng T18; trạng thái task vẫn `review` chờ duyệt/CI/merge |

### Lệnh và kết quả

- `docker compose up -d db redis mailpit`: DB/Redis chạy; Mailpit lỗi bind
  SMTP 1025 bị Windows giữ. Fallback README `docker compose up -d db redis`:
  pass. NOT TESTED: runtime Mailpit lượt này; M1 không gửi email.
- `uv sync`: pass; `uv run alembic upgrade head`: pass. Test DB riêng chạy
  lịch sử Alembic từ template0; không thay schema, không reset DB dev/test.
- `uv run python -m app.scripts.seed`: pass, đủ 4/3/5/40; test CLI hai lần
  và test seed tiếp tục sau lỗi pipeline cũng pass.
- `uv run pytest`: **908 passed, 12 skipped**, 1 cảnh báo Starlette/httpx
  có sẵn; 12 skip OCR theo T08 do không có Tesseract, không đổi điều kiện.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 134 file.
  `uv run mypy app`: pass, 79 source file.
- `npm ci`: pass, 0 vulnerability; `npm test`: **86 passed**.
  `npm run lint`, `npm run typecheck`, `npm run build`: pass.
- `npx playwright install chromium`: pass; smoke M1 trên demo dùng Uvicorn
  `--reload`, worker Windows `-P solo`, Redis thật và Next dev: **1 passed**.
  `npx playwright test` với fixture DB riêng và production web: **6 passed**.
  Lần đầu bộ E2E phát hiện selector T14 trùng tên Job; đã sửa định danh link,
  chạy lại cả suite trên fixture mới, giữ đủ 6 bài và mọi tiêu chí.
- `git diff --check`: pass. Đã tự review diff về phạm vi, trường hợp lỗi và
  PII; chỉ dữ liệu giả, không có secret thật, không có kết nối provider thật.
- `git add` thất bại vì không tạo được `.git/index.lock` (Permission denied),
  nên chưa commit. Theo fallback trong `tasks/_implement.md`, giữ nguyên toàn
  bộ thay đổi ở working tree trên nhánh task để runner commit. Đã dừng các
  API/worker/web do lượt kiểm thử khởi động; fixture dọn xong DB/storage tạm,
  truy vấn không còn DB `hr_ats_test_t%`; giữ DB dev/test và dữ liệu demo.

ASSUMED / việc còn lại: dữ liệu interview/offer/placement/task/email mẫu theo
#66 được bổ sung khi task sở hữu bảng triển khai. Review T18, CI và merge còn
chờ quy trình ngoài lượt implement này; chưa kiểm provider/model AI thật.

## T17 · 2026-11-09 · review · Fix round 1

VERIFIED: xử lý review theo `tasks/_fix.md`, giữ nhánh
`task/T17-excel-export-audit`. T17 giữ trạng thái `review` cho đến khi được
duyệt và merge vào main.

- F1: thêm fixture `records` cục bộ tạo đơn vị, Job do account sở hữu và ứng
  viên giả còn hạn. Đã tái hiện lỗi thiếu fixture trước khi sửa.
- F2: đã tái hiện sai kỳ vọng SĐT sau khi sửa fixture; kỳ vọng mới giữ dấu
  apostrophe do cơ chế chống công thức. Đọc workbook không dùng cached formula
  và kiểm ô tên/SĐT có kiểu chuỗi; không đổi bảo vệ trong service export.
- F3: Prettier định dạng lại đúng hai file `job-detail.tsx` và
  `job-detail.test.tsx`; không thay hành vi giao diện.
- F4: không sửa ghi chú UX tuỳ chọn; giữ dấu apostrophe để escape chuỗi bắt
  đầu bằng ký tự công thức, đúng trade-off mà review chấp nhận.
- Phát hiện thêm test migration cũ còn kỳ vọng revision 0003. Sửa kỳ vọng
  thành `0004_audit_details` của T17, giữ đủ upgrade/rollback/upgrade và đối
  chiếu schema. `uv run pytest tests/api/test_database.py tests/api/test_export.py`:
  **8 passed**, 1 cảnh báo Starlette/httpx có sẵn.
- `npm test -- --maxWorkers=1`: **86 passed**. Lần `npm test` chạy song song
  với các kiểm tra khác có 85 pass/1 timeout 5 giây ở test kho CV T16; chạy
  lại toàn bộ bằng một worker pass, không đổi test hoặc timeout.
- `uv run pytest`: **893 passed, 12 skipped, 1 failed** ở lượt khởi chạy trước
  khi sửa kỳ vọng revision; lỗi duy nhất là hàm migration đã nạp vẫn so với
  0003. Sau khi lượt này kết thúc, `uv run pytest --lf`: **1 passed** trên mã
  hiện tại; bộ database/export ở trên cũng **8 passed**. Không chạy lại toàn
  bộ từ đầu sau sửa một kỳ vọng test. 12 skip do thiếu Tesseract theo ngoại lệ
  T08; giữ nguyên điều kiện skip/timeout. Cảnh báo Starlette/httpx có sẵn.
- `uv run ruff check .`, `uv run ruff format --check .` (131 file),
  `uv run mypy app` (78 file), `uv run alembic upgrade head`, `npm run lint`,
  `npm run typecheck`, `npm run build` (tắt telemetry): **PASS**.
- `git diff --check`: **PASS**; tự rà soát diff không có thay đổi ngoài T17.
- Chưa tạo commit `T17: fix review findings`: `git add` không tạo được
  `.git/index.lock` do `Permission denied`. Theo fallback của `tasks/_fix.md`,
  giữ toàn bộ thay đổi trên nhánh T17 để runner commit. Chờ review lại/CI/merge.

File chính: `backend/tests/api/test_export.py`, `test_database.py`, hai file
frontend nêu trên, `tasks/reviews/T17.md`, `tasks/PROGRESS.md`. Bằng chứng và
quyết định từng finding được ghi trong `tasks/reviews/T17.md` mục Fix round 1.

## T16 · 2026-11-08 · review

VERIFIED: làm đúng một task theo `tasks/_implement.md` trên nhánh
`task/T16-cv-bank-search-suggest-merge`; T15 đã done, working tree sạch khi bắt
đầu. Trạng thái review đến khi được duyệt và merge vào main.

- API kho CV dùng DTO tóm tắt riêng, không xuất email/phone/consent/raw CV/
  parsed_json/vector hoặc Job membership. Full-text unaccent theo trigger T05,
  filter kỹ năng đủ tất cả/năm KN/địa điểm/nguồn, phân trang và thứ tự ổn định.
  Semantic gọi adapter T11 bằng câu tìm đã che liên hệ/metadata có nhãn, lỗi
  provider an toàn, không fallback. Bỏ ứng viên đã xoá/gộp/hết hạn ở mọi mode.
- Gợi ý top-50 cosine theo vector Job, kiểm quyền Job từ DB trước kể cả rỗng;
  loại Application đang hoạt động, vẫn cho bản đã soft delete; Job thiếu vector
  trả rỗng. Nhãn nghi trùng từ hint T10 đọc theo lô, đối xứng, chỉ hai bên hợp
  lệ; không đọc raw CV hoặc tự kết luận gộp.
- Merge chỉ admin/lead sau xác nhận, khoá identity T10 và Candidate/Application
  theo ID. Chuyển toàn bộ file/hồ sơ/activity về đích, soft delete nguồn; khi
  cùng Job giữ hồ sơ đích và lưu trữ bản nguồn trước đổi candidate_id để giữ
  unique partial. Giữ ID/StageEvent/AiFeedback gốc, consent/retention/vector của
  đích và stage/owner/AI của hồ sơ được giữ. Activity note chỉ action/source_id/
  target_id cùng transaction, test lỗi chứng minh rollback. Không hard delete,
  tự gia hạn, đổi stage, tự chấm lại hoặc gửi email. T12 khoá/đọc lại Candidate
  trước insert; test hai kết nối độc lập không cho tạo hồ sơ từ nguồn vừa gộp.
- `/candidates` có tìm kiếm/bộ lọc, thẻ ba cột, chọn nhiều và hộp chọn Job có
  quyền/phân trang. Hộp gộp so sánh hai bên, chọn bản giữ, cảnh báo hậu quả,
  focus Huỷ và xác nhận rõ ràng; recruiter nhận hướng dẫn nhờ trưởng nhóm.
  Trong Job có Thêm từ kho CV, gợi ý/chọn nhiều, mỗi người gọi POST T12 riêng;
  lỗi một người không chặn người khác, chỉ giữ người lỗi để retry. Hiển thị
  riêng already exists/đã thêm nhưng chấm lỗi; khoá đóng khi đang lưu.
  Tải/rỗng/lỗi/retry, nhãn select htmlFor/id, toàn bộ chuỗi mới trong vi.ts.
- Tự rà soát theo secure-code-review: quyền service/CSRF/Origin, SQL bind,
  DTO tối thiểu, React escape, lỗi an toàn, không log input/CV, khoá/rollback.
  Không thay schema, dependency, stack hoặc quy tắc chấm điểm. Spec 03/04/05/07/08
  cập nhật contract và mặc định ASSUMED #62–#64. Review độc lập/CI còn chờ.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Tìm "ke toan" ra CV có "Kế toán" | VERIFIED — đạt | `test_ke_toan_finds_accented_cv_and_returns_only_summary`; E2E `cv-bank.spec.ts` tìm không dấu qua API thật và thấy hai thẻ Kế toán |
| Gợi ý không trả người đã có trong Job | VERIFIED — đạt | `test_suggestions_exclude_existing_and_limit_to_top_50`, kiểm lại popup sau khi thêm ở E2E; test thêm cho Application đã lưu trữ, vector rỗng, quyền/thu hồi membership |
| Gộp xong không có Application trùng cùng Job | VERIFIED — đạt | `test_merge_moves_files_and_apps_without_duplicate_active_job_and_keeps_history` cho admin/lead: một active/Job, bản trùng soft delete; E2E gộp hai người đã vào hai Job rồi kiểm mỗi Job total=1; `test_t16_creation_waiting_on_merge_cannot_recreate_source_application` |

### Lệnh và kết quả

- `docker compose up -d db redis mailpit`: VERIFIED — ba service local running.
- Backend: `uv run pytest`: VERIFIED — **893 passed, 12 skipped** (905 collected),
  chỉ 12 OCR T08 thiếu Tesseract trên Windows, không thêm skip hoặc nới test.
  Bao gồm 26 test API T16 và một test cạnh tranh PostgreSQL mới. Fixture chặn
  mạng ngoài, fake provider và dữ liệu giả; schema/upgrade/rollback DB trống
  vẫn trong bộ test cũ. Lượt đầu sandbox lỗi quyền tempfile, chạy lại ngoài
  sandbox theo approval thành công, không thay fixture để bỏ kiểm tra.
- `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy app`,
  `uv run alembic upgrade head`: VERIFIED — sạch, 127 file format/76 source
  typecheck, head không cần revision mới.
- Frontend: `npm test`: VERIFIED — **85 passed / 11 files**;
  `npm run lint`, `npm run typecheck`, `npm run build`: VERIFIED — sạch.
- `uv run python -m tests.ranking_browser_server`, production frontend
  `npm run start`, `npx playwright test`: VERIFIED — **5 passed** trên API/DB/
  storage thật dùng một lần, gồm T16 và bốn E2E cũ. Bản build cuối chạy tuần tự
  với server, không cùng ghi `.next`. E2E đầu phát hiện nhãn select lẫn option,
  sửa liên kết label/id và chạy lại đạt, không thay tiêu chí để lách lỗi.
- VERIFIED: xem ảnh `var/t16-bank.png`, `var/t16-merge.png`,
  `var/t16-suggestions.png` ở viewport 1280×800; thẻ/hộp hai cột đọc được,
  không overflow ngang/lỗi JS. Artifact là dữ liệu giả trong thư mục gitignore.
- `git diff --check`: VERIFIED — sạch.

ASSUMED: chỉ admin/lead gộp, giữ bản đích và lưu trữ hồ sơ xung đột theo #62–#64.
NOT TESTED: chất lượng semantic bằng model local thật/hiệu năng kho production;
fake chỉ kiểm chức năng. Chưa có UI đọc Application đã lưu trữ sau gộp; ID và
lịch sử được giữ trong DB. Chờ Review T16, CI và merge; không tự đặt done/push.

## T15 · 2026-11-08 · review

VERIFIED: triển khai đúng một task theo `tasks/_implement.md` trên nhánh
`task/T15-candidate-drawer-ai-feedback`; T14 đã done và working tree sạch trước
khi bắt đầu. Giữ review đến khi được duyệt và merge vào main.

- Thêm GET chi tiết Application/Candidate, file DTO tối thiểu (text chỉ DOCX),
  phản hồi riêng của caller và activities đúng Application. Kiểm quyền Job từ DB,
  bỏ hồ sơ/ứng viên đã xoá, gộp hoặc hết hạn; kiểm quyền từng file. Ghi audit
  `action=view, entity=candidate` trước khi trả nội dung, IP kết nối được kiểm
  định và không tin X-Forwarded-For. Không xuất storage_key/parsed_json/vector.
- POST ai-feedback atomic upsert theo unique application/user; gửi lần hai giữ
  id và thay phản hồi trước. User lấy từ phiên; disagree cần mức sửa, comment
  tuỳ chọn; activity ai_feedback chỉ verdict/level, cùng savepoint/transaction
  với upsert. Test lỗi ghi activity chứng minh rollback cả phản hồi. Không đổi
  điểm AI/stage/owner hay gửi email.
- POST notes kiểm quyền rồi lưu Activity note có text HR nhập trong DB nghiệp
  vụ; không nới helper log_activity metadata và không log nội dung. PATCH ứng
  viên whitelist bảy trường tên/liên hệ/địa điểm/chức danh/năm KN/kỹ năng,
  chỉ sửa trường gửi lên; kiểm quyền Candidate qua Job hiện hành. Không sửa
  consent/retention/CV/vector hoặc tự gọi lại AI. Input thừa/sai bị từ chối,
  các mutation giữ CSRF/Origin, response thành công no-store.
- Drawer hai cột tối đa 1200px có chọn bản CV, viewer PDF/ảnh dùng byte qua
  endpoint download có quyền/audit và URL blob được thu hồi khi đóng/đổi file;
  DOCX là text thuần. Bên phải có thông tin sửa được/nhắc consent, nhãn/điểm
  tham khảo/lý do, bốn kết quả tiêu chí kèm trích dẫn, năm cờ dịch tiếng Việt và
  fallback cho mã không biết. insufficient hiện đúng câu trong task. Có Đồng ý/
  Không đồng ý, chọn mức và bình luận; lịch sử mới trước, ô ghi chú; tải/lỗi/
  thử lại, giữ nội dung khi lỗi lưu. Escape/Đóng trả focus; tiêu đề/bảng cập nhật
  tên sau sửa. Chuỗi mới trong vi.ts, không render HTML/payload/mã kỹ thuật.
- Cập nhật contract spec 02/03/05/08 và mặc định #59–#61. Không đổi schema,
  công thức AI, dependency, stack hoặc scope task sau.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Phản hồi lần hai của cùng user ghi đè lần một | VERIFIED — đạt | `test_feedback_second_submission_overwrites_same_user_without_changing_ai_or_stage`: giữ id, một row, thay verdict/level/comment; user khác độc lập, hai activity; E2E đồng ý → không đồng ý và mở lại dữ liệu đã lưu |
| Recruiter không có quyền Job → 403 | VERIFIED — đạt | `test_every_endpoint_checks_current_job_scope[outsider/revoked]` cho cả bốn endpoint; owner Application riêng không cấp quyền, không có activity/audit khi bị từ chối |
| Mở chi tiết ghi audit candidate.view | VERIFIED — đạt | `test_detail_records_candidate_view_and_exposes_only_authorized_docx_text`: action=view/entity=candidate, đúng actor/ứng viên, không tin header IP; response no-store |
| UI không hiện bốn thuật ngữ kỹ thuật trong task | VERIFIED — đạt | `vi.test.ts` kiểm toàn dictionary, `candidate-profile.test.tsx` kiểm nội dung/cảnh báo/fallback; E2E đọc nội dung drawer, i18n-usage kiểm chuỗi JSX/nhãn lấy từ vi.ts |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ nguyên volume dev.
- Backend: `uv sync`, `uv run alembic upgrade head`: pass, head giữ
  `0003_core_data_model`. `uv run pytest`: **866 passed, 12 skipped, 1 warning**,
  tổng 878 test, 164,18s. Bộ T15 riêng **25 pass**. Skip chỉ OCR T08 do thiếu
  Tesseract Windows; không thay test cũ/điều kiện skip. Warning upstream
  Starlette/httpx có sẵn. PostgreSQL/Redis local, fake provider, không mạng ngoài.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 123 file.
  `uv run mypy app`: pass, 73 source file. `git diff --check`: pass.
  Dùng UV_CACHE_DIR trong var; chạy test với quyền local vì cache/tmp Windows.
- Frontend: `npm ci`: pass, 536 package, audit **0 vulnerabilities**; giữ warning
  deprecation upstream. `npm test`: **77 pass**, 10 file, không skip/mạng ngoài.
  `npm run lint`, `npm run typecheck`: pass. `npm run build` với
  NEXT_TELEMETRY_DISABLED=1: pass, `/jobs/[id]` 13,2 kB / 162 kB first load JS.
- `uv run python -m tests.ranking_browser_server` + `npm run dev`, sau đó
  `npx playwright test`: **4 pass**, 14,6s, gồm ba bài cũ. Bài T15 dùng account
  riêng, DOCX/PDF kỹ thuật số giả T06; thêm/sửa/phản hồi/ghi chú và mở lại với
  API thật, FakeLLM/eager. Đã xem `var/t15-profile-docx.png` và
  `var/t15-profile-pdf.png`: nội dung CV hiển thị, không tràn ở 1280px/pageerror.
  PDF được kiểm bằng Chromium đầy đủ và native plugin, không chỉ kiểm URL iframe.
- Lượt E2E đầu chọn nhầm scan thiếu OCR; đổi sang PDF kỹ thuật số cho bài viewer.
  Các lượt tiếp theo phát hiện query test trùng tên sau khi sửa và native PDF
  bị headless shell/guard chặn tài nguyên browser offline. Sửa locator đúng vùng,
  dùng channel chromium và cho phép đúng tài nguyên PDF browser/URL blob nội bộ;
  guard HTTP(S) ngoài localhost vẫn chặn. Không bỏ/skip assertion hay đổi code
  nghiệp vụ để che lỗi. Unit/Vitest đầu phát hiện rollback và nhãn form trùng,
  đã sửa và giữ regression.
- Dừng API qua stop file, fixture exit 0 và truy vấn PostgreSQL xác nhận **0** DB
  `hr_ats_test_t14_*` còn lại; web kiểm thử đã dừng. Không xoá DB dev/test/volume.
  Tự review theo secure-code-review: quyền từng tài nguyên/CSRF/whitelist, ORM
  parameter hoá, escape nội dung và log không có CV/note/comment; không có dữ
  liệu thật, secret, CV mới hoặc artifact kiểm thử được đưa vào diff.

ASSUMED: các mặc định nhỏ #59–#61 về DTO/quyền sửa, note chủ động và profile
correction giữ provenance bản CV. Không có blocker; email/interview/stage/task
đầy đủ theo T19–T25, quản trị đồng ý theo T29.

NOT TESTED: CI remote (chưa push), review độc lập và merge. Chờ `Review T15`;
chưa đổi trạng thái done. Không chạy seed T18 hoặc đánh giá lại mô hình vì T15
không sửa pipeline/chấm điểm/provider. File chính: API/schema/service profile,
test_profile.py; CandidateProfile/ProfileInfo/ProfileAI/CvPreview, profile-types,
API client blob, vi.ts và test UI/E2E; spec 02/03/05/08, open-questions, PROGRESS.

## T14 · 2026-11-08 · review

VERIFIED: triển khai theo `tasks/_implement.md` trên nhánh
`task/T14-job-detail-upload-ranking`; T12/T13 đã done và working tree sạch trước
khi bắt đầu. Giữ review đến khi được duyệt và merge vào main.

- Thêm GET bảng xếp hạng có quyền Job từ DB, phân trang 20/100, q literal và lọc
  stage/mức AI; mặc định mức AI rồi điểm giảm dần, null cuối, ngày/id ổn định.
  Query chỉ chọn cột tóm tắt, không lấy CV text/vector/liên hệ cho bảng. Bỏ hồ sơ
  đã xoá và ứng viên đã xoá/gộp/hết hạn. Counts bảy mức/trạng thái toàn Job trước
  filter/page; dùng chung cho JobResponse, batch một query nhóm cho trang Job.
- GET trạng thái CV giữ quyền/audit T07; thêm processing_error cố định và
  application_id/ai_status có kiểm quyền Job gốc, không xuất error DB. Đọc file
  thông qua Job khác không tiết lộ Application Job gốc. Upload SHA trùng giữ
  contract T07, không tự chuyển/thêm sang Job khác. HTTP polling thành công
  (health/file/ranking) xuống DEBUG, lỗi giữ INFO, chỉ route template.
- UI `/jobs/[id]` ba tab; Ứng viên có kéo thả/chọn nhiều file, tiến trình/lỗi riêng
  tên file, polling 3 giây, tìm/lọc, phân trang, bảng sáu cột không hiện điểm số,
  AiLevelBadge và thống kê. Trạng thái file dừng polling khi terminal/lỗi HTTP,
  retry riêng đúng dòng. Hỗ trợ tải lại file trùng từng lỗi, giới hạn 50 tệp và
  báo rõ trùng ở Job khác. Danh sách Job có cột counts và tên mở trang chi tiết.
- Dòng/nút tên mở Sheet khung, Escape/Đóng trả focus; Thông tin đọc mô tả/yêu cầu
  và link Sửa T13; Quy trình khung T20, chi tiết/feedback ở T15. Mọi chuỗi UI mới
  trong vi.ts. Không thêm mutation tuyển dụng, schema, dependency hay provider.
- Thêm fixture trình duyệt DB/storage dùng một lần, Alembic và FakeLLM/eager
  Celery; tài khoản ranking riêng cho E2E song song. Dừng bằng stop file để dọn
  graceful trên Windows. Cập nhật README, spec 03/05/08 và câu hỏi #55–#58.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Kéo 10 CV mẫu vào Job mẫu/FakeLLM, bảng hiện 10 dòng đúng thứ tự AI | VERIFIED — đạt | `test_ten_real_synthetic_cvs_ranked_with_independent_file_errors` qua HTTP/storage/extract/parse/ẩn danh/embedding/score thật trên PostgreSQL; Playwright `job-ranking.spec.ts` thực sự kéo bằng DataTransfer, kiểm 3 high → 1 medium → 6 low, sáu cột, filter/drawer/counts ở 1280px |
| File lỗi có thông báo Việt đúng dòng, file khác tiếp tục | VERIFIED — đạt | Cùng lô 10 CV + executable + PDF hỏng: API kiểm index/status/error an toàn; E2E kiểm lỗi trên dòng invalid.exe/broken.pdf, 10 file khác hoàn tất; Vitest kiểm ba trạng thái polling 3 giây, lỗi worker/AI/HTTP, retry và không phản chiếu lỗi thô |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ volume dev.
- Backend: `uv sync`, `uv run alembic upgrade head`: pass, giữ head
  `0003_core_data_model`. Full suite cuối `uv run pytest`: **841 passed,
  12 skipped, 1 warning**, tổng 853 test, 175,45s. Skip chỉ OCR T08 do thiếu
  Tesseract trên Windows; warning upstream Starlette/httpx có sẵn. Không sửa
  test cũ, điều kiện skip hay tiêu chí. PostgreSQL/Redis local, FakeLLM/
  FakeEmbedder, fixture chặn mạng ngoài. Bộ T14 riêng **22 pass**; lượt chung
  `uv run pytest tests/api/test_ranking.py tests/api/test_cv_files.py -q --tb=short`
  sau tự review **39 pass**.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 120 file đúng
  format. `uv run mypy app`: pass, 71 source file. `git diff --check`: pass.
  Dùng UV_CACHE_DIR trong var; pytest cần quyền local cho tmp_path/cache Windows,
  lượt sandbox đầu báo PermissionError nên chạy lại có quyền, không đổi fixture.
- Frontend: `npm ci`: pass, 536 package, audit **0 vulnerabilities** (deprecation
  upstream giữ nguyên); `npm test`: **69 pass**, 9 file, không skip/mạng ngoài.
  `npm run lint`, `npm run typecheck`: pass. `NEXT_TELEMETRY_DISABLED=1 npm run build`
  (PowerShell đặt env trước): pass, có `/jobs/[id]`, 9,21 kB/159 kB first load JS.
- `uv run python -m tests.ranking_browser_server` + `npm run dev`, sau đó
  `npx playwright test`: **3 pass**, gồm hai bài auth T04. Lượt đầu hai bài dùng
  chung admin khiến phiên bị thu hồi/401; tách tài khoản fixture rồi cả suite
  pass. Vitest đầu bắt mất focus khi đóng drawer; sửa onCloseAutoFocus và giữ
  assertion. Đã xem ảnh `var/t14-ranking.png`, không tràn ở 1280px/pageerror.
- Dừng API bằng `var/t14-browser.stop`, process exit 0, web dừng sau E2E.
  `docker compose exec -T db psql -U hr -d postgres -tAc "SELECT count(*) FROM pg_database WHERE datname LIKE 'hr_ats_test_t14_%'"`
  trả **0**, không còn DB T14 tạm, giữ DB dev/test và volume. Ảnh/artifact trong
  var/test-results được gitignore.
- Tự review theo secure-code-review: endpoint → auth/quyền DB → SQL tham số →
  summary/snapshot công khai; kiểm thu hồi membership và file scope khác Job.
  Không SQL/path/shell từ input, không HTML thô, không log CV/tên file/query/lỗi
  provider. Test metadata chứng minh lỗi DB giả không bị phản chiếu. Không thay
  dependency backend; pip-audit không cài nên scanner Python NOT TESTED.

File chính: schemas/services/ranking.py, api/jobs.py, services/cv_files.py,
core/middleware.py, test_ranking.py, ranking_browser_server.py;
frontend job-detail/cv-upload/ai-counts/jobs-list, route jobs/[id], types/i18n,
Vitest và E2E job-ranking; README/specs/PROGRESS.

ASSUMED: #55–#57 ghi mặc định nhỏ, không blocker. VERIFIED: #58 là giới hạn fake
parse T09 với nhãn riêng dòng/header, UI hiển thị thiếu thông tin đúng contract;
không mở rộng parser ngoài T14. NOT TESTED: provider/dữ liệu thật, tải production,
OCR Windows, CI remote (chưa push), review độc lập. Chờ Review T14, CI và merge.

## T13 · 2026-11-08 · review

VERIFIED: triển khai theo `tasks/_implement.md` trên nhánh
`task/T13-hiring-units-jobs`; T05 đã done và working tree sạch trước khi bắt đầu.
Giữ review đến khi được duyệt và merge vào main.

- Thêm schema/service/router đơn vị tuyển và Job; list phân trang/tìm/lọc ngay
  trong SQL theo quyền owner/member từ DB, có tổng số đúng scope. Admin/lead quản
  lý đơn vị; recruiter chỉ nhận id/name qua `/jobs/options`, không có liên hệ
  hay quyền quản trị user. Chỉ admin/lead đổi owner Job; recruiter tạo cho mình.
- POST/PATCH lưu Job/vector/members nguyên tử, row lock khi sửa; PUT thay thành
  viên, bỏ trùng và kiểm active user. Giữ tham chiếu inactive cũ để vẫn sửa được
  Job; tham chiếu mới phải active. Không thêm migration/dependency/dịch vụ.
- Kiểm input theo cột DB, field thừa/null, lương và yêu cầu mở tuyển trên bản ghi
  đã ghép PATCH. Nối `embed_job` T11; lỗi rollback/503 an toàn. Cập nhật mốc mở/
  đóng khi chuyển trạng thái. Đổi yêu cầu có Application chưa xoá trả
  needs_rescore; không tự publish, đổi stage hoặc gửi email.
- Thay trang rỗng bằng bảng Job 6 cột, tìm/lọc/phân trang, form `/jobs/new` và
  `/jobs/[id]/edit`: hai ô yêu cầu mỗi dòng một tiêu chí, đơn vị/owner/members và
  thông tin tuyển dụng. Thiếu tiêu đề báo lỗi tiếng Việt và focus trường. Hộp
  chấm lại sau lưu dùng API T12 khi xác nhận; huỷ giữ điểm, queue lỗi cho thử lại.
- Cài đặt thêm tab Đơn vị tuyển cho admin/lead, form thêm/sửa và xác nhận ngừng
  hoạt động/kích hoạt; giữ tab Người dùng mặc định của admin theo T04. Mọi chuỗi
  UI mới nằm trong vi.ts; có tải/rỗng/lỗi/thử lại. Cột số ứng viên AI/chi tiết Job
  giữ ở T14. Cập nhật README, spec 03/05/07/08 và câu hỏi #52–#54.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| API: recruiter chỉ thấy Job của mình; tiêu đề bắt buộc, min ≤ max, ít nhất một must_have khi open | VERIFIED — đạt | `tests/api/test_jobs.py`: 45 test; owner/member/outsider, admin/lead, thu hồi membership, lọc/total/phân trang; title rỗng/whitespace/null/quá dài, lương âm/đảo/partial PATCH, draft→open thiếu yêu cầu và xoá yêu cầu cuối khi đang open |
| Vitest: thiếu tiêu đề báo lỗi tiếng Việt | VERIFIED — đạt | `job-form.test.tsx`: thiếu/rỗng/whitespace title, role=alert, focus title, không gửi request; thêm test lương/open, lưu member_ids nguyên tử, xác nhận/huỷ/retry rescore và lỗi tải/lưu. Toàn bộ frontend 59 pass |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ các dịch vụ/volume dev.
- Tại backend: `uv sync`: pass, 125 package resolve/73 package mặc định; không
  đổi manifest/lock. Dùng `UV_CACHE_DIR=D:/code/tool/hr-ats/var/uv-cache` vì cache
  mặc định ngoài sandbox. `uv run alembic upgrade head`: pass, head giữ
  `0003_core_data_model`; suite migration DB trống/rollback/schema comparison pass.
- `uv run pytest`: **819 passed, 12 skipped, 1 warning**, tổng 831 test, 159,10s.
  Skip chỉ OCR T08 do Windows thiếu Tesseract, không thêm skip/giảm tiêu chí.
  Warning upstream Starlette/httpx giữ nguyên. FakeLLM/FakeEmbedder, PostgreSQL/
  Redis local thật, test chặn mạng ngoài. Lượt riêng T13 **45 passed**; lượt
  đầu sandbox có warning ghi cache, lượt full có quyền local không còn warning đó.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 116 file format
  đúng. `uv run mypy app`: pass, 69 source file. `git diff --check`: pass.
- Tại frontend: `npm ci`: pass, 536 package, audit **0 vulnerabilities**;
  deprecation ESLint/whatwg-encoding có sẵn, không đổi dependency. `npm test`:
  **59 passed**, 8 file, không skip, mock HTTP và không mạng ngoài. `npm run lint`,
  `npm run typecheck`: pass. Lượt đầu typecheck bắt `exact` không thuộc option
  Testing Library; bỏ option dư (name string đã exact mặc định), giữ assertion.
- `NEXT_TELEMETRY_DISABLED=1 npm run build` (PowerShell đặt env trước): pass,
  gồm `/jobs`, `/jobs/new`, `/jobs/[id]/edit`, `/settings`.
- `uv run python -m tests.auth_browser_server` + `npm run dev`, sau đó
  `npx playwright test`: **2 passed**, giữ nguyên E2E auth T04 với DB tạm riêng.
  `node ../var/t13-browser-smoke.mjs`: pass đơn vị→tạo/sửa/lọc Job, validation
  tiếng Việt/focus, recruiter member và thu hồi membership qua API thật, 6 cột,
  không tràn 1280px, không request ngoài localhost/pageerror. Đã xem ảnh local
  `var/t13-job-form.png`, `var/t13-jobs.png`. Lượt smoke đầu cần chờ navigation
  hoàn tất trước khi kiểm disabled owner; sửa script local rồi pass.
- Dừng web/API sau kiểm chứng; Ctrl+C từ runner Windows dừng process trước
  finally của fixture, đã dọn đúng DB mới bằng UUID Job riêng + prefix tạm + kiểm
  không có connection. Xác nhận không còn DB T04 tạm hay listener 3000/8000;
  giữ `hr_ats`, `hr_ats_test` và volume dev. Script/ảnh chỉ là artifact gitignore.
- Tự review theo secure-code-review: trace mọi endpoint → quyền DB/CSRF → ORM
  parameterized → schema công khai; search escape wildcard, không HTML thô,
  không PII/secret/provider exception vào log. Mutation không dùng body để cấp
  quyền trước kiểm; queue rescore chỉ sau HR xác nhận. npm audit 0; pip-audit
  NOT TESTED (không cài, không đổi dependency backend trong T13).

File chính: `backend/app/{api,schemas,services}/jobs.py`, permissions/main,
`backend/tests/api/test_jobs.py`, `frontend/src/components/{job-form,jobs-list,
hiring-units-settings,query-feedback}.tsx`, test form/units, routes jobs/settings,
job-types/api/i18n, README và các spec liên quan.

ASSUMED: #52–#54 ghi rõ quyền tạo/sửa, endpoint options, giới hạn input, mốc mở
lại, lưu members nguyên tử và mặc định tham chiếu inactive. Không có blocker.
NOT TESTED: provider/model thật, dữ liệu thật, tải production, CI remote
(chưa push), review độc lập; OCR thật giữ kiểm chứng T08/Linux/CI cũ, không sửa
extractor trong T13. Chờ Review T13, CI xanh và merge; chưa chuyển done.

## T12 · 2026-11-08 · review

VERIFIED: triển khai theo `tasks/_implement.md` trên nhánh
`task/T12-criteria-scoring`; T11 đã done và working tree sạch trước khi bắt đầu.
Giữ trạng thái review đến khi được duyệt và merge vào main.

- Thêm `ai/score.py`: dùng prompt score v1/adapter T09, chỉ nhận anonymized_text
  và yêu cầu Job. Kiểm đúng thứ tự/nguyên văn/kind/số tiêu chí; sai coverage trả
  lỗi an toàn. Bằng chứng so sau NFC/gộp khoảng trắng, phân biệt hoa/thường và
  dấu; bịa/null/không khớp → unknown, xoá evidence sai. Không thêm retry ngoài
  adapter, không đọc CV gốc/identity và không log output.
- Thêm `ai/scoring_rules.py`: công thức 75/25, met/partial/not_met/unknown theo
  spec; insufficient ưu tiên trước low/high/medium, ngưỡng 50% unknown, 300 ký tự
  và 75 điểm. Cấu hình SCORE_* qua môi trường, validate miền/NaN/Infinity. Trường
  hợp không must/không tiêu chí và round được ghi rõ tại spec 04/câu hỏi #49.
- Nối pipeline tạo Application new/owner Job cùng transaction Candidate/file,
  chỉ publish score sau commit. Revision dùng lại active Application, reset AI
  và giữ stage/owner. Unique partial index PostgreSQL chống hai insert cùng cặp;
  không thêm migration. SHA-256 và delivery file lặp giữ hành vi T07/T10.
- Worker score khoá hàng, savepoint bao score/activity ai_scored, metadata model/
  version/thời điểm; lỗi rollback/failed không chứa exception. Delivery lặp không
  chấm/ghi activity lại; crash rollback và delivery sau xử lý được. Bulk rescore
  transaction/publish từng hồ sơ, bỏ soft delete/merged/hết hạn, cô lập lỗi; thiếu
  anonymized_text failed, không fallback CV gốc. Không đổi stage/gửi email.
- Thêm ba POST theo T12 với schema input, ApplicationRead, cookie/CSRF và quyền
  Job owner/member từ DB, admin/lead toàn bộ. Create 201, trùng active 409,
  rescore 202, lỗi publish 503 hoặc snapshot create failed. Spec 03 ghi rõ
  contract và cách thử lại; publish lỗi không đổi CV done hay ghi đè score done.
- FakeLLM vẫn offline, chỉ đọc từ khoá/mục kỹ năng và số năm kinh nghiệm VI/EN,
  không đọc gold labels. Có nhưng thiếu kinh nghiệm → partial, không kinh nghiệm
  → not_met, đủ → met; trích evidence thật. Không sửa CV/nhãn/công thức/prompt.
- Thêm 83 test; mở rộng test upload T07 để giữ đủ ba cv_uploaded và kiểm thêm ba
  ai_scored/Application theo hành vi T12. Lượt full đầu phát hiện kỳ vọng cũ chỉ
  có ba activity; đã bổ sung assertion theo loại, giữ mọi kiểm tra upload/quyền/
  download/audit, không bỏ test hay giảm tiêu chí.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Mọi nhánh ai_level và công thức điểm | VERIFIED — đạt | `tests/unit/test_scoring_rules.py`: 31 test, gồm bốn mức, biên 299/300 ký tự, 50% unknown/75 điểm, thứ tự ưu tiên, thiếu nice/must/criteria, round và cấu hình; coverage module 100% dòng/nhánh |
| Evidence bịa → unknown | VERIFIED — đạt | `tests/unit/test_score.py`: 28 test, bịa/null/sai hoa thường cho cả bốn result, NFC/NFD/whitespace, coverage tiêu chí, factory và FakeLLM kinh nghiệm; coverage score.py 100% dòng/nhánh |
| E2E FakeLLM/jobs.json ≥70% expected_level | VERIFIED — đạt | `test_fake_llm_end_to_end_sample_jobs_matches_at_least_seventy_percent`: HTTP upload 50 PDF/DOCX thật giả lập → storage/extract/parse/ẩn danh/embedding → API tạo hồ sơ/worker/Postgres; 250/250 cặp đã chấm khớp, 250/300 toàn ma trận và 50/60 CV khớp cả năm Job = 83,3%. Tính 10 CV scan chưa chấm là không khớp, không loại khỏi mẫu số; kiểm có cả high/medium/low |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ dịch vụ/volume dev hiện có.
- Tại backend: `uv sync`: pass, 125 package resolve/73 package mặc định được kiểm
  tra; manifest/lockfile không đổi. Sandbox chặn cache uv mặc định, dùng
  `UV_CACHE_DIR=D:/code/tool/hr-ats/var/uv-cache`; pytest dùng quyền local được
  cấp cho thư mục tạm/cache và DB, không thay fixture/chặn mạng.
- `uv run alembic upgrade head`: pass; schema/head vẫn `0003_core_data_model`.
  Suite migration DB trống/rollback/schema comparison tiếp tục pass.
- `uv run pytest`: lượt cuối **774 passed, 12 skipped, 1 warning**, 786 test;
  skip chỉ 12 OCR T08 do Windows không có Tesseract, giữ ngoại lệ cũ. PostgreSQL/
  Redis local thật, FakeLLM/FakeEmbedder, không mạng ngoài. Warning upstream
  Starlette/httpx đã biết được giữ nguyên.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 112 file format
  đúng; `uv run mypy app`: pass, 66 source file. `git diff --check`: pass.
- `uv run pytest tests/unit/test_scoring_rules.py tests/unit/test_score.py tests/api/test_scoring.py tests/api/test_cv_worker.py --cov=app.ai.score --cov=app.ai.scoring_rules --cov=app.services.applications --cov=app.api.applications --cov=app.workers.tasks --cov-report=term-missing --junitxml=../var/t12-tests.xml -o junit_family=legacy -q`:
  **87 passed**, coverage tổng dòng/nhánh **96%**; score/rules/API/service mới
  đều 100%, worker 91% (các nhánh T10 và nhánh Application biến mất giữa bulk).
  Báo cáo JUnit local xác nhận `250/250 evaluated; 250/300 total; 50/60 CVs match
  all five jobs`. Không đặt ngưỡng coverage mới.
- `docker run --rm --pull never --network none --mount type=bind,source=D:/code/tool/hr-ats,target=/workspace,readonly -w /workspace/backend -e PYTHONDONTWRITEBYTECODE=1 hr-ats-t08-ocr uv run --no-sync pytest tests/unit/test_scoring_rules.py tests/unit/test_score.py tests/unit/test_llm.py tests/unit/test_extract.py -q -o cache_dir=/tmp/t12-pytest-cache`:
  **242 passed/0 skipped**, gồm OCR thật, repo read-only, không tải image/model.
- Tự review theo secure-code-review: trace ba endpoint → quyền DB → unique index/
  transaction → publish → worker chỉ anonymized_text; không SQL/path/shell từ
  input, không PII/exception provider vào log/activity. Thử lỗi queue/provider/
  activity, rollback, hai insert/delivery đồng thời và crash trên DB riêng đều
  pass. Không thay dependency/migration/frontend/dữ liệu mẫu; scanner dependency
  `pip-audit` không cài, không thêm công cụ/mạng ngoài để quét trong task này.

File chính: `backend/app/ai/score.py`, `scoring_rules.py`, `llm.py`,
`backend/app/services/applications.py`, `backend/app/api/applications.py`,
`backend/app/schemas/applications.py`, `backend/app/workers/tasks.py`, config/main,
test scoring/worker/upload, `.env.example`, README, spec 01/03/04/08 và câu hỏi mở.

ASSUMED: mặc định nhỏ ở #49–#51. Chưa thêm outbox ngoài spec: crash giữa commit
và publish có thể còn pending, dùng rescore sau phục hồi; bulk delivery trùng có
thể mở lượt chấm lại mới. Chỉ kiểm evidence tồn tại, chưa kiểm hàm ý bằng LLM/NLI.
Không có blocker T12.

NOT TESTED: provider/model thật và dữ liệu thật, GitHub Actions trên remote (chưa
push), UI nghiệp vụ/E2E trình duyệt (T14/T18), bộ đánh giá chất lượng thật T31.
Không thay kết luận UNKNOWN trong LLM contract; tỷ lệ bộ giả không chứng minh
chất lượng model thật. Chờ Review T12, CI xanh và merge.

## T11 · 2026-11-08 · review

VERIFIED: triển khai theo `tasks/_implement.md` trên nhánh
`task/T11-anonymize-embeddings`; T10 đã done và working tree sạch trước khi bắt
đầu. Giữ review đến khi được duyệt và merge vào main.

- Thêm `ai/anonymize.py`: NFC, che liên hệ và tên có/không dấu/đ/hoa thường theo
  ranh giới từ; bỏ metadata cá nhân VI/EN, cả nhãn riêng dòng, link profile và
  markup ảnh. Giữ kỹ năng, công ty và mốc thời gian nghề nghiệp. Nếu parse không
  cung cấp tên khớp, che header có thể là tên mà không lưu identity suy đoán.
  Giới hạn heuristic được ghi rõ ở spec 04/câu hỏi #46, không tuyên bố NER đầy đủ.
- Thêm Protocol Embedder/factory, FakeEmbedder SHA-256 từng từ tất định và
  LocalEmbedder sentence-transformers lazy-load/cache process, trọng số ở
  `var/models`, tắt remote code/progress, dùng safetensors. Validate đủ batch,
  đúng chiều, hữu hạn, khác zero và chuẩn hoá L2; lỗi cố định, không log input
  hay exception gốc, không tự fallback fake. Test không tải model/mạng ngoài.
- Dependency local ở extra `local-embedding` (sentence-transformers 5.7.0
  trong uv.lock); `uv sync` mặc định vẫn giữ 73 package cho fake/CI. So TOML của
  lockfile với HEAD xác nhận mọi version dependency đã có đều giữ nguyên.
- Nối hook worker T10 bằng `services/embeddings.embed_candidate`: chỉ text đã
  ẩn danh được truyền embedder; text/vector cùng transaction với Candidate/file,
  lỗi rollback revision. Nghi trùng theo tên/cosine hoạt động, chỉ gợi ý UUID.
  `embed_job` lấy title/description/must_have/nice_to_have, không tự commit;
  T13 dùng hook này trước commit lúc tạo/sửa. Không mở API Job/tìm kiếm sớm.
- CLI `reembed --all` dùng text đã ẩn danh, không đọc CV gốc/gọi parse. Rebuild
  ứng viên còn hạn/chưa xoá/chưa gộp và mọi Job trong một transaction, clear
  vector ứng viên không hợp lệ. Thiếu text/lỗi/sai chiều rollback cả lượt;
  chỉ in số lượng/mã lỗi. README yêu cầu dừng writer/tìm kiếm lúc đổi model,
  đồng bộ cấu hình và chỉ bật lại sau thành công; dimension khác vẫn cần
  migration riêng. Sửa stdout UTF-8 để trợ giúp CLI chạy được trên Windows.
- Mở rộng test T10, thay kỳ vọng hook rỗng bằng kiểm tra vector/text thực tế;
  giữ và tăng các assertion cũ về liên hệ, dedupe, rollback, consent và quyền.
  Cập nhật README, spec 04/08 và câu hỏi #46–#48. Không đổi DB schema, API,
  frontend, stack, stage hoặc luồng gửi email.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Ẩn danh ít nhất 15 CV, không còn họ tên có/không dấu, email, SĐT, ngày sinh, giới tính | VERIFIED — đạt | `test_anonymize_fifty_extracted_cvs_and_name_variants`: 50 PDF/DOCX giả được extract thật, thêm biến thể tên uppercase/không dấu/NFD; kiểm mọi trường cá nhân và giữ skills/company/start. 22 test metadata/ranh giới/null-name bổ sung |
| Pipeline lưu embedding đúng chiều; top-k bằng FakeEmbedder chạy được | VERIFIED — đạt | Test upload 10 CV T10 ghi nhận input embedder chỉ có anonymized_text; vector đúng EMBEDDING_DIM. `test_t11_pipeline_cosine_top_k_and_real_duplicate_suggestion` truy vấn cosine top-2 PostgreSQL thật, kiểm thứ tự/gợi ý không gộp. Test sai chiều rollback revision |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ dịch vụ/volume dev.
- Tại backend: `uv sync`: pass, resolve 125 package, kiểm tra 73 package mặc
  định; không cài extra nặng/tải trọng số model. `uv run alembic upgrade head`:
  pass, head vẫn `0003_core_data_model`; suite migration từ DB trống/rollback/
  schema comparison cũ tiếp tục pass.
- `uv run pytest`: lượt cuối **691 passed, 12 skipped, 1 warning**, 703 test
  thu thập (tăng 105 test so với T10). Skip chỉ là 12 OCR T08 vì Windows không
  có Tesseract; không thêm skip/giảm điều kiện. PostgreSQL/Redis local thật;
  CLI subprocess `python -m app.scripts.reembed --all` chạy trên DB tạm đã
  migrate và commit vector khớp kết quả FakeEmbedder của process cha.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 104 file format
  đúng; `uv run mypy app`: pass, 61 source file. CLI `uv run python -m
  app.scripts.reembed --help`: pass; regression subprocess ép cp1252 vẫn pass.
- `uv run pytest tests/unit/test_anonymize.py tests/unit/test_embed.py tests/unit/test_reembed_cli.py tests/api/test_embeddings.py tests/api/test_cv_pipeline.py --cov=app.ai.anonymize --cov=app.ai.embed --cov=app.services.embeddings --cov=app.scripts.reembed --cov-report=term-missing -q`:
  **124 passed**, coverage dòng/nhánh **96%** (anonymize 98%, embed 100%, hooks
  100%, CLI 89%; entrypoint/session CLI chạy trong subprocess riêng nên không
  cộng vào coverage process cha). Không đặt ngưỡng coverage mới.
- Linux image OCR T08 có sẵn, repo read-only, network none:
  `docker run --rm --network none --mount type=bind,source=D:/code/tool/hr-ats,target=/workspace,readonly -w /workspace/backend -e PYTHONDONTWRITEBYTECODE=1 -e COVERAGE_FILE=/tmp/t11-linux.coverage hr-ats-t08-ocr uv run --no-sync pytest tests/unit/test_anonymize.py tests/unit/test_embed.py tests/unit/test_extract.py tests/unit/test_redact.py -q -o cache_dir=/tmp/t11-pytest-cache`:
  **212 passed/0 skipped**, gồm OCR thật. Cùng image/mount/network chạy
  `uv run --no-sync pytest tests/unit/test_reembed_cli.py -q -o cache_dir=/tmp/t11-cli-pytest-cache`:
  **4 passed/0 skipped**. `uv run --no-sync mypy --cache-dir=/tmp/t11-mypy-cache app`:
  pass 61 file trên Linux. Các lượt Linux kiểm đúng bản app cuối.
- `git diff --check`: pass. Tự review theo secure-code-review: trace CV → che
  cục bộ → embedder → parameterized SQL; không input CV vào path/model download,
  không log CV/liên hệ/provider exception, không mở thêm endpoint/quyền. Không
  còn finding đã xác nhận trong phạm vi T11. Dependency vulnerability audit
  NOT TESTED vì không có pip-audit; không cài thêm công cụ ngoài task. Cảnh báo
  Starlette/httpx #13 có sẵn được giữ nguyên.

File chính: `backend/app/ai/{anonymize,embed}.py`,
`backend/app/services/embeddings.py`, `backend/app/workers/tasks.py`,
`backend/app/scripts/reembed.py`, `backend/tests/unit/test_{anonymize,embed,reembed_cli}.py`,
`backend/tests/api/test_{embeddings,cv_pipeline}.py`, manifest/lockfile, README,
spec 04/08, open-questions và PROGRESS.

ASSUMED: mặc định #46–#48 đã ghi rõ. NOT TESTED: model local BAAI/bge-m3 thật,
chất lượng retrieval thực tế, tải lớn/rebuild toàn kho production, CI remote
(chưa push), review độc lập. Không đổi frontend nên không chạy frontend/E2E UI.
Điều kiện dữ liệu thật/provider parse tại #40 vẫn UNKNOWN trước production.
Chờ Review T11, CI xanh và merge; T12/T13/T16 nối chức năng trong task của chúng.

## T10 · 2026-11-08 · review

VERIFIED: triển khai theo `tasks/_implement.md` trên nhánh
`task/T10-parse-dedupe-pipeline`; T07/T08/T09 đã done và working tree sạch trước
khi bắt đầu. Giữ review đến khi được duyệt và merge, chưa chuyển done.

- Thêm `ai/parse.py`: render ba prompt T09 cùng version, gọi bằng
  ThreadPoolExecutor ba thread, gộp `ParsedCV` và trả model/prompt_version.
  Không đưa session DB vào thread, không nhân thêm retry; một phần lỗi thì
  không trả parse thiếu phần. `ParseResult` không hiện nội dung trong repr.
- Thêm `services/dedupe.py`: email lowercase, phone canonical từ redaction
  cục bộ; xét mọi liên hệ, khớp nhiều người thì failed để kiểm tra thủ công.
  Advisory transaction lock chung nối tìm + ghi, tránh hai file khác hash cùng
  người tạo hai Candidate. Bỏ bản ghi đã xoá/đã gộp, giữ thông tin cũ khi field
  mới null/mảng rỗng, cập nhật dữ liệu mới có giá trị, không tự sinh consent.
- Worker thật đọc storage → extract → che liên hệ → parse → ghi Candidate/file
  và metadata → hook T11/T12 → done. Row lock và savepoint giữ thao tác nguyên tử;
  lỗi từng bước rollback dữ liệu dở rồi lưu failed/lỗi Việt cố định, không ghi
  exception gốc. Delivery done/failed bỏ qua; crash rollback để redelivery tiếp
  tục. `running` chỉ flush nên reader có thể thấy pending đến khi commit.
- Retention tính ngày theo TZ, cộng DATA_RETENTION_MONTHS tháng lịch dương,
  xử lý cuối tháng/năm nhuận. Tên thiếu giữ null trong parsed_json, Candidate dùng
  nhãn Chưa xác định. Hook ẩn danh/embedding/application/chấm điểm vẫn rỗng đúng
  phạm vi T10; không đổi stage hay gửi email. Khi hook T11 có vector, CV không
  liên hệ được xét tên chuẩn hoá + cosine > 0.95; chỉ ghi UUID gợi ý vào
  `parsed_json.possible_duplicate_of`, không tự gộp.
- Sửa quyền phát sinh từ việc gắn Candidate: uploader vẫn đọc đúng file riêng
  không gắn Job sau parse; không mở file khác cùng người hoặc vượt scope Job.
  Spec 03/04/07/08, README và câu hỏi #41–#45 mô tả contract/default này.
  Không thêm dependency, migration/schema DB, dịch vụ hoặc frontend.
- Bộ test T07 vẫn giữ mọi assertion; fixture upload/quyền cung cấp kết quả extract
  giả rõ ràng vì có ảnh trắng 10px/PDF ngắn dùng để test storage/queue. Test worker
  đồng thời dùng PDF giả đầy đủ thay fixture ngắn, storage và DB kết nối độc lập.
  Các test pipeline T10 mới dùng PDF/DOCX thật từ bộ giả đã commit, không mock
  extract. Toàn bộ test chặn mạng ngoài, chỉ FakeLLM/DB local/OCR local.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Upload 10 CV mẫu → 10 ứng viên, email/SĐT đúng nhãn | VERIFIED — đạt | `test_upload_ten_labeled_cvs_dedupe_cross_format_and_isolate_corruption`: HTTP upload 10 PDF/DOCX giả → local storage → extract thật → FakeLLM → PostgreSQL; đối chiếu đủ 10 nhãn và phone +84; kiểm metadata/retention/không sinh consent, liên hệ không vào ba request parse hoặc log INFO |
| CV khác định dạng cùng email không tạo ứng viên mới | VERIFIED — đạt | Cùng test: PDF đầu → DOCX mới cùng email viết hoa, cùng candidate_id và vẫn 10 người, cập nhật chức danh/kỹ năng/kinh nghiệm; thêm test phone-only canonical, giữ field/consent cũ và SHA-256/delivery lặp không parse lại |
| Một file hỏng chỉ file đó failed | VERIFIED — đạt | PDF hỏng đặt giữa lô 11 file: đúng một failed, 10 done. Bảy test lỗi từng bước, lỗi constraint DB/LLM/OCR, rollback revision và identity conflict không để Candidate dở hoặc ảnh hưởng file tiếp theo |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass; giữ dịch vụ/volume dev có sẵn.
- Tại backend: `uv sync`: pass, 74 package resolve/73 package kiểm tra;
  manifest/lockfile không đổi. `uv run alembic upgrade head`: pass, head vẫn
  `0003_core_data_model`; test DB trống/rollback/schema comparison cũ vẫn pass.
- `uv run pytest`: lượt cuối **586 passed, 12 skipped, 1 warning** (598 thu thập,
  tăng 43 test so với T09). 12 skip chỉ là OCR T08 do Windows không có Tesseract;
  không thêm skip hoặc giảm điều kiện test. Bao gồm test hai upload trùng hash,
  hai file khác hash cùng liên hệ, hai delivery pending cùng ID chỉ parse một lần,
  crash/redelivery trên DB tạm đã migrate với commit/kết nối PostgreSQL thật.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 96 file đã format;
  `uv run mypy app`: pass, 57 source file.
- `uv run pytest tests/unit/test_parse.py tests/unit/test_cv_retention.py tests/api/test_dedupe.py tests/api/test_cv_pipeline.py tests/api/test_cv_worker.py --cov=app.ai.parse --cov=app.services.dedupe --cov=app.workers.tasks --cov-report=term-missing -q`:
  **43 passed**, coverage dòng/nhánh **99%** (parse 100%, dedupe 100%, worker 98%).
  Sau lượt đo bổ sung test identity conflict qua pipeline và siết capture INFO;
  toàn bộ có trong lượt full suite cuối trên. Không đặt ngưỡng coverage mới.
- Linux image OCR T08 đã có, không tải dependency, repo chỉ đọc/mạng tắt:
  `docker run --rm --network none --mount type=bind,source=D:/code/tool/hr-ats,target=/workspace,readonly -w /workspace/backend -e PYTHONDONTWRITEBYTECODE=1 -e COVERAGE_FILE=/tmp/t10-linux.coverage hr-ats-t08-ocr uv run --no-sync pytest tests/unit/test_parse.py tests/unit/test_cv_retention.py tests/unit/test_extract.py tests/unit/test_redact.py -q -o cache_dir=/tmp/t10-pytest-cache`:
  **134 passed/0 skipped**, gồm OCR thật trên 10 scan và hai ảnh T08.
  Cùng image/network/mount: `uv run --no-sync mypy --cache-dir=/tmp/t10-mypy-cache app`
  pass 57 file trên Linux. Mã app giữ nguyên sau các lượt Linux này.
- `git diff --check`: pass. Tự review theo secure-code-review: trace byte/CV qua
  storage/extract → redaction → JSON parse → query parameterized; không log CV,
  liên hệ, provider/DB exception; không shell/fetch từ input; quyền file sau parse
  có test hai recruiter không đọc chéo. Không còn finding đã xác nhận trong phạm
  vi T10. Dependency không đổi; audit vulnerability riêng NOT TESTED (môi trường
  không có pip-audit). Cảnh báo Starlette/httpx #13 giữ nguyên.
- Sandbox ban đầu chặn ghi git ref, cache uv và Docker pipe; chạy lại thao tác
  cần thiết qua quyền công cụ được cấp rồi pass, không sửa fixture để né quyền.

File chính: `backend/app/ai/{parse,schemas}.py`, `backend/app/services/dedupe.py`,
`backend/app/workers/tasks.py`, `backend/app/core/{config,permissions}.py`,
`backend/tests/{unit/test_parse,unit/test_cv_retention,api/test_dedupe,api/test_cv_pipeline,api/test_cv_worker}.py`,
spec 03/04/07/08, open-questions, README và PROGRESS.

ASSUMED: mặc định #41–#45 đã ghi rõ. NOT TESTED: provider/model/key thật, tải lớn,
CI remote (chưa push), review độc lập. Không đổi frontend nên không chạy lại
frontend/E2E UI. Chính sách parse dữ liệu thật/provider ở #40 vẫn UNKNOWN trước
production; toàn bộ nghiệm thu T10 dùng dữ liệu giả. Việc T11/T12 nối hook thuộc
task tiếp theo, không chặn tiêu chí T10. Chờ Review T10, CI xanh và merge.

## T09 · 2026-11-08 · review

VERIFIED: triển khai theo `tasks/_implement.md` trên nhánh
`task/T09-llm-adapters-prompts`; T02 đã done, working tree sạch trước khi bắt đầu.
Hoàn thành triển khai, giữ review đến khi được duyệt và merge vào main.

- Thêm Protocol LLMClient.complete_json và factory từ Settings; FakeLLM,
  AnthropicLLM, OpenAILLM, OllamaLLM dùng HTTPX/Jinja2/Pydantic đã có trong stack.
  Không thêm SDK, dependency, dịch vụ, schema DB, API, UI hoặc logic T10/T12.
  Model thật phải cấu hình tường minh, cloud cần key; fake dùng fake-v1.
- Request JSON schema theo từng provider, timeout 60 giây mỗi pha, tối đa 4096
  token đầu ra. Retry mạng/429/5xx hai lần với backoff 1/2 giây; không theo redirect,
  lỗi 4xx/refusal/truncated/envelope fail an toàn. JSON/schema sai gọi lại đúng một
  lần, chỉ gửi mã lỗi Pydantic, không echo rejected output/loc/message/input/context.
  Tối đa sáu request khi kết hợp hai cơ chế; AppError tiếng Việt cố định.
- Log chỉ provider/model cấu hình, token/duration/outcome/lượt thử, không prompt,
  CV, output, credential hoặc lỗi thô. Token thiếu là null, không giả số liệu.
  Client đóng sau request; key SecretStr; endpoint cloud cố định, Ollama chỉ origin
  từ cấu hình máy chủ, không URL trong CV hay credential/path/query/fragment.
- Schema strict/extra forbid cho ba parse và score; scalar thiếu null, list [],
  tháng YYYY-MM hợp lệ, số năm hữu hạn không âm, kỹ năng chuẩn hoá/bỏ trùng;
  enum tiêu chí/cờ đóng, 2–3 lý do, evidence tối đa 20 từ. Kiểm evidence theo nguồn,
  tiêu chí đầy đủ và tính điểm thuộc T12; không nhận quyết định tuyển từ LLM.
- Loader frontmatter scalar/version/task/description, Jinja2 sandbox/StrictUndefined,
  giới hạn path trong prompts. Bốn prompt tiếng Việt v1: basic/experience/skills
  và score; user JSON qua tojson, CV/Job là dữ liệu không đáng tin cậy, không render
  lại nội dung thành template. Fake trích dòng có nhãn, score bằng cụm từ trong
  CV với ranh giới từ, case/accent-insensitive; không tìm trong JD hoặc suy luận
  kinh nghiệm/học vấn. CLI smoke dùng dữ liệu giả cố định, chỉ in metadata.
- README hướng dẫn smoke fake/cloud/local; spec 04/08 và câu hỏi #37–#40 mô tả
  contract/default/ràng buộc. Nhà cung cấp/model được duyệt vẫn UNKNOWN; không gửi
  CV thật. Chênh lệch chính sách che tên trước parse giữa llm-contract/spec 04 đã
  ghi #40, cần chốt trước production, không chặn các tiêu chí offline T09.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Factory chọn đúng adapter; fake hợp schema; schema sai retry rồi lỗi; log không có input | VERIFIED — đạt | 136 test mới trong test_llm.py/test_prompts.py/test_ai_schemas.py: đủ bốn factory/environment; parse/score với prompt thật tất định; HTTPX MockTransport ba provider kiểm hợp đồng, sửa một lần thành công/thất bại, backoff và trần sáu request; sentinel input/output/key không có trong log hay lỗi, kể cả chưa gắn PiiFilter |
| Có script `uv run python -m app.scripts.llm_smoke --provider anthropic` để tự thử key thật | VERIFIED — đạt | Module CLI và README; lệnh --provider fake thực tế exit 0/status ok cho bốn tác vụ. Test --provider anthropic qua HTTP mock đủ bốn tác vụ; thiếu key exit 1 với mã lỗi cố định, không nối mạng |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ dịch vụ/volume dev có sẵn.
- `uv sync`: pass, 74 package resolve/73 package kiểm tra, manifest/lockfile không đổi.
- `uv run alembic upgrade head`: pass, head giữ 0003_core_data_model; test migration
  DB trống/rollback/schema comparison của bộ cũ vẫn pass.
- `uv run pytest`: lượt cuối **543 passed, 12 skipped, 1 warning** (555 thu thập),
  gồm **136 test T09**. 12 skip chỉ là OCR T08 vì Windows không có Tesseract, theo
  ngoại lệ task đó; không thêm skip hoặc sửa test cũ. PostgreSQL/Redis local thật,
  provider fake hoặc HTTP mock, fixture chung chặn mạng ngoài.
- `uv run pytest tests/unit/test_ai_schemas.py tests/unit/test_prompts.py tests/unit/test_llm.py --cov=app.ai.llm --cov=app.ai.prompts --cov=app.ai.schemas --cov=app.scripts.llm_smoke --cov-report=term-missing -q`:
  **136 passed**, coverage dòng/nhánh tổng **93%** (llm 92%, prompts 97%, schemas
  96%, smoke 86%); không đặt ngưỡng coverage mới.
- Linux dùng image OCR T08 đã có, không tải image/dependency:
  `docker run --rm --network none --mount type=bind,source=D:/code/tool/hr-ats,target=/workspace,readonly -w /workspace/backend -e PYTHONDONTWRITEBYTECODE=1 -e COVERAGE_FILE=/tmp/t09.coverage hr-ats-t08-ocr uv run --no-sync pytest tests/unit/test_ai_schemas.py tests/unit/test_prompts.py tests/unit/test_llm.py tests/unit/test_extract.py tests/unit/test_redact.py -q -o cache_dir=/tmp/t09-pytest-cache`:
  **257 passed/0 skipped**, gồm toàn bộ T09 và OCR T08 thật, repo chỉ đọc/mạng tắt.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 90 file đã format;
  `uv run mypy app`: pass, 55 file. Hai lệnh Ruff cho `../eval` cũng pass (4 file).
- `uv run python -m app.scripts.llm_smoke --provider fake`: exit 0, status ok,
  model fake-v1, prompt v1 và đủ bốn tác vụ, không CV/output.
- Lượt trung gian phát hiện missing Jinja variable qua tojson ném TypeError;
  sửa thành PromptError an toàn. Tự review phát hiện regex fake ăn dòng tiếp khi
  nhãn trống: test tái hiện fail trước sửa, đổi sang khoảng trắng ngang/cùng dòng,
  giữ test hồi quy; lượt full suite cuối trên đã pass sau sửa.
- Sandbox ban đầu chặn cache uv/temp pytest và Docker pipe. Thử cache trong var
  vẫn bị ACL temp, sau đó chạy lệnh chuẩn với quyền công cụ được cấp: pass; không
  bỏ test hoặc sửa fixture để tránh lỗi quyền. Artifact thử cache/temp thuộc var
  được gitignore; không có CV thật/secret trong thay đổi.
- Tự review theo secure-code-review: trace prompt/CV → JSON request → validation,
  lỗi/provider output không vào log/repair message; Jinja input không thực thi;
  endpoint không lấy từ CV, redirect tắt; không DB/email/stage/side effect. Không
  còn finding đã xác nhận trong phạm vi T09; không thêm dependency nên không có
  license mới. Quét dependency vulnerability riêng NOT TESTED (không có pip-audit).

File chính: `backend/app/ai/{llm,prompts,schemas}.py`,
`backend/app/scripts/llm_smoke.py`, `backend/tests/unit/test_{llm,prompts,ai_schemas}.py`,
`prompts/{parse_cv_basic,parse_cv_experience,parse_cv_skills,score_cv}/v1.md`,
README, spec 04/08, open-questions và PROGRESS.

ASSUMED: các mặc định #37–#40 đã ghi rõ. NOT TESTED: provider/model/key thật,
chất lượng LLM production/bias/eval T31, CI remote (chưa push), review độc lập.
Không đổi frontend nên không chạy lại frontend/E2E. Cảnh báo upstream
Starlette/httpx #13 giữ nguyên. Chờ Review T09, CI xanh và merge; chưa chuyển done.

## T08 · 2026-11-08 · review · Fix round 1

VERIFIED: đọc `tasks/reviews/T08.md` (APPROVE), thực hiện `tasks/_fix.md` trên nhánh
T08. `gh run view 42471694355 --log-failed` phát hiện attempt 1 lỗi HTTP 504 khi tải
uv; chạy lại job bằng `gh run rerun 42471694355 --failed` qua setup nhưng attempt 2
lộ lỗi mypy Linux: `subprocess.CREATE_NO_WINDOW` không có trên nền tảng đó.

Sửa `backend/app/ai/extract.py` dùng nhánh `if sys.platform == "win32"` được mypy
nhận diện, giữ cửa sổ OCR ẩn trên Windows và `creationflags=0` trên Linux. Tái hiện
lỗi bằng mypy Linux offline trước sửa; sau sửa mypy Linux/Windows đều pass 51 file.
Không bỏ kiểm tra type hay thay test. `uv sync --frozen`, migration và Ruff cho
backend/eval pass; backend Windows **407 passed/12 skipped** (không có Tesseract), chạy
lại test T08 sau sửa **109 passed/12 skipped**. Container offline có Tesseract thật
chạy **121 passed/0 skipped** sau sửa. Cảnh báo Starlette/httpx #13 giữ nguyên.

VERIFIED: [CI commit 7308023](https://github.com/khoavd18/hr-ats/actions/runs/42472261837)
đã xanh cả backend/frontend. Backend **419 passed/0 skipped**, gồm OCR thật;
lint/typecheck/migration pass. Frontend lint/typecheck/test/build pass. Chi tiết
CI-1/CI-2 và quyết định từng finding F1/F2, lệnh kiểm chứng, ngoại lệ cache Windows:
`tasks/reviews/T08.md`, mục Fix round 1. Giữ trạng thái `review` vì chưa merge.

## T08 · 2026-11-08 · review

VERIFIED: triển khai đúng T08 theo `tasks/_implement.md` trên nhánh `task/T08-text-extraction-redaction`; T02/T06 đã `done`, working tree sạch trước khi bắt đầu. Hoàn thành phần triển khai, giữ `review` đến khi được duyệt và merge vào main.

- Thêm `app/ai/extract.py`: `ExtractResult(text, method, page_count)` dùng enum DB sẵn có. PDF lấy block/line/span bằng PyMuPDF, tìm gutter hình học trái → phải, giữ heading/footer bắc cột và tách block bị MuPDF gộp giữa cột. DOCX giữ thứ tự paragraph/bảng, gồm bảng lồng, ô merge không lặp và header/footer. Chuẩn hoá NFC, gộp khoảng trắng, giữ xuống dòng. DOCX không có bộ phân trang nên trả page_count=None, PDF số trang thật, ảnh 1.
- Trang PDF dưới 50 ký tự render 300 DPI; ảnh JPEG/PNG dùng OCR local, xoay EXIF và flatten alpha lên nền trắng. Grayscale + median 3×3 giảm nhiễu scan. Tesseract nhận PNG qua stdin, trả text qua stdout; argv không có CV, không shell/file CV tạm, không log text/stderr, timeout hữu hạn. Thiếu executable báo đúng "Máy chủ chưa cài OCR"; OCR tắt/timeout/lỗi ngôn ngữ/file hỏng/rỗng có lỗi tiếng Việt bắt được. Caller T10 lưu trạng thái failed; chưa nối pipeline vào worker placeholder T07.
- Tái sử dụng validation magic/MIME, giới hạn 10 MiB và kiểm ZIP/macro của T07 trước parse. Giới hạn 100 trang PDF/25 triệu pixel cho ảnh hoặc trang OCR, từ chối PDF mã hoá. Các lỗi parser/OCR không phản chiếu exception gốc; text không xuất trong repr của kết quả.
- Thêm `app/ai/redact.py`: thay mọi email/SĐT bằng `[EMAIL]`/`[PHONE]`, trả email nguyên dạng và phone canonical theo thứ tự đầu tiên, bỏ trùng trong danh sách. Nhận 0/+84/0084, trunk 0, dấu cách/chấm/gạch/ngoặc, số quốc tế +/00; VN chuẩn hoá +84. Giữ ngày/tháng, số ngắn, phiên bản kỹ năng, không nối số qua xuống dòng. Chỉ che liên hệ; ẩn danh đầy đủ thuộc T11.
- README có cài Tesseract Windows UB Mannheim + vie/eng, PATH và Docker apt; CI cài engine/vie (eng là dependency) trước pytest. Cập nhật spec 04/08 và mặc định #34–#36; không thêm dependency Python, schema/migration/API/UI/KPI hoặc dịch vụ mới, không sửa skill thư viện.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| CV hai cột không trộn dòng, DOCX bảng lấy được kỹ năng, scan trích email khi có Tesseract | VERIFIED — đạt | `test_extract_committed_digital_cvs_against_labels` trên toàn bộ 50 CV kỹ thuật số: nội dung và liên hệ/kỹ năng đúng nhãn; hai cột theo thứ tự email → skills → profile → experience → education. Test heading/footer và thứ tự insert xáo trộn bắt lỗi MuPDF gộp block. 10 PDF scan cùng hai ảnh PNG/JPEG trích đúng email nhãn bằng Tesseract 5.3.0 vie+eng trong container Linux tắt mạng, không skip |
| Redact ít nhất 12 dạng SĐT/email, không còn chuỗi gốc | VERIFIED — đạt | 21 dạng SĐT + 8 dạng email trong `test_redact.py`, thêm bỏ trùng/idempotence/ngày/phiên bản/ranh giới và liên hệ liền nhau. So toàn bộ 50 CV kỹ thuật số extract → redact với email/phone nhãn; 10 scan cũng kiểm email đã che. Phone Việt Nam canonical +84, quốc tế giữ country code |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ các dịch vụ/volume dev sẵn có.
- `uv sync` tại backend: pass, 74 package resolve/73 package kiểm tra, không đổi manifest/lockfile. `uv run alembic upgrade head`: pass; không đổi migration, head vẫn `0003_core_data_model`. Bộ migration trên DB trống/schema comparison trong pytest vẫn pass.
- `uv run pytest`: **407 passed, 12 skipped, 1 warning**, 419 test thu thập. 12 skip là test OCR thật vì Windows không có executable Tesseract, đúng ngoại lệ T08; không skip/xoá test cũ. Gồm 298 test cũ vẫn pass, 109 test T08 không cần executable. PostgreSQL/Redis local thật, provider fake và fixture chặn mạng ngoài.
- Chuẩn bị image kiểm thử `hr-ats-t08-ocr` từ image uv/Python 3.12 có sẵn, chỉ copy manifest/lockfile và cài engine vie/eng/dependency (giai đoạn chuẩn bị có mạng). Dockerfile/script thăm dò ở `var/t08-ocr-build/`, `var/t08-ocr-probe.py` được gitignore; không thêm service/image triển khai vào repo.
- `docker run --rm --network none --mount type=bind,source=D:/code/tool/hr-ats,target=/workspace,readonly -w /workspace/backend -e PYTHONDONTWRITEBYTECODE=1 -e COVERAGE_FILE=/tmp/t08.coverage hr-ats-t08-ocr uv run --no-sync pytest tests/unit/test_extract.py tests/unit/test_redact.py -q -o cache_dir=/tmp/pytest-cache --cov=app.ai --cov-report=term-missing`: **121 passed, 1 warning**, không skip; Tesseract 5.3.0, Python 3.12.12, repo chỉ đọc, container không có mạng. Coverage dòng/nhánh phần mới: tổng **95%**, extract **94%**, redact **100%**; không đặt ngưỡng coverage mới.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 83 file đã format. `uv run mypy app`: pass, 51 source file. `uv run ruff check ../eval`, `uv run ruff format --check ../eval`: pass, 4 file; fixture/generator không đổi.
- Các lượt trung gian: test mới phát hiện MuPDF gộp cột, đã sửa và giữ regression; kỳ vọng pixel ban đầu dùng round đã chỉnh thành ceil theo kích thước raster 300 DPI. OCR thật đầu tiên có ba email không khớp do nhiễu; thử các tiền xử lý ảnh local trên scan giả, median 3×3 giải quyết cả ba. Không thay nhãn, giảm điều kiện so email, bỏ test hoặc đoán ký tự từ fixture; bộ 121 test trên pass sau sửa.
- Tự review diff theo `secure-code-review`: byte từ caller qua validation → parser → text cục bộ hoặc stdin OCR; không gửi mạng, truy vấn DB hay ghi file CV tạm. Ngôn ngữ dùng danh sách argv và regex giới hạn, lỗi/provider stderr được thay thông báo cố định, xử lý từng file không giữ lỗi thô. Toàn bộ dữ liệu test là giả. Không còn finding đã xác nhận chưa xử lý trong phạm vi T08; không thêm dependency nên không đổi bề mặt license. Audit lỗ hổng dependency riêng chưa chạy (chưa có pip-audit trong manifest).

File chính: `backend/app/ai/{__init__,extract,redact}.py`, `backend/tests/unit/test_{extract,redact}.py`, `.github/workflows/ci.yml`, README, spec 04/08, open-questions, PROGRESS.

ASSUMED: các mặc định #34–#36 đã ghi rõ, không có blocker. NOT TESTED: CI remote (chưa push), review độc lập, installer Windows, mọi bố cục/ngôn ngữ ngoài bộ giả và OCR production. Regex chưa hỗ trợ email quốc tế hoá hoặc email bị OCR tách; heuristic cột chưa bảo đảm mọi CV thực tế. Không đổi frontend nên không chạy lại frontend/E2E. Cảnh báo upstream Starlette/httpx giữ nguyên theo #13, không tắt. Chờ `Review T08`, CI xanh và merge; chưa chuyển task sang `done`.

## T07 · 2026-11-08 · review

VERIFIED: triển khai T07 theo `tasks/_implement.md` trên nhánh `task/T07-storage-upload-celery`; T05 đã `done`, working tree sạch trước khi bắt đầu. Giữ trạng thái `review` đến khi được duyệt và merge vào main.

- Thêm interface `Storage`, LocalStorage và S3Storage (boto3). Key UUID hex ngẫu nhiên không chứa tên gốc; local chặn traversal/symlink và tạo file riêng, S3 không cấp public URL. S3 có timeout/retry hữu hạn, đóng stream đọc, lỗi storage chung không lộ path/credential/provider. Thêm đúng dependency boto3 theo task cùng lockfile; metadata license mới là Apache-2.0/MIT.
- API multipart nhận 1–50 file, tối đa 10 MiB/file; magic bytes PDF/DOCX/JPEG/PNG, kiểm content type Word/macro/VBA, từ chối ZIP mã hoá/traversal/trùng entry/quá giới hạn giải nén. Trả kết quả từng index và lỗi tiếng Việt riêng, không phản chiếu tên/nội dung file lỗi. Tên gốc chỉ là metadata đã bỏ path/control; storage/header tải về dùng UUID.
- SHA-256 unique và advisory transaction lock chống trùng cả khi upload đồng thời. Kiểm quyền bản ghi cũ trước trả duplicate; không đổi uploader/Job, không thêm object/activity/task, không phục hồi soft delete. File mới và activity `cv_uploaded` commit chung, cleanup object mới khi transaction lỗi. Không tạo Candidate/Application, parse hay chấm điểm trong T07.
- GET trạng thái/download kiểm quyền ở service qua `authorize`; recruiter theo Job upload hoặc application còn hiệu lực, file chưa gắn Job/Candidate chỉ uploader/admin/lead. Thu hồi membership không bị uploader vượt quyền. Soft delete file/ứng viên trả 404, thiếu quyền trả 403; không trả storage key, text, parsed JSON hay lỗi provider. Audit `view`/`download` chỉ định danh/IP kết nối hợp lệ; download commit audit sau đọc storage, trước trả byte. Attachment tên UUID, nosniff và no-store.
- Celery có ba exchange/routing key riêng `ai`, `email`, `default`, JSON-only; test eager/memory, dev/prod Redis. Publish sau commit, task chỉ nhận UUID và dùng session riêng để đổi pending → done idempotent. Lỗi publish đặt failed bằng UPDATE có điều kiện, không ghi đè done; upload lại cùng file retry được lỗi publish này, giữ ID/activity. Worker dùng logging PII chung. Smoke phát hiện binding mặc định chung; đã sửa và bổ sung test gửi thông điệp thật qua memory broker để chứng minh AI chỉ tới queue ai.
- Cập nhật README, spec 01/03/07/08, mặc định #30–#33. Không đổi schema DB/KPI/UI, migration head vẫn `0003_core_data_model`; không sửa skill thư viện, không thêm service, không gửi email hay gọi AI/provider bên ngoài.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Upload 3 file hợp lệ + executable đổi đuôi PDF → 3 tạo, 1 lỗi tiếng Việt | VERIFIED — đạt | `test_mixed_upload_duplicate_status_download_and_audit`: PDF/DOCX/PNG giả hợp lệ, MZ giả bị từ chối; ba snapshot pending, GET eager done, đúng ba activity/object/record. Có test JPEG, 10 MiB, 50/51 file, DOCM và macro đổi đuôi |
| Upload lại cùng file không tạo bản ghi mới | VERIFIED — đạt | Test mixed upload kiểm cùng ID, ba record/object/activity sau upload lại; `test_concurrent_upload_publishes_after_commit_and_worker_uses_own_connection` chạy hai upload đồng thời trên DB tạm, một record/object/activity, worker kết nối riêng thấy record đã commit |
| Recruiter không có quyền download → 403 | VERIFIED — đạt | `test_unauthorized_recruiter_cannot_read_download_or_probe_duplicate`, test thu hồi membership/uploader/owner, quyền Candidate qua Application và soft delete; duplicate không lộ ID/metadata |
| Audit có bản ghi download | VERIFIED — đạt | Test mixed upload đối chiếu action/entity/file/actor cho cả ba download; lỗi storage/không có quyền không ghi audit download; GET metadata có audit view |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, dùng dịch vụ local có sẵn, giữ volume/dữ liệu dev.
- `uv sync`: pass, 74 package resolve/73 package kiểm tra. `uv run alembic upgrade head`: pass; `uv run alembic current`: `0003_core_data_model (head)`. Test migration DB trống/rollback cũ vẫn pass.
- `uv run pytest`: lượt chốt **298 passed, 1 warning**, không skip; gồm **50 test T07** và toàn bộ 248 test cũ. PostgreSQL localhost thật, Celery eager/memory; S3 Stubber và bộ chặn mạng ngoài của fixture chung. Các lượt theo phần: 29 test storage/validation, 44 rồi 47 test T07; sau sửa binding, 50 test T07 pass và full suite chạy lại pass.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 78 file đã format. `uv run mypy app`: pass, 48 source file. `uv run ruff check ../eval`, `uv run ruff format --check ../eval`: pass, 4 file.
- Với `APP_ENV=test`, `uv run celery -A app.workers.celery_app worker -Q ai,email,default -l info -P solo`: worker ready, đăng ký `process_cv_file`, ba binding riêng ai/ai, email/email, default/default. Dừng bằng Ctrl+C sau smoke; không đọc queue dev, không gọi provider. Đây là smoke memory; chưa kiểm worker Redis bằng subprocess.
- `git diff --check`: sạch. Tự review theo secure-code-review: quyền/CSRF ở cả endpoint và service, duplicate có kiểm quyền, file không public, log không có CV/tên gốc/PII, lỗi không lộ provider; sửa race trạng thái publish và binding queue, có test hồi quy. Không còn finding đã xác nhận chưa xử lý. Kiểm metadata license của năm package mới: Apache-2.0/MIT; `pip-audit` chưa có trong môi trường nên không khẳng định đã quét lỗ hổng dependency.

File chính: `backend/app/{storage/*,workers/*,api/cv_files.py,services/cv_files.py,services/cv_validation.py,schemas/cv_files.py,core/permissions.py,main.py}`, `backend/tests/{api/test_cv_files.py,api/test_cv_worker.py,unit/test_storage.py,unit/test_cv_validation.py,unit/test_celery_app.py,cv_helpers.py}`, manifest/lockfile, README, spec và PROGRESS.

ASSUMED: mặc định #30–#33 đã ghi rõ, không có blocker. NOT TESTED: CI remote (chưa push), review độc lập, S3/MinIO runtime (hoãn theo quyết định #8), worker Redis trong process thật, benchmark production và automated dependency vulnerability audit. Frontend/E2E không bị ảnh hưởng nên không chạy lại. Khoảng crash giữa commit DB và publish chưa có outbox/reconciliation trong phạm vi T07; xem #33 trước production. Pipeline CV thật thuộc T10. Chờ `Review T07`, CI xanh và merge; chưa chuyển sang `done`.

## T06 · 2026-11-08 · review

VERIFIED: triển khai đúng phạm vi T06 theo `tasks/_implement.md` trên nhánh `task/T06-synthetic-vietnamese-cvs`; T01 đã `done`, working tree sạch trước khi bắt đầu. Hoàn thành triển khai, giữ trạng thái `review` đến khi được duyệt và merge vào main.

- Bộ sinh `eval/generate_synthetic_cvs.py` chạy offline qua uv, có `--count`, `--seed`, `--out`. Nguồn giả gồm tên nam/nữ trong ba nhóm vùng miền, trường/công ty ghi rõ Mô phỏng/Giả lập, sáu nhóm nghề backend/frontend/kế toán/kinh doanh/marketing/nhân sự. Email chỉ `@example.com`, SĐT mẫu `09xx 000 xxx`; không lấy dữ liệu người thật, gọi provider hay ghi trường CV/liên hệ vào log.
- Sinh sẵn **60 CV** (35 PDF, 25 DOCX), mỗi bố cục 10 CV: một cột, hai cột, bảng, khối màu đại diện giả, tiếng Anh, PDF scan chỉ có ảnh với xoay nhẹ/nhiễu có seed. Tổng `data/sample_cvs/` **9.762.667 byte**, dưới 30 MB. Tên/trường/liên hệ/kỹ năng/kinh nghiệm/học vấn trong tài liệu số được test đối chiếu với nhãn.
- Contract fixture version 1 trong `eval/schemas.py`: 60 file `<id>.json` đủ dữ liệu parse, năm Job trong `jobs.json` và **300** nhãn `expected_level`; ma trận ở jobs và từng CV khớp nhau. Nhãn gồm 270 low, 15 medium, 15 high. Giữ schema parse production/quy tắc scoring ở các task sau; các kịch bản nhãn giả chưa phải nhãn chuyên gia HR.
- Metadata/ngày tham chiếu/random cố định, ZIP DOCX chuẩn hoá timestamp/thứ tự entry. Commit Noto Sans chính thức kèm OFL; PDF nhúng toàn bộ font và khối ảnh DOCX dùng BMP để giữ byte giữa Windows/Linux. Thư mục output có dữ liệu không khớp bị từ chối, không tự xoá file cũ. CLI lỗi schema dùng thông báo chung để không phản chiếu input.
- Thêm đúng ba dependency theo T06: python-docx, PyMuPDF, Pillow (lxml phụ thuộc của python-docx), cập nhật uv.lock; pytest import được package eval ở gốc repo. CI lint cả eval ngoài backend. Hướng dẫn tại eval/README.md và README; cập nhật contract fixture/spec kiểm thử ở spec 04/08 và mặc định #27–#29. Không đổi DB/API/UI/KPI hoặc skill thư viện.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Cùng seed cho kết quả giống hệt | VERIFIED — đạt | `test_same_seed_reproduces_every_committed_byte` so SHA-256 **121 file** sau sinh lại với fixture; seed 17 sinh hai thư mục khớp byte cả DOCX/scan, đổi seed 18 đổi kết quả. 22 test dữ liệu trên Linux cũng pass với chính fixture Windows và cùng uv.lock. CLI qua uv sinh bộ riêng ở var/ được so SHA-256: 121 file, 0 lệch |
| Mọi email @example.com; không có công ty thật nổi tiếng | VERIFIED — đạt | Test validate cả 60 nhãn, email/phone duy nhất, phone đúng mẫu; tất cả employer thuộc danh sách cố định sáu tên `Công ty Giả lập ...`. Test đọc lại nội dung 50 CV số xác nhận các trường liên hệ/công ty trong tài liệu khớp nhãn |
| Mỗi CV có nhãn tương ứng, nhãn hợp lệ theo schema | VERIFIED — đạt | `test_committed_cvs_have_valid_matching_labels_and_complete_job_matrix`: đủ 60 cặp CV/JSON, đúng năm Job và 300 nhãn hợp lệ/khớp; test schema từ chối giá trị sai, file ID sai, trường thừa, matrix thiếu hoặc Job trùng. `uv run pytest`: **248 passed**, gồm **23** test T06 |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass; giữ nguyên dịch vụ/volume dev có sẵn.
- `uv sync`: pass, 69 package resolve/68 package kiểm tra, manifest/lockfile đồng bộ.
- `uv run alembic upgrade head`: pass trên DB local, giữ head `0003_core_data_model`; T06 không có migration mới. Suite kiểm chứng migration DB trống/rollback và schema cũ vẫn pass.
- `uv run python ../eval/generate_synthetic_cvs.py --count 60 --seed 20261108 --out ../var/t06-cli-samples`: pass tại backend; đối chiếu SHA-256 với data/sample_cvs: **121 file, 0 khác biệt**. Bộ commit được sinh bằng cùng script/count/seed vào data/sample_cvs.
- `uv run pytest`: lượt cuối **248 passed, 1 warning**, không skip; PostgreSQL/Redis localhost thật cho test cũ, T06 dùng file giả cục bộ và chặn mạng ngoài. Warning upstream Starlette/httpx được giữ nguyên.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 61 file đã format. `uv run ruff check ../eval`, `uv run ruff format --check ../eval`: pass, 4 file đã format. `uv run mypy app`: pass, 37 file.
- Linux: `docker run --rm` dùng image `ghcr.io/astral-sh/uv:python3.12-bookworm-slim` (digest `sha256:e5b65587bce7de595f299855d7385fe7fca39b8a74baa261ba1b7147afa78e58`), repo mount chỉ đọc, venv/cache trong /tmp; `uv sync --frozen` chuẩn bị dependency, sau đó `uv run --offline pytest tests/unit/test_synthetic_cvs.py -q`: **22 passed, 1 warning**, gồm so byte mọi fixture với Windows. Lượt này trước khi thêm test lỗi CLI cuối; thay đổi lỗi CLI không đổi byte CV/JSON.
- Lượt đầu 20/22 test pass: test đọc text phát hiện font CJK thiếu glyph tiếng Việt và scan bị thiếu nét; sửa bằng Noto Sans có giấy phép, không giảm test. Đối chiếu Linux đầu phát hiện 30 file khác byte do tag font subset và nén PNG của Pillow; sửa nhúng font đầy đủ/BMP, sau đó toàn bộ 22 test dữ liệu Linux pass. Một lần chuẩn bị Linux lỗi rename cache trên mount Windows; chuyển cache vào /tmp thành công. Test hồi quy lỗi CLI ban đầu tái hiện input bị phản chiếu; thêm xử lý ValidationError chung, lượt cuối 248 test pass.
- `git diff --check`: sạch. Kiểm UTF-8 không BOM/LF/newline cuối cho 65 file code/test/doc/JSON trọng tâm: pass. Kiểm bổ sung nguồn employer/email trên 60 nhãn: pass. Quan sát bản render PDF hai cột/bảng/scan sau sửa font: đọc được tiếng Việt, scan có nghiêng/nhiễu.
- Tự review diff: đúng scope T06, toàn bộ CV/liên hệ/employer là dữ liệu sinh giả, font kèm license, không secret/dữ liệu thật/provider hay thay đổi test cũ để giảm tiêu chí; thông báo CLI không phản chiếu CV. Không còn finding đã xác nhận chưa xử lý.

File chính: `eval/generate_synthetic_cvs.py`, `eval/schemas.py`, `eval/README.md`, `eval/assets/{NotoSans-Regular.ttf,OFL.txt}`, `data/sample_cvs/*`, `backend/tests/unit/test_synthetic_cvs.py`, `backend/{pyproject.toml,uv.lock}`, `.github/workflows/ci.yml`, README, spec 04/08, open-questions và PROGRESS.

ASSUMED: mặc định nhỏ #27–#29 đã ghi rõ; không có blocker. NOT TESTED: CI remote (chưa push), review độc lập, OCR thật (T08), bộ đánh giá AI production (T31), nhãn chuyên gia, hình thức DOCX giữa các trình đọc và khả năng giữ byte sau nâng dependency/nền tảng khác. Frontend/E2E không bị ảnh hưởng nên không chạy lại. Chờ `Review T06`, CI xanh và merge; chưa chuyển task sang `done`.

## T05 · 2026-11-08 · review

VERIFIED: thực hiện đúng T05 theo `tasks/_implement.md` trên nhánh `task/T05-core-data-model`; T04 đã `done`, working tree sạch trước khi bắt đầu. Hoàn thành triển khai, giữ trạng thái `review` cho đến khi được duyệt và merge vào main.

- Enum/model và revision mới `0003_core_data_model` cho đúng 10 bảng: hiring_units, jobs, job_members, candidates, cv_files, applications, stage_events, activities, ai_feedback, audit_log. Tái sử dụng users T04; không sửa migration đã merge, không thêm dependency/service hay endpoint. UUID v4, timestamp UTC, JSONB, FK không cascade xoá cứng, soft delete các bảng dữ liệu ứng viên và ràng buộc/index theo spec 02.
- Cả jobs/candidates dùng vector(EMBEDDING_DIM), cấu hình dimension phải dương. Trigger cập nhật search_tsv bằng simple + public.unaccent từ tên/chức danh/kỹ năng, kể cả khi sửa trực tiếp search_tsv; GIN full-text, HNSW vector_cosine_ops. Không khai báo IMMUTABLE giả cho unaccent. Unique application chỉ áp dụng khi deleted_at IS NULL; feedback và membership có unique key phục vụ upsert/chống trùng.
- Schema đọc cho 10 bảng, không xuất storage_key, text/parsed_json CV, embedding/search_tsv hay lỗi parse thô. Schema audit IP dùng kiểu địa chỉ IP tương thích đối tượng PostgreSQL trả về; serialize JSON thành chuỗi.
- authorize() nhận Job/Candidate/Application và session, truy vấn ownership/membership theo ID từ DB. Recruiter chỉ truy cập ứng viên qua application chưa xoá ở Job được phép; application.owner_id không tự cấp quyền Job. Thu hồi membership có hiệu lực ở lần kiểm tiếp; không autoflush owner chưa lưu khi kiểm quyền. Giữ ma trận admin/lead, kho CV chung và ResourceScope nội bộ T04.
- log_activity() add/flush trong transaction của caller, không tự commit; actor null cho hệ thống. Sao chép payload, từ chối khoá CV/PII và JSON không hợp lệ, không phản chiếu input. Caller phải kiểm quyền và không sao chép CV vào trường tự do.
- Hoàn thành nhắc việc review T02 N1: logging che full_name/name/candidate_name/address/phone_number/date_of_birth, gồm hậu tố, hoa/thường, gạch ngang, mapping lồng nhau/JSON/extra/key=value; vẫn giữ metadata chẩn đoán.
- Cập nhật spec 02/07/08, câu hỏi #22–#26 và README: null/default/soft delete, contract helper/schema, quyền theo DB, rollout/rollback và trình tự đổi dimension. Không sửa UI/KPI hay các task sau.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| alembic upgrade head và downgrade base chạy được | VERIFIED — đạt | Test migration upgrade → downgrade base → upgrade trên DB trống, kiểm không sót bảng/enum/function và giữ extension; CLI thật `uv run alembic upgrade head`, `uv run alembic downgrade base`, `uv run alembic upgrade head` cũng pass trên DB tạm riêng; dimension=8 cho cả hai vector được kiểm riêng |
| Tạo bản ghi mỗi bảng; unique application; full-text không dấu; vector top-k; recruiter không có quyền Job bị từ chối | VERIFIED — đạt | `uv run pytest`: **225 passed**, gồm 60 test mới trong test_core_data.py: đủ 10 bảng/schema đọc; duplicate active bị từ chối, soft delete cho phép tạo lại và restore trùng bị chặn; nguyen khớp Nguyễn, update xoá token cũ; cosine top-2 đúng thứ tự; EXPLAIN dùng được GIN/HNSW; 36 ô role/relation/action trên DB và test quyền ứng viên/thu hồi/soft delete |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, ba dịch vụ local sẵn có đang chạy; không xoá volume/dữ liệu dev.
- `uv sync`: pass, 65 package resolve/64 package kiểm tra; không thay đổi manifest/lockfile.
- `uv run alembic upgrade head`: pass trên DB dev, head `0003_core_data_model`.
- `uv run pytest`: **225 passed, 1 warning**, không skip; PostgreSQL/Redis thật trên localhost, fixture transaction rollback, provider AI giả, chặn mạng ngoài. Test schema so sánh model với migration vẫn pass.
- Lượt test theo phần đầu tiên: 151 pass, hai lỗi ở schema đọc IP và test truyền extra.name (khóa dự trữ của Python logging). Đã sửa schema IP và kiểm name ở các log shape Python cho phép; toàn bộ suite trên đã pass sau sửa, không giảm tiêu chí/skip test.
- `uv run ruff check .`, `uv run ruff format --check .`: pass, 60 file đúng định dạng. `uv run mypy app`: pass, 37 file.
- `.\.venv\Scripts\python.exe -u ../var/t05_verify_migrations.py` tại backend: pass; artifact local gọi đúng ba CLI upgrade/downgrade/upgrade trên DB mới `hr_ats_test_t05_cli_<uuid>` từ template0, kiểm head/schema sau từng bước và dọn đúng DB vừa tạo. Các lượt helper đầu gặp kết nối chưa có timeout đã được dừng đúng process và dọn đúng DB tạm sau khi xác minh; lượt cuối đặt connect_timeout cho mọi kết nối và exit 0. Không chạy downgrade trên hr_ats/hr_ats_test. Artifact ở var/ được gitignore.
- `git diff --check`: sạch. Tự review theo secure-code-review: SQL có tham số, quyền resource truy vấn DB, không cascade xoá dữ liệu, không raw CV/storage/PII trong log/schema công khai mới, không có dữ liệu/secret thật hoặc dependency mới. Không còn finding đã xác nhận chưa xử lý trong phạm vi T05.

File chính: `backend/app/models/{enums,mixins,jobs,candidates,applications,activity}.py`, `backend/migrations/versions/0003_core_data_model.py`, `backend/app/schemas/core.py`, `backend/app/core/{permissions,logging,config}.py`, `backend/app/services/activity.py`, `backend/tests/api/{test_core_data,test_database}.py`, `backend/tests/unit/test_logging.py`, README, spec 02/07/08, open-questions và PROGRESS.

ASSUMED: các mặc định nhỏ #22–#26 đã ghi rõ, không có blocker. Không tự tính consent/retention, không triển khai pipeline/endpoint của task sau.

NOT TESTED: CI remote (chưa push), review độc lập, benchmark dữ liệu production và migration thay đổi dimension trên dữ liệu thật. Frontend/E2E không bị ảnh hưởng bởi T05 (không thay endpoint/UI), không chạy lại. Cảnh báo upstream Starlette/httpx giữ nguyên như T02/T04, không tắt. Chờ `Review T05`, CI xanh và merge; chưa chuyển trạng thái `done`.

## T04 · 2026-11-08 · review

VERIFIED: triển khai T04 theo `tasks/_implement.md` trên nhánh `task/T04-auth-users-permissions`. T02/T03 đã `done`, working tree sạch trước khi bắt đầu. Hoàn thành triển khai, giữ trạng thái `review` cho đến khi được duyệt và merge vào main.

- Model/migration `users`: UUID, enum role, email lowercase unique/CHECK, Argon2id, trạng thái hoạt động, thời gian đăng nhập, bộ đếm sai, khoá tạm và phiên bản thu hồi token. Chỉ bổ sung chi tiết kỹ thuật phục vụ auth, chưa tạo bảng nghiệp vụ T05.
- API login/me/refresh/logout/change-password, bootstrap CSRF và list/create/patch users. JWT HS256 access 30 phút/refresh 7 ngày, cookie HttpOnly/SameSite=Lax/Secure khi prod; CSRF double-submit có chữ ký và gắn với phiên. Thu hồi token đã sao chép khi logout/đổi quyền/khoá/đổi mật khẩu; refresh chống replay. Khoá 15 phút sau 5 lần sai, cập nhật có row lock. Phiên bản cấp JWT được chụp trước commit để tránh nhận nhầm phiên đồng thời.
- `authorize(user, action, resource)` kiểm ma trận vai trò, mặc định từ chối; interface owner/member cho T05. Admin quản lý user, không cho tự khoá/tự bỏ quyền; CLI tạo admin hỏi mật khẩu hai lần, không in thông tin đăng nhập. Quản lý user có advisory transaction lock trước row lock actor để tránh deadlock khi hai admin sửa nhau.
- UI `/login`, bảo vệ route, hiển thị tên/đăng xuất, admin quản lý user tại `/settings` (phân trang, tạo, đổi vai trò, khoá/mở khoá có xác nhận). Recruiter không thấy Cài đặt và bị chuyển về Tổng quan khi mở URL trực tiếp; lead không có màn Người dùng. Tất cả chuỗi mới ở `vi.ts`; lỗi không phản chiếu message server. API client gộp refresh trong cùng tab và thử lại một lần; xoá query cache khi đổi tài khoản/đăng xuất.
- Cập nhật contract/spec 02/03/05/07/08, câu hỏi #18–#20, hướng dẫn CLI và nghiệm thu bằng DB tạm trong README. Không thêm dependency, không đổi stack, không sửa skill thư viện.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| API đăng nhập đúng/sai, khoá sau 5 lần, refresh, logout, recruiter `/users` 403, thiếu CSRF 403 | VERIFIED — đạt | `uv run pytest`: **152 passed**, gồm auth/users/concurrency; thêm bảng quyền, CLI, JWT hết hạn/sai loại/sai chữ ký, CSRF giả/khác phiên và thu hồi token |
| Đăng nhập UI vào được các trang; recruiter không thấy Cài đặt | VERIFIED — đạt | `npx playwright test`: **2 passed**, Chromium 1280×800 với API/Postgres thật trên DB tạm; admin đi đủ các trang, tạo/đổi quyền/khoá/mở khoá; recruiter `/users` 403, URL Cài đặt chuyển về Tổng quan; access mất được refresh, logout chặn truy cập lại |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, giữ các dịch vụ dev sẵn có.
- `uv sync`: pass, lockfile/dependency không thay đổi.
- `uv run alembic upgrade head`: pass trên DB dev, head `0002_users`. Pytest còn kiểm chứng upgrade → downgrade → upgrade từ DB trống, giữ extension và model khớp schema.
- `uv run pytest`: **152 passed, 1 warning**; không skip. Test khoá đăng nhập 5 request đồng thời không mất bộ đếm; 2 refresh cùng token chỉ 1 thành công. Dữ liệu giả, chỉ mạng localhost, không gọi LLM/embedding hay API bên ngoài.
- `uv run ruff check .`, `uv run ruff format --check .`: pass (50 file). `uv run mypy app`: pass (29 file).
- `npm ci`: pass, 536 package, **0 vulnerabilities**; giữ cảnh báo deprecation upstream của ESLint/whatwg-encoding.
- `npm run lint`, `npm run typecheck`: pass. `npm test`: **47 passed**; có guard, ẩn quyền Cài đặt, refresh đồng thời, lỗi thu hồi phiên và kiểm chuỗi JSX/i18n.
- `npm run build` với `NEXT_TELEMETRY_DISABLED=1`: pass, gồm `/login` và `/settings` mới.
- `uv run python -m tests.auth_browser_server`, `npm run dev`, `npx playwright test`: **2 passed**; server fixture migrate/seed tài khoản giả trên DB `hr_ats_test_t04_<uuid>`, API localhost:8000, frontend localhost:3000. Đã xem ảnh `var/t04-users.png`: tiếng Việt rõ, bảng 5 cột, đúng trạng thái/quyền, không tràn ở 1280px. Artifact nằm ngoài git.
- Sau nghiệm thu đã dừng đúng hai server kiểm thử và xoá duy nhất DB tạm T04 đã xác minh; kiểm tra DB `hr_ats`/`hr_ats_test` vẫn còn. Dịch vụ Docker dev được giữ lại.
- `git diff --check`: sạch. Tự review theo checklist `secure-code-review`: kiểm quyền tại service, validation input, cookie/JWT/CSRF, replay, transaction đồng thời, không log body/token/email/mật khẩu, không có PII/secret thật trong thay đổi. Regression test cho CSRF không hợp lệ và phiên bản JWT khi có phiên mới xen giữa; không còn finding đã xác nhận chưa xử lý trong phạm vi T04. Không thêm dependency; backend dependency audit riêng chưa chạy (không có công cụ audit trong manifest).

ASSUMED: mặc định kỹ thuật #18–#20: một phiên hoạt động/tài khoản, refresh có thời hạn 7 ngày kể từ lần cấp gần nhất, password mới 12–128 ký tự, web/API cùng hostname, không tự khoá/bỏ quyền admin, chưa ghi audit nghiệp vụ trước T17. Không có blocker.

NOT TESTED: GitHub Actions remote (chưa push), review độc lập, production HTTPS/reverse proxy và các luồng nghiệp vụ sau T04. Cảnh báo upstream Starlette TestClient/httpx vẫn giữ nguyên như T02, không tắt cảnh báo. Membership truy vấn DB thuộc T05; seed toàn hệ thống/E2E nghiệp vụ thuộc T18. Chờ `Review T04`, CI xanh và merge; không tự merge/push task nhạy cảm.

## T03 · 2026-11-08 · review

VERIFIED: triển khai đúng phạm vi T03 theo `tasks/_implement.md` trên nhánh `task/T03-frontend-skeleton`. T01 đã `done`, working tree sạch trước khi bắt đầu. Chờ review và merge; chưa chuyển task thành `done`.

- Next.js 15.5.29 App Router, React 19, TypeScript strict, Tailwind 3.4, TanStack Query; ESLint + Prettier, Vitest + Testing Library, Playwright; lockfile npm và scripts dev/build/start/lint/typecheck/test/format. Typecheck sinh kiểu route bằng `next typegen` trước `tsc`; không commit `.next/`, `next-env.d.ts` hay cache.
- Bộ shadcn/ui từ CLI chính thức: button, input, table, dialog, sheet (drawer), sonner (toast), badge, tabs, select, dropdown-menu. Nhãn đóng và nhãn trợ năng toast đều lấy từ `vi.ts`; bỏ dependency theme không dùng. Component chung: `AiLevelBadge` bốn mức đúng nhãn/màu, `EmptyState`, `ConfirmDialog`, `PageHeader`.
- Thanh bên sáu mục, trạng thái đang chọn, liên kết bỏ qua điều hướng bằng bàn phím, vùng tài khoản chưa đăng nhập; sáu trang rỗng có hướng dẫn và liên kết hoạt động, loading/error/404 tiếng Việt. Chưa thêm thao tác nghiệp vụ hay dữ liệu giả làm dữ liệu thật.
- `vi.ts` có `t()` giới hạn key bằng TypeScript; test kiểm tra key/kiểu trả về và dùng AST để phát hiện chuỗi JSX/nhãn trợ năng viết cứng. API client gửi cookie, gắn CSRF cho request thay đổi dữ liệu, giữ FormData/signal, xử lý phản hồi rỗng, lỗi và huỷ request. Không hiển thị raw message từ server, không log payload/token.
- `ConfirmDialog` chỉ gọi thao tác sau nút xác nhận, chặn đóng/gửi lặp khi đang xử lý, giữ mở khi lỗi; focus ban đầu vào Huỷ và trả về nút mở khi đóng. Regression test tái hiện lỗi trả focus trước khi sửa.
- Thêm job CI frontend: npm ci → lint → typecheck → test → build. README hướng dẫn dev, biến môi trường riêng của frontend, cách dùng API client và kiểm tra. Giữ Next.js 15 theo spec; override có phạm vi cho PostCSS 8 và minimatch 11 để xử lý audit dependency lồng nhau, không đổi framework.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| `npm run dev` mở các trang, điều hướng bằng thanh bên | VERIFIED — đạt | Dev server localhost:3000 chạy; Chromium click đủ sáu mục, tiêu đề/trạng thái đang chọn/trạng thái rỗng đúng, tải trực tiếp cả sáu trang HTTP 200; liên kết hành động hoạt động. Bố cục 1280×800 không tràn, skip link dùng được bằng bàn phím, 404 tiếng Việt, không lỗi JavaScript hay request ngoài localhost |
| Lint, typecheck, test pass; có test `AiLevelBadge` và `t()` | VERIFIED — đạt | `npm run lint`, `npm run typecheck` pass; `npm test`: **39 passed**, 5 file; test đủ bốn mức AI và kiểm tra kiểu key dịch; thêm test API client và hộp xác nhận |
| Không có chuỗi hiển thị viết cứng ngoài `vi.ts` | VERIFIED — đạt trong phạm vi frontend | Test AST `src/test/i18n-usage.test.ts` pass; tự review text/metadata/aria-label, nhãn Dialog/Sheet/Sonner, thông báo lỗi và màn hình thực tế |

### Lệnh kiểm chứng

- `npm ci`: pass, 536 package được cài từ lockfile, audit **0 vulnerabilities** (cho phép truy cập registry chỉ trong bước cài dependency; test không gọi mạng ngoài). Đã kiểm tra `npm ls postcss minimatch`: PostCSS 8.5.32 dùng chung, parser ESLint dùng minimatch 11.0.5, không còn dependency invalid.
- `npm run lint`: pass, ESLint không warning; toàn bộ file khớp Prettier.
- `npm run typecheck`: pass (`next typegen && tsc --noEmit`).
- `npm test`: **39 passed**, không skip; fetch được mock, dữ liệu test chỉ là chuỗi/token tổng hợp, không gọi LLM/embedding hay mạng ngoài.
- `npm run build` với `NEXT_TELEMETRY_DISABLED=1`: pass; sáu trang rỗng, 404 và icon được build tĩnh. Không cần API đang chạy hoặc API key.
- `npm run dev` và `npm run start`: ready ở localhost:3000; smoke trình duyệt pass trên cả dev và production. `npx playwright install chromium` chuẩn bị trình duyệt; `node ../var/t03-browser-smoke.mjs` tại `frontend/`: pass các kiểm tra trình duyệt nêu trên. Đã xem ảnh 1280×800 sau khi hiệu ứng chuyển màu kết thúc: chữ tiếng Việt rõ, mục đang chọn đúng màu, không tràn. Script smoke và ảnh `var/t03-overview.png` chỉ là artifact local được gitignore; không thêm test E2E vào repo theo phạm vi T03. Các server kiểm chứng đã được dừng.
- `git diff --check`: sạch. Tự review: không đổi API/schema/KPI, không có CV, thông tin liên hệ hay secret thật trong thay đổi; chỉ sửa frontend, CI và tài liệu liên quan.

File chính: `frontend/package.json`, `package-lock.json`, `src/app/`, `src/components/`, `src/i18n/vi.ts`, `src/lib/api.ts`, các cấu hình/test frontend, `.github/workflows/ci.yml`, `.gitignore`, README, spec 08, câu hỏi mở và `tasks/PROGRESS.md`.

ASSUMED: các mặc định nhỏ ghi ở câu hỏi #15–#17 (base URL/CSRF, tài khoản và trang rỗng trước T04, lựa chọn Sonner/Tailwind). Không có blocker. Auth, quyền Cài đặt và cấp/kiểm tra CSRF do T04 hoàn thiện.

NOT TESTED: GitHub Actions trên remote (chưa push), E2E nghiệp vụ có backend/seed (T18). Backend test/lint/migration không áp dụng vì T03 không sửa backend hay schema. Cài dependency có cảnh báo deprecation của ESLint 9 và `whatwg-encoding` từ jsdom; không tắt cảnh báo, không nâng major ngoài bộ Next.js 15; lint/test/build đều pass.

## Bảo trì script · 2026-11-08 · cờ Codex CLI

VERIFIED: log `var/auto-task/run-20261108-122052.log` ghi lỗi `unexpected argument '--full-auto'`. Tái hiện trên Codex CLI npm 0.167.0: cờ cũ trả exit 2 ngay khi phân tích tham số, trước khi triển khai T03.

- Đổi sang `--approve-for-me` trong `scripts/auto-task.ps1` và `scripts/run-task.ps1`; giữ tham số PowerShell `-FullAuto` của script chạy một task. Theo [OpenAI Docs](https://learn.chatgpt.com/docs/non-interactive-mode#permissions-and-safety), cờ này dùng sandbox `workspace-write` và chuyển yêu cầu cấp quyền qua bước xét duyệt tự động.
- Kiểm chứng: parser PowerShell 5.1 đọc cả hai script không có lỗi; CLI thật chấp nhận bộ tham số tự động và mặc định với `--version`, đều exit 0; `git diff --check` sạch. Kiểm tra tham số không gọi mô hình.
- NOT TESTED: chưa chạy lại toàn luồng triển khai, review, CI và merge. Giữ nguyên trạng thái task; chưa triển khai T03 trong lần sửa script này. Cần commit thay đổi trước khi chạy lại vì `auto-task.ps1` yêu cầu repo sạch.

## T02 · 2026-11-08 · review · Fix round 1

VERIFIED: sửa F1–F7 trong `tasks/reviews/T02.md` theo `tasks/_fix.md`; giữ nhánh `task/T02-backend-skeleton`, chờ review lại trước khi merge.

- Giữ stack file/dòng/hàm đã lọc thay vì bỏ toàn bộ traceback; không giữ message exception, source, locals hay đường dẫn đầy đủ.
- Bỏ `create_all` khỏi fixture; schema chỉ qua Alembic, có đối chiếu model/schema và test phát hiện thiếu table/column/index.
- Thu hẹp redaction để giữ metadata chẩn đoán và số thập phân; vẫn che email/SĐT/CV/secret key và giá trị nhạy cảm lồng nhau.
- Truyền Settings riêng của app tới DB/Redis; thêm guard key production và log HTTP chỉ có metadata an toàn.
- README ghi cách xử lý DB test khi sửa migration đã áp dụng; cập nhật spec 07/08 và câu hỏi #14. Không tự reset DB test hoặc thêm dependency.

Kiểm chứng cuối: `uv run pytest` **76 passed, 1 warning**; `uv run ruff check .`, `uv run ruff format --check .` (28 file), `uv run mypy app` (17 file), `uv run alembic upgrade head` đều pass. Test DB/migration riêng **7 passed**. Chạy thật Uvicorn thường và `--reload`: health, config, log HTTP đạt. `git diff --check` sạch; không còn DB tạm của T02, các tiến trình smoke đã dừng.

File chính: `backend/app/core/logging.py`, `errors.py`, `db.py`, `redis.py`, `config.py`, `middleware.py`, `backend/app/main.py`, fixture/test backend, README, spec 07/08, câu hỏi mở, `tasks/reviews/T02.md`. Báo cáo fix ghi từng finding, bằng chứng test và nguyên văn warning `httpx2` đã đối chiếu với source Starlette đang cài. Chờ review lại; trạng thái giữ `review`.

## T02 · 2026-11-08 · review

VERIFIED: hoàn thành triển khai theo `tasks/_implement.md` trên nhánh `task/T02-backend-skeleton`. Chờ review và merge trước khi chuyển trạng thái thành `done`.

### Thay đổi

- Python 3.12, uv và lockfile; đủ dependency backend/dev theo T02; cấu hình pytest, ruff (100 ký tự), mypy cơ bản cho `app/`.
- Settings đọc `.env` UTF-8 tại gốc repo, cấu hình mẫu theo spec 01, secret được che trong repr; storage tương đối tính từ gốc repo.
- Engine/session SQLAlchemy sync; Alembic lấy `DATABASE_URL`; migration đầu bật `vector`, `unaccent` bằng `IF NOT EXISTS`. Downgrade giữ extension do T01 có thể đã cấp sẵn; chưa thêm bảng nghiệp vụ.
- Hai endpoint hệ thống `/api/v1/health`, `/api/v1/config/public`; service kiểm tra DB/Redis với timeout; response model và schema lỗi trong OpenAPI. CORS chỉ origin cấu hình, kể cả phản hồi 500; docs/OpenAPI tắt ở prod.
- `AppError`, lỗi HTTP/validation/ngoài dự kiến trả envelope tiếng Việt; không phản chiếu input, exception detail hay stack trace.
- JSON logging che email/SĐT, dữ liệu nhạy cảm lồng nhau, PII trong khoá JSON và credential URL; loại nội dung exception/stack và access URL để tránh log dữ liệu cá nhân.
- Fixture chỉ dùng DB localhost `hr_ats_test`, transaction/savepoint rollback cả sau `session.commit()`, DB tạm riêng để test migration từ trạng thái trống. Provider AI giả, Celery eager/broker bộ nhớ, email trong bộ nhớ, chặn DNS/kết nối ngoài localhost. Toàn bộ dữ liệu test là giả.
- Cập nhật README, spec 03/08, câu hỏi #9–#13 và ignore cache kiểm thử.

File chính: `backend/pyproject.toml`, `backend/uv.lock`, `backend/app/main.py`, `backend/app/core/`, `backend/app/api/system.py`, `backend/app/services/system.py`, `backend/migrations/`, `backend/tests/`, `README.md`, `.gitignore`, `docs/specs/03-api.md`, `docs/specs/08-testing-quality.md`, `docs/specs/open-questions.md`.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Uvicorn chạy; health trả DB và Redis `ok` | VERIFIED — đạt | Chạy thật cả `uv run uvicorn app.main:app` và `uv run uvicorn app.main:app --reload`; HTTP localhost:8000 trả `{"status":"ok","db":"ok","redis":"ok"}`. HTTP config/public và CORS cũng đúng cấu hình |
| Pytest pass; có test health, định dạng lỗi, filter log che ví dụ giả trong T02 | VERIFIED — đạt | `uv run pytest`: 44 passed, 1 warning. Có integration test health trên PostgreSQL/Redis thật, lỗi 503, error envelope, validation không lộ input, log che email/SĐT và trường nhạy cảm lồng nhau |
| Ruff sạch; Alembic upgrade head chạy trên DB trống | VERIFIED — đạt | `uv run ruff check .` pass; `uv run ruff format --check .` 25 file đúng định dạng; `uv run mypy app` sạch 16 file. Lệnh CLI `uv run alembic upgrade head` chạy trên DB dev và DB tạm tạo từ `template0`, xác nhận đủ hai extension và revision head |

### Lệnh kiểm chứng

- `docker compose up -d db redis mailpit`: pass, ba dịch vụ đang chạy.
- `uv sync` (tại `backend/`): pass với Python 3.12.16; lockfile 65 package, 64 dependency cài trong venv. Đã chuẩn bị `uv` 0.13.7 và lệnh có trên PATH của máy.
- `uv run pytest`: lần cuối **44 passed, 1 warning**, không skip. Cảnh báo upstream `StarletteDeprecationWarning` về `httpx` được giữ nguyên, xem câu hỏi #13.
- `uv run ruff check .`: pass.
- `uv run ruff format --check .`: pass, 25 file đúng định dạng.
- `uv run mypy app`: pass, không có lỗi trên 16 file.
- `uv run alembic upgrade head`: pass trên DB dev local. Lặp lại đúng CLI trên DB tạm hoàn toàn mới từ `template0`: pass; kiểm tra `pg_extension` có `vector`, `unaccent`, `alembic_version` là `0001_enable_extensions`; DB tạm được dọn.
- `uv run uvicorn app.main:app` và `uv run uvicorn app.main:app --reload`: đều pass kiểm tra HTTP thật cho health/config/CORS. Chỉ tiến trình smoke test được dừng sau kiểm tra; không còn listener kiểm thử ở cổng 8000.
- Test Alembic integration: upgrade → downgrade → upgrade trên DB trống pass, giữ extension khi rollback; SQL offline đúng. Test session commit xác nhận dữ liệu vẫn nằm trong transaction ngoài và bị rollback sau test.
- Hai lỗi phát hiện khi tự review (PII trong khoá JSON, CORS của lỗi 500) có test tái hiện thất bại trước khi sửa; chạy lại regression và toàn bộ suite đều pass.
- `git diff --check`: pass. Kiểm tra offline các file thay đổi: UTF-8/LF, không BOM; không track `.env`, venv, file CV hoặc dữ liệu thật. Đã đọc toàn bộ diff mã nguồn/test/spec trước commit.
- Kiểm tra cleanup cuối: không còn DB `hr_ats_test_t02_*` hay bảng `t02_transaction_probe`; `hr_ats` và `hr_ats_test` được giữ lại.

### Câu hỏi / việc còn lại

- #9–#12 ghi các mặc định nhỏ về health lỗi, config trước stage/auth, downgrade extension và DB trống cho test migration.
- #13 là cảnh báo deprecation thư viện, không ảnh hưởng các tiêu chí nghiệm thu; chưa thêm `httpx2` ngoài spec và không tắt cảnh báo.
- Chờ quy trình `Review T02` và merge vào `main`. Auth theo T04, mô hình nghiệp vụ theo T05, worker thật theo T07; T02 chỉ triển khai nền đã mô tả.

## T01 · 2026-11-08 · done (chốt sau review)

Review độc lập: cả ba tiêu chí nghiệm thu đạt. Lỗi tải image MinIO không thuộc tiêu chí nghiệm thu (MinIO là profile tuỳ chọn); hoãn MinIO, dùng local storage cho tới khi triển khai thật (câu hỏi #8). Chuyển T01 từ `blocked` sang `done`.


## T01 · 2026-11-08 · blocked

VERIFIED: đã tạo cấu trúc thư mục theo spec 01 bằng `.gitkeep`; thêm Compose cho PostgreSQL 16 + pgvector, Redis 7, Mailpit và MinIO profile `s3`; volume DB/MinIO, cổng localhost, healthcheck DB/Redis và mount init SQL chỉ đọc. Script init tạo `vector`, `unaccent` trên `hr_ats` và `hr_ats_test`, chạy lại được. Thêm 35 biến mẫu đúng spec, quy tắc ignore dữ liệu/secret, EditorConfig UTF-8/LF và hướng dẫn dev. Không thêm code backend/frontend hoặc schema nghiệp vụ.

File chính: `docker-compose.yml`, `scripts/init-db.sql`, `.env.example`, `.gitignore`, `.editorconfig`, `README.md`, các `.gitkeep`, `docs/specs/open-questions.md`, `tasks/PROGRESS.md`.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Khởi động DB/Redis/Mailpit; extension và DB test tồn tại | VERIFIED — đạt | Lệnh chuẩn `docker compose up -d db redis mailpit` exit 0; `docker compose ps` cả ba healthy; truy vấn `psql` trả `vector`, `unaccent` và `hr_ats_test` |
| Mailpit web ở cổng 8025 | VERIFIED — đạt | `Invoke-WebRequest -Uri http://localhost:8025 -UseBasicParsing -TimeoutSec 10` trả HTTP 200, HTML chứa `Mailpit` |
| Không có `.env` hoặc dữ liệu thật trong repo | VERIFIED — đạt cho phạm vi thay đổi | Kiểm tra offline không có `.env` hay file CV; thư mục dữ liệu chỉ có `.gitkeep`; review toàn bộ file thay đổi chỉ có cấu hình mẫu và tài liệu |

### Lệnh kiểm chứng và kết quả

- `docker compose config --quiet` và `docker compose --profile s3 config --quiet`: pass.
- `docker compose up -d db redis mailpit`: pass sau khi khởi động Docker Desktop bằng `docker desktop start --detach`; các image dev được tải cho bước chuẩn bị môi trường.
- `docker compose ps`: DB, Redis, Mailpit đều healthy, đúng cổng localhost theo spec.
- `docker compose exec -T db psql -U hr -d hr_ats -v ON_ERROR_STOP=1 -c "SELECT extname FROM pg_extension WHERE extname IN ('vector', 'unaccent') ORDER BY extname;"`: trả đủ hai extension.
- `docker compose exec -T db psql -U hr -d hr_ats -v ON_ERROR_STOP=1 -c "SELECT datname FROM pg_database WHERE datname = 'hr_ats_test';"`: trả DB test.
- Truy vấn extension tương tự trên `hr_ats_test`: đủ hai extension.
- `docker compose exec -T db psql -U hr -d hr_ats -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/01-init.sql`: pass khi chạy lại, các extension đã có được giữ nguyên, không tạo trùng DB.
- `docker compose exec -T redis redis-cli ping`: `PONG`.
- `Invoke-WebRequest -Uri http://localhost:8025 -UseBasicParsing -TimeoutSec 10`: HTTP 200, nội dung trang Mailpit.
- `python -` (script kiểm tra offline qua stdin): pass — cấu trúc JSON từ Compose, profile S3, image/cổng/volume, đủ 35 tên và giá trị biến khớp spec 01, placeholder và không có `.env`/file CV/code ứng dụng. Kiểm tra ignore bằng `git check-ignore --no-index --stdin` với Git metadata tạm ngoài workspace: pass cho secret, runtime, dependency, báo cáo; `.env.example` và `var/.gitkeep` được giữ. UTF-8 không BOM, LF, newline cuối và không có whitespace thừa trên các file thay đổi: pass.
- `docker compose --profile s3 up -d minio`: fail ở bước pull image `minio/minio`, `pull access denied`.
- `docker manifest inspect quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z` và `docker manifest inspect quay.io/minio/minio`: đều không tìm thấy manifest.

NOT TESTED / không áp dụng cho T01: pytest, ruff, mypy, Alembic, npm test/lint/typecheck và E2E; chưa có manifest/code ứng dụng, thuộc T02/T03 và các task sau. Truy vấn DB, Redis và HTTP kiểm chứng runtime chỉ kết nối dịch vụ localhost; script offline không gọi LLM/embedding hoặc mạng ngoài. Việc tải image và tra metadata registry là bước chuẩn bị môi trường riêng. Workspace không có Git repository nên không tạo nhánh; kiểm tra ignore dùng metadata tạm và không khởi tạo `.git` trong workspace.

### Câu hỏi và việc còn lại

- Câu hỏi #5–#7 ghi các mặc định nhỏ: biến `.env` mỗi dòng, tài khoản mẫu MinIO, ngoại lệ `var/.gitkeep`.
- Blocker #8: cần duyệt nguồn image MinIO hoặc phạm vi build từ source upstream. [MinIO chính thức](https://github.com/minio/minio#source-only-distribution) hiện chỉ hướng dẫn phân phối source; không tự thay dịch vụ hoặc thêm quy trình build ngoài spec. NOT TESTED: runtime MinIO vì chưa pull được image. Giữ T01 `blocked` cho đến khi xử lý xong phần này.
- Ba dịch vụ dev đã kiểm chứng đang chạy; không xoá volume hoặc dữ liệu.

## T17 · 2026-11-09 · review

VERIFIED: Triển khai T17 trên nhánh `task/T17-excel-export-audit`; T14 đã done và working tree sạch khi bắt đầu. Migration 0004 thêm `audit_log.details` JSONB `NOT NULL DEFAULT '{}'`. Service audit dùng chung cho xem CV, tải CV, xem hồ sơ và export; caller commit cùng transaction.

- `GET /jobs/{id}/export.xlsx` kiểm scope Job từ DB, lấy hồ sơ còn hiệu lực theo thứ tự T14, tạo workbook tiếng Việt gồm họ tên/liên hệ/AI/điểm/lý do/kỹ năng/kinh nghiệm/stage/ngày nhận. Có header đậm, freeze hàng đầu, độ rộng cột, tên file theo slug + ngày, `no-store`; văn bản do người dùng cung cấp được ghi dạng text để tránh Excel formula injection.
- Audit export ghi `candidate.export`, entity Job và details chỉ gồm `record_count`, `job_id`; không có PII hay filter. Nút tab Ứng viên hiển thị cảnh báo trước, nhận blob và tải đúng tên file; chuỗi mới ở `frontend/src/i18n/vi.ts`.
- Cập nhật contract T17 trong spec 03 và test strategy spec 08. Test API mới đọc workbook bằng openpyxl, kiểm số dòng, Unicode, formula safety và audit. Vitest mới kiểm xác nhận và tải blob.

### Tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Workbook mở được, đúng số dòng và tiếng Việt | INFERRED — test đã viết nhưng chưa chạy | `backend/tests/api/test_export.py`; backend pytest không kết nối được PostgreSQL |
| Audit `candidate.export` có record_count | INFERRED — test đã viết nhưng chưa chạy | Test kiểm details gồm `record_count`, `job_id`, không PII; runtime API chưa chạy được |
| Nút xuất có xác nhận dữ liệu cá nhân | INFERRED — test đã viết nhưng chưa chạy | Vitest T17 trong `job-detail.test.tsx`; tiến trình Vitest không hoàn tất |

### Lệnh và kết quả

- `uv run ruff check .`: VERIFIED — pass.
- `uv run ruff format --check .`: VERIFIED — 131 files đúng format.
- `uv run mypy app`: VERIFIED — 78 source files, không lỗi.
- `uv run alembic upgrade head --sql`: VERIFIED — sinh SQL tới revision `0004_audit_details`, có ALTER TABLE JSONB/default/not-null.
- `uv run alembic upgrade head`: NOT TESTED — PostgreSQL localhost không kết nối. `docker compose up -d db redis mailpit` không kết nối được Docker Desktop engine (named pipe `dockerDesktopLinuxEngine` không khả dụng/permission denied).
- `uv run pytest`: NOT TESTED — pytest thu thập 906 tests, dừng vì DB không khả dụng; không có kết quả test.
- `npm test -- --run src/components/job-detail.test.tsx`, `npm run lint`, `npm run typecheck`: NOT TESTED — các tiến trình không trả kết quả trong môi trường process sandbox; đã dừng.
- `git diff --check`: VERIFIED — sạch; `python -m compileall -q app tests/api/test_export.py` cũng pass.
- `git add`/`git commit`: NOT COMPLETED — Git không tạo được `.git/index.lock` do permission denied; thay đổi còn trong working tree trên task branch.

NOT TESTED: runtime DB/browser, test suite đầy đủ và review/CI độc lập. Không có thay đổi ngoài phạm vi T17.
