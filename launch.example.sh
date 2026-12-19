#!/usr/bin/env bash
# Contoh launcher. Salin, lalu ubah alamat modem.
set -euo pipefail
export HUAWEI_MODEM_HOST="<ip-modem>"
exec python3 "$(dirname "$(readlink -f "$0")")/server.py"
