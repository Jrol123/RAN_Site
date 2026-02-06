#!/bin/bash

source .env

# poetry install --only-root --no-cache
python src/manage.py makemigrations
python src/manage.py migrate
python src/manage.py create_persmission_groups
python src/manage.py create_department --name "${SUPERDEPARTMENT_NAME}"
python src/manage.py create_user --super -u "${SUPERUSER_USERNAME}" -p "${SUPERUSER_PASSWORD}" -d "${SUPERDEPARTMENT_NAME}" -f "${SUPERUSER_FIRSTNAME}" -l "${SUPERUSER_LASTNAME}" -t "${SUPERUSER_PATRONYMIC}"
python src/manage.py create_user --super -u "${SUPERUSER_S_USERNAME}" -p "${SUPERUSER_S_PASSWORD}" -d "${SUPERDEPARTMENT_NAME}" -f "${SUPERUSER_S_FIRSTNAME}" -l "${SUPERUSER_S_LASTNAME}" -t "${SUPERUSER_S_PATRONYMIC}"
python src/manage.py create_department --name "Деп1"
python src/manage.py create_user -u "U1" -p "123" -d "Деп1" -f "Антон" -l "Авраменко" -t "Анатольевич" -g Ученый
python src/manage.py create_user -u "U2" -p "123" -d "Деп1" -f "Балабол" -l "Больницкий" -t "Бедович" -g Ученый "Руководитель грантов" "Руководитель департамента"
python src/manage.py create_user -u "U3" -p "123" -d "Деп1" -f "Виктор" -l "Виолентьев" -t "Витальевич" -g Ученый
python -u src/manage.py runserver 0.0.0.0:8000
