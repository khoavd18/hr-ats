# T51 — Zalo OA (thông báo nội bộ HR qua n8n) & Zalo ZNS (ứng viên có HR duyệt + consent)

- **Spec:** [docs/specs/13-email-oauth2-zalo.md](../docs/specs/13-email-oauth2-zalo.md)
- **Trạng thái mặc định:** **Tắt** (`active: false` cho workflow n8n và `ZALO_ZNS_ENABLED=false` cho ZNS ứng viên).
- **Cảnh báo pháp lý:** không bật `ZALO_ZNS_ENABLED=true` trên production trước khi pháp chế xác nhận đồng ý gửi tin ZNS tới ứng viên theo Luật 91/2025/QH15, Nghị định 356/2025/NĐ-CP và đăng ký mẫu ZNS đã được Zalo phê duyệt.
- **Thành phần chính:**
  - Zalo OA nội bộ: `HrAtsZaloOa.credentials.js`, `HrAtsZaloOa.node.js`, `automation/n8n/workflows/zalo-oa-notify.json`, `automation/n8n/tests/zalo-oa.test.cjs`.
  - Zalo ZNS ứng viên: migration `0025_zalo_zns_messages` (`zalo_templates`, `zalo_messages`), `app/zalo/client.py`, `app/schemas/zalo.py`, `app/services/zalo.py`, `app/workers/zalo.py` (queue `email`, chỉ nhận IDs), `app/api/zalo.py` (7 endpoints), xoá sạch PII khi purge T29 (`app/services/privacy.py`).
  - Giao diện tiếng Việt: `ZaloCompose` tải lười có xem trước + `ConfirmDialog` trong drawer hồ sơ và tab **Mẫu Zalo** (`ZaloTemplatesSettings`) trong `/settings`.
