#!/usr/bin/env bash
# restore-storage.sh – khôi phục thư mục file CV từ bản sao lưu tar.gz
#
# Cách dùng (dừng api, worker, beat trước khi khôi phục):
#   docker compose --env-file .env.prod -f docker-compose.prod.yml stop api worker beat
#   docker compose --env-file .env.prod -f docker-compose.prod.yml run --rm --no-deps \
#     -v "$(pwd)/src/backend/scripts/backup:/backup:ro" \
#     -v "$(pwd)/src/backend/var/storage-backups:/backups:ro" \
#     --entrypoint bash api /backup/restore-storage.sh /backups/storage_20260101_020000.tar.gz
#
# CẢNH BÁO: script này XOÁ toàn bộ file hiện có trong STORAGE_DIR và thay bằng bản sao lưu.

set -euo pipefail
umask 077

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

RESOLVED_STORAGE=$(realpath "${STORAGE_DIR}")
if [[ "${RESOLVED_STORAGE}" == "/" ]]; then
    echo "Lỗi: từ chối khôi phục trực tiếp vào thư mục gốc /." >&2
    exit 1
fi

LIST_FILE=$(mktemp)
VERB_FILE=$(mktemp)
STAGING_DIR=""
cleanup() {
    rm -f -- "${LIST_FILE}" "${VERB_FILE}"
    if [[ -n "${STAGING_DIR}" && -d "${STAGING_DIR}" ]]; then
        rm -rf -- "${STAGING_DIR}"
    fi
}
trap cleanup EXIT

# Đọc toàn bộ mục lục ra tệp tạm trước khi grep để tránh SIGPIPE/pipefail bỏ qua lỗi hoặc archive hỏng.
tar --force-local -tzf "${BACKUP_FILE}" > "${LIST_FILE}"
tar --force-local -tvzf "${BACKUP_FILE}" > "${VERB_FILE}"

if grep -Eq '(^/|^\.\.$|^\.\./|/\.\./|/\.\.$)' "${LIST_FILE}"; then
    echo "Lỗi: archive chứa đường dẫn không an toàn." >&2
    exit 1
fi

if grep -Ev '^[-d]' "${VERB_FILE}" >/dev/null; then
    echo "Lỗi: archive chứa symlink, hardlink hoặc loại tệp đặc biệt không được phép." >&2
    exit 1
fi

echo "[restore-storage] CẢNH BÁO: sẽ xoá dữ liệu trong ${RESOLVED_STORAGE} và khôi phục từ ${BACKUP_FILE}"
echo "[restore-storage] Nhấn Ctrl+C trong 5 giây để huỷ..."
sleep 5

echo "[restore-storage] Bắt đầu giải nén tạm lúc $(date)"
STAGING_DIR=$(mktemp -d "${RESOLVED_STORAGE}/.restore-staging.XXXXXX")
STAGING_NAME=$(basename "${STAGING_DIR}")
tar --force-local -xzf "${BACKUP_FILE}" \
    --no-same-owner \
    --no-same-permissions \
    --no-acls \
    --no-xattrs \
    -C "${STAGING_DIR}"

find "${RESOLVED_STORAGE}" -mindepth 1 -maxdepth 1 ! -name "${STAGING_NAME}" -exec rm -rf -- {} +
find "${STAGING_DIR}" -mindepth 1 -maxdepth 1 -exec mv -t "${RESOLVED_STORAGE}" -- {} +
rmdir "${STAGING_DIR}"
STAGING_DIR=""

echo "[restore-storage] Hoàn tất lúc $(date)"
echo "[restore-storage] Khởi động lại sau khi đã đồng bộ DB: docker compose --env-file .env.prod -f docker-compose.prod.yml start api worker beat"
