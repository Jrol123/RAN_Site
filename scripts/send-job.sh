#!/bin/sh
set -eu

job=${1:?Отсутствует название работы}
if [ ! -p /run/cron/jobs ]; then
    echo "[cron] Отсутствует поток для работы $job" >&2
    exit 1
fi

# Пока web перезапускается, открытие FIFO для записи блокируется.
if ! timeout 30 sh -c 'printf "%s\n" "$1" > /run/cron/jobs' sh "$job"; then
    echo "Не удалось отправить работу $job в контейнер [web]" >&2
    exit 1
fi
echo "Работа $job отправлена в контейнер [web]"
