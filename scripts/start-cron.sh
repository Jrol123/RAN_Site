#!/bin/sh
set -eu

# BusyBox reads one file per user. A bind mount can have a different owner.
install -D -m 0600 /app/scripts/crontab /etc/crontabs/root
exec busybox crond -f -d 8 -c /etc/crontabs
