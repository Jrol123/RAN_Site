@echo off

setlocal
FOR /F "eol=# tokens=*" %%i IN (%~dp0.env) DO SET %%i

docker-compose up -d %DATABASE_HOST%
docker-compose exec -i %DATABASE_HOST% pg_dump -U %DATABASE_USERNAME% --schema-only %DATABASE_NAME% > Utility/db.sql
docker-compose down %DATABASE_HOST%
