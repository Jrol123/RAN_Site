#!/bin/sh
# poetry install --only-root --no-cache
python src/manage.py makemigrations
python src/manage.py migrate
python src/manage.py create_superuser
python src/manage.py create_seconduser
python -u src/manage.py runserver 0.0.0.0:8000
