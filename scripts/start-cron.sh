#!/bin/bash
# Если crontab примонтирован из volume, установим его
if [ -f /app/scripts/crontab ]; then
  cp /app/scripts/crontab /etc/cron.d/ran_cron
  chmod +x /etc/cron.d/ran_cron
  crontab /etc/cron.d/ran_cron
fi
printenv > /etc/environment
crontab -l
exec cron -f
