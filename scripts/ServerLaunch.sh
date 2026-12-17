#!/bin/bash

python src/manage.py makemigrations
python src/manage.py migrate
python src/manage.py create_persmission_groups
python src/manage.py create_department --name "${SUPERDEPARTMENT_NAME}"
python src/manage.py create_user --super -u "${SUPERUSER_USERNAME}" -p "${SUPERUSER_PASSWORD}" -d "${SUPERDEPARTMENT_NAME}" -f "${SUPERUSER_FIRSTNAME}" -l "${SUPERUSER_LASTNAME}" -t "${SUPERUSER_PATRONYMIC}"
python src/manage.py create_user --super -u "${SUPERUSER_S_USERNAME}" -p "${SUPERUSER_S_PASSWORD}" -d "${SUPERDEPARTMENT_NAME}" -f "${SUPERUSER_S_FIRSTNAME}" -l "${SUPERUSER_S_LASTNAME}" -t "${SUPERUSER_S_PATRONYMIC}"
python src/manage.py create_department --name "Подразделение 1"
python src/manage.py create_user -u "U1" -p "123" -d "Подразделение 1" -f "Антон" -l "Авраменко" -t "Анатольевич" -g Ученый
python src/manage.py create_user -u "U2" -p "123" -d "Подразделение 1" -f "Герасим" -l "Шевчено" -t "Дмитриевич" -g Ученый "Руководитель грантов" "Руководитель подразделения"
python src/manage.py create_user -u "U3" -p "123" -d "Подразделение 1" -f "Виктор" -l "Виолентьев" -t "Витальевич" -g Ученый
python src/manage.py create_journal_type --name "Белый список"
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "1" -o 1
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "2" -o 2
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "3" -o 3
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "4" -o 4
# python src/manage.py create_journal_type --name "ВАК"
# python src/manage.py create_journal_type_level --journal_type "ВАК" -n "Входит в ВАК" -o 1
python src/manage.py create_journal_type --name "РИНЦ"
python src/manage.py create_journal_type_level --journal_type "РИНЦ" -n "Входит в РИНЦ" -o 1
# python src/manage.py get_journals_whitelist

# Restart the container if either the server or the job listener exits.
bash ./scripts/run-cron-jobs.sh &
jobs_pid=$!
python -u src/manage.py runserver 0.0.0.0:8000 &
web_pid=$!
trap 'kill "$web_pid" "$jobs_pid" 2>/dev/null || true' EXIT
wait -n "$web_pid" "$jobs_pid"
