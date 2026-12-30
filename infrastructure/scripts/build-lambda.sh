#!/usr/bin/env bash
set -euo pipefail

BACKEND_SRC="/src/backend"
SCRIPTS_SRC="/src/scripts"
EVENTS_SRC="/src/events"
REQ_FILE="${BACKEND_SRC}/requirements-prod.txt"
BUILD_DIR="/tmp/build"
OUTPUT_ZIP="/tmp/wintersafe-lambda.zip"
HEALTH_EVENT="${EVENTS_SRC}/health-event.json"

echo "==> Starting Linux Python 3.12 Lambda build..."
python3 --version

if [[ ! -f "${REQ_FILE}" ]]; then
    echo "ERROR: Missing production requirements file: ${REQ_FILE}" >&2
    exit 1
fi

rm -rf "${BUILD_DIR}" "${OUTPUT_ZIP}"
mkdir -p "${BUILD_DIR}"

echo "==> Installing production dependencies into ${BUILD_DIR}..."
python3 -m pip install \
    --no-cache-dir \
    --disable-pip-version-check \
    --target "${BUILD_DIR}" \
    -r "${REQ_FILE}"

echo "==> Copying application source files..."
cp "${BACKEND_SRC}/lambda_function.py" "${BUILD_DIR}/lambda_function.py"
cp -R "${BACKEND_SRC}/app" "${BUILD_DIR}/app"

echo "==> Running build cleanup, archive creation, validation, and runtime verification..."
python3 "${SCRIPTS_SRC}/validate-lambda.py" \
    --build-dir "${BUILD_DIR}" \
    --output "${OUTPUT_ZIP}" \
    --health-event "${HEALTH_EVENT}"

echo "==> Linux build and verification complete: ${OUTPUT_ZIP}"
