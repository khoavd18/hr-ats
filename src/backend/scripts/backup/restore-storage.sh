#!/usr/bin/env bash
# restore-storage.sh – khôi phục thư mục file CV từ bản sao lưu tar.gz
#
# Cách dùng (dừng api, worker, beat trước khi khôi phục):
#   docker compose --env-file .env.prod -f docker-compose.prod.yml stop api worker beat
#   docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps \
#     -v "$(pwd)/src/backend/scripts/backup:/backup:ro" \
#     -v "$(pwd)/src/backend/var/backups:/backups:ro" \
#     --entrypoint bash api /backup/restore-storage.sh /backups/storage_20260101_020000.tar.gz
#
# CẢNH BÁO: script này XOÁ toàn bộ file hiện có trong STORAGE_DIR và thay bằng bản sao lưu.

set -euo pipefail

BACKUP_FILE="${1:?Dùng: $0 <đường dẫn file sao lưu storage_*.tar.gz>}"
STORAGE_DIR="${STORAGE_DIR:-/app/src/backend/var/storage}"

if [[ ! -f "${BACKUP_FILE}" ]]; then
    echo "Lỗi: không tìm thấy file ${BACKUP_FILE}" >&2
    exit 1
fi

if [[ ! -d "${STORAGE_DIR}" ]]; then
    echo "Lỗi: không tìm thấy thư mục đích ${STORAGE_DIR}" >&2
    exit 1
fi

# Kiểm tra an toàn đường dẫn trong archive trước khi giải nén (chặn path traversal / symlink thoát thư mục)
if tar -tzf "${BACKUP_FILE}" | grep -Eq '(^/|^\.\./|/\.\./|/\.\.$)'; then
    echo "Lỗi: archive chứa đường dẫn không an toàn." >&2
    exit 1
fi

if tar -tvzf "${BACKUP_FILE}" | grep -Eq '^[lh]'; then
    echo "Lỗi: archive chứa symlink hoặc hardlink không được phép." >&2
    exit 1
fi

echo "[restore-storage] CẢNH BÁO: sẽ xoá dữ liệu trong ${STORAGE_DIR} và khôi phục từ ${BACKUP_FILE}"
echo "[restore-storage] Nhấn Ctrl+C trong 5 giây để huỷ..."
sleep 5

echo "[restore-storage] Bắt đầu khôi phục lúc $(date)"
find "${STORAGE_DIR}" -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
tar -xzf "${BACKUP_FILE}" --no-same-owner -C "${STORAGE_DIR}"

echo "[restore-storage] Hoàn tất lúc $(date)"
echo "[restore-storage] Khởi động lại sau khi đã đồng bộ DB: docker compose --env-file .env.prod -f docker-compose.prod.yml start api worker beat"
