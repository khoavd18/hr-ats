#!/usr/bin/env bash
# backup-storage.sh – sao lưu thư mục file CV (STORAGE_BACKEND=local), giữ 14 bản gần nhất
#
# Cách dùng (dùng thư mục backup riêng cấp quyền ghi cho uid 1000, tách khỏi thư mục backup DB):
#   docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps \
#     -v "$(pwd)/src/backend/scripts/backup:/backup:ro" \
#     -v "$(pwd)/src/backend/var/storage-backups:/backups" \
#     --entrypoint bash api /backup/backup-storage.sh
#
# Lưu ý pháp lý: bản sao lưu có thể giữ file CV đã xoá tối đa KEEP_DAYS ngày
# (xem docs/specs/open-questions.md #108). Cần pháp chế xác nhận thời hạn lưu backup.

set -euo pipefail
umask 077

STORAGE_DIR="${STORAGE_DIR:-/app/src/backend/var/storage}"
BACKUP_DIR="${BACKUP_DIR:-/backups}"
KEEP_DAYS="${KEEP_DAYS:-14}"

if [[ ! "${KEEP_DAYS}" =~ ^[0-9]+$ ]]; then
    echo "Lỗi: KEEP_DAYS phải là số nguyên không âm." >&2
    exit 1
fi

if [[ ! -d "${STORAGE_DIR}" ]]; then
    echo "Lỗi: không tìm thấy thư mục lưu trữ ${STORAGE_DIR}" >&2
    exit 1
fi

mkdir -p "${BACKUP_DIR}"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/storage_${TIMESTAMP}.tar.gz"
TMP_FILE=$(mktemp "${BACKUP_DIR}/.storage_${TIMESTAMP}.XXXXXX.tar.gz")
trap 'rm -f -- "${TMP_FILE:-}"' EXIT

echo "[backup-storage] Bắt đầu sao lưu ${STORAGE_DIR} lúc $(date)"
tar --force-local -czf "${TMP_FILE}" -C "${STORAGE_DIR}" .
mv -f -- "${TMP_FILE}" "${BACKUP_FILE}"
TMP_FILE=""
echo "[backup-storage] Đã tạo: ${BACKUP_FILE} ($(du -sh "${BACKUP_FILE}" | cut -f1))"

find "${BACKUP_DIR}" -maxdepth 1 -type f -name "storage_*.tar.gz" -mtime "+${KEEP_DAYS}" -delete
REMAINING=$(find "${BACKUP_DIR}" -maxdepth 1 -type f -name "storage_*.tar.gz" | wc -l)
echo "[backup-storage] Giữ ${REMAINING} bản sao lưu (tối đa ${KEEP_DAYS} ngày)"
echo "[backup-storage] Hoàn tất lúc $(date)"
