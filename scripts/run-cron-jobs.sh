#!/bin/bash
set -eu

pipe=/run/cron/jobs
mkdir -p /run/cron
if [[ ! -p "$pipe" ]]; then
    mkfifo -m 600 "$pipe"
fi

# Открываются rw для того, чтобы оба канала жили.
while IFS= read -r job; do
    case "$job" in
        get_journals_whitelist)
            echo "[cron] Получена работа $job"
            python src/manage.py get_journals_whitelist --silent-run </dev/null \
                || echo "[cron] Работа $job закончилась со статусом  $?" >&2
            ;;
        *)
            echo "[cron] Отклонена неизвестная работа $job" >&2
            ;;
    esac
done <> "$pipe"
