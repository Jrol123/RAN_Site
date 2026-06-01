@echo off
cloc . --fullpath --not-match-d="src/ran_site/static|migrations|__pycache__|ollama|.vscode|.mypy_cache" --not-match-f=".css|.csv|.yaml|.toml|.json|.sh|.bat|src/manage.py|src/ran_site/wsgi.py|src/ran_site/asgi.py" --csv --out="clocstat.csv"
