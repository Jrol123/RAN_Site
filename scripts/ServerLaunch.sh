#!/bin/sh
# poetry install --only-root --no-cache
poetry run python src/manage.py makemigrations
poetry run python src/manage.py migrate
poetry run python src/manage.py create_superuser
poetry run python -u src/manage.py runserver 0.0.0.0:8000