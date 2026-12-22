# RAN Site — учёт научной деятельности и годовая отчётность

Внутреннее веб-приложение для научного института. Сотрудник регистрирует работу
и указывает соавторов. По этим данным система собирает индивидуальные отчёты,
показывает статистику подразделений и рассчитывает баллы по критериям на год.

**Python 3.11 · Django 5.2 · PostgreSQL 18 · Docker Compose**

Разработчик — [Artemii Popovkin](https://github.com/Jrol123). Проект представлен в портфолио.
Коммерческую разработку и доработку автор оставляет за собой.

[Как устроен проект](#как-устроен-проект) · [Локальный запуск](#подготовка-к-запуску) · [Условия использования](#условия-использования)

## От публикации до отчёта

Допустим, два сотрудника из разных отделов опубликовали совместный доклад в сборнике.

1. **Один из авторов** добавляет публикацию, указывает год, квартал, грант или госзадание
   и выбирает соавтора. На главной странице у соавтора появляется уведомление о работе.
2. **Каждый автор** видит доклад в своём индивидуальном отчёте за год. Можно отметить
   его как главный результат, описать актуальность и новизну и отправить отчёт на проверку.
3. **Руководитель** просматривает отчёты сотрудников, принимает или отклоняет их
   и отдельно отмечает главные результаты подразделения.
4. **При расчёте баллов** система учитывает вклад каждого автора. Если за доклад
   начислено 8 баллов, у обоих авторов по одной аффилиации и других участников нет,
   каждый получит 4 балла.

Приложение также учитывает конференции и выступления, полевые исследования,
рецензии, экспертизы, научное руководство, преподавание и организационную работу.

## Как устроен проект

Интерфейс построен на Django Admin. [Шаблоны](src/ran_site/templates/admin)
и [JavaScript](src/static/js) расширяют стандартные формы для работы с соавторами,
полями разных видов публикаций и таблицами отчётов.

| Задача | Реализация |
| --- | --- |
| Учесть перевод между отделами | [`Author`](src/core/models.py) связывает сотрудника с работой через `GenericForeignKey`. [Форма авторства](src/core/authorAdmin.py) сохраняет подразделение на момент добавления автора. |
| Собрать работы за период | [`StatisticsService`](src/reports/services.py) отбирает работы по датам, автору или подразделению. [`ReportItem`](src/reports/models.py) хранит ссылку на работу, комментарии и отдельные отметки сотрудника и отдела. |
| Рассчитать баллы КБПР | [`CPPSRate.evaluate`](src/core/models.py) учитывает соавторство, аффилиации и критерии на выбранный год. Можно задать баллы за уровень журнала или наличие значения в поле. |
| Подготовить документы | [Обработчики экспорта](src/reports/views.py) заполняют через `docxtpl` [три шаблона DOCX](src/reports/report_templates) для сотрудника, подразделения и расчёта баллов. |
| Обновить справочник журналов | [Команда импорта](src/core/management/commands/get_journals_whitelist.py) сопоставляет журналы по ISSN, выбирает последний доступный уровень «Белого списка» и обновляет признак РИНЦ. |

[Помощник на LangChain и Ollama](src/core/services/llm.py) находит страницы и запрашивает
статистику. По [библиографической ссылке](src/core/views.py) модель может предложить
значения для полей публикации. Их стоит проверить перед сохранением.
Учёт работ и отчётность доступны без модели.

### Устройство сервисов

#### `web`
Основной сервис. Содержит в себе Django-приложение на самописном Dockerfile.

#### `cron`
Сервис для периодического выполнения задач на стороне `web`. В качестве менеджера используется `busybox`.

Подробнее о взаимодействии можно прочесть в разделе ['Настройка cron'](#cron-setup).

#### `db`
Сервис с базой данных. Используется PostgreSQL 18.

#### `llm`
Сервис, разворачивающий нейросеть через Ollama для работы с langchain.

Подробнее о взаимодействии можно прочесть в разделе ['Локальная модель'](#ollama-model).

## Разбор функционала
### <a name="ollama-model">Локальная модель</a>

Для сервиса `llm`, содержащего LLM, нужен NVIDIA Container Runtime.

```sh
docker compose up -d --build llm
```

[Скрипт Ollama](scripts/ollama_scripts/ollama_main.sh) запускает модель `OLLAMA_MODEL`.
Первая загрузка требует доступа к сети. Файлы модели сохраняются в `./ollama`.
Веб-приложение обращается к Ollama по внутреннему адресу `http://llm:11434`.

В качестве используемой модели рекомендую использовать `qwen3:8b` или лучше. На более слабых моделях велик шанс того, что LLM проигнорирует часть заданных инструкций и отработает некорректно.

### <a name="cron-setup"> cron</a>

Настройка cron осуществляется через файл [crontab](scripts/crontab) содержащим cron-расписание.
```sh:scripts/crontab
30 20 * * * /usr/local/bin/send-job get_journals_whitelist

```

`send-job` — скрипт по отправке задания в контейнер `web` через поток FIFO.

`get_journals_whitelist` — Название функции, передаваемое в контейнер.

Названия функций строго зафиксированы в  [run-cron-jobs.sh](scripts/run-cron-jobs.sh). В случае передачи неизвестного названия будет вызвано сообщение об ошибке.

> [!WARNING]
> Для обновления расписания необходима пересборка контейнера.

### Импорт журналов

Команда `python src/manage.py get_journals_whitelist` загружает данные с `journalrank.rcsi.science` о журналах и их позиции в белом списке. Полезно для автоматического обновления

## Подготовка к запуску

Нужны Docker с Linux-контейнерами <!-- и Docker Compose с поддержкой
[`!override` и `!reset`](https://docs.docker.com/reference/compose-file/merge/). -->

> [!WARNING]
> [Скрипт запуска](scripts/ServerLaunch.sh) включает сервер разработки Django,
> создаёт тестовые учётные записи с фиксированными паролями и проводит получение журналов
> из белого списка.
> Перед запуском выполните шаги ниже.

<!--<details>
<summary><strong>1. Настроить доступ только с этого компьютера</strong></summary>

Рядом с [docker-compose.yml](docker-compose.yml) создайте `docker-compose.override.yml`.
Этот файл [ограничивает доступ](https://docs.docker.com/engine/network/port-publishing/)
к веб-интерфейсу адресом `127.0.0.1` и отключает публикацию портов PostgreSQL и Ollama.

```yaml
services:
  web:
    ports: !override ["127.0.0.1:8000:8000"]
  db:
    ports: !reset []
  llm:
    ports: !reset []
```

</details> -->

<details>
<summary><strong>Подготовка .env</strong></summary>

Замените значения в угловых скобках разными случайными строками.
Чтобы получить одну такую строку, выполните `python -c "import secrets; print(secrets.token_hex(32))"` или её аналог.

```dotenv:.env-fillin
DJANGO_SECRET_KEY=<django-key>
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_LOGLEVEL=INFO
DATABASE_ENGINE=postgresql
DATABASE_HOST=db
DATABASE_PORT=5432
DATABASE_NAME=ran_demo
DATABASE_USERNAME=ran_demo
DATABASE_PASSWORD=<database-password>

SUPERDEPARTMENT_NAME=Demo
SUPERUSER_USERNAME=demo_admin
SUPERUSER_PASSWORD=<first-password>
SUPERUSER_FIRSTNAME=Alex
SUPERUSER_LASTNAME=Demo
SUPERUSER_PATRONYMIC=

OLLAMA_BASE_URL=http://llm:11434
OLLAMA_MODEL=qwen3:8b

TZ='Asia/Vladivostok'

```

В качестве используемой модели рекомендую использовать `qwen3:8b` или лучше. На более слабых моделях велик шанс того, что LLM проигнорирует часть заданных инструкций и отработает некорректно.

Наборы переменных `SUPERUSER_*` нужны для создания администраторов при инициализации приложения.
Для локального HTTP в этой конфигурации используется `DJANGO_DEBUG=True`.
[Настройки Django](src/ran_site/settings.py) при отключённой отладке (`DJANGO_DEBUG=False`) требуют HTTPS для передачи файлов cookie сессии и CSRF.

</details>
<details>
<summary><strong>Настройка скрипта запуска</strong></summary>

`web` запускается через скрипт [ServerLaunch.sh](scripts/ServerLaunch.sh).

```sh:scripts/ServerLaunch.sh
#!/bin/bash

# code_embedder:migrations start
python src/manage.py makemigrations
python src/manage.py migrate
# code_embedder:migrations end
# code_embedder:permission_groups start
python src/manage.py create_persmission_groups
# code_embedder:permission_groups end
# code_embedder:users start
python src/manage.py create_department --name "${SUPERDEPARTMENT_NAME}"
python src/manage.py create_user --super -u "${SUPERUSER_USERNAME}" -p "${SUPERUSER_PASSWORD}" -d "${SUPERDEPARTMENT_NAME}" -f "${SUPERUSER_FIRSTNAME}" -l "${SUPERUSER_LASTNAME}" -t "${SUPERUSER_PATRONYMIC}"
python src/manage.py create_department --name "Подразделение 1"
python src/manage.py create_user -u "U1" -p "123" -d "Подразделение 1" -f "Антон" -l "Авраменко" -t "Анатольевич" -g Ученый
python src/manage.py create_user -u "U2" -p "123" -d "Подразделение 1" -f "Герасим" -l "Шевчено" -t "Дмитриевич" -g Ученый "Руководитель грантов" "Руководитель подразделения"
python src/manage.py create_user -u "U3" -p "123" -d "Подразделение 1" -f "Виктор" -l "Виолентьев" -t "Витальевич" -g Ученый
# code_embedder:users end
# code_embedder:journals start
python src/manage.py create_journal_type --name "Белый список"
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "1" -o 1
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "2" -o 2
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "3" -o 3
python src/manage.py create_journal_type_level --journal_type "Белый список" -n "4" -o 4
# python src/manage.py create_journal_type --name "ВАК"
# python src/manage.py create_journal_type_level --journal_type "ВАК" -n "Входит в ВАК" -o 1
python src/manage.py create_journal_type --name "РИНЦ"
python src/manage.py create_journal_type_level --journal_type "РИНЦ" -n "Входит в РИНЦ" -o 1
# code_embedder:get_journals start
python src/manage.py get_journals_whitelist
# code_embedder:get_journals end
# code_embedder:journals end

# Restart the container if either the server or the job listener exits.
bash ./scripts/run-cron-jobs.sh &
jobs_pid=$!
python -u src/manage.py runserver 0.0.0.0:8000 &
web_pid=$!
trap 'kill "$web_pid" "$jobs_pid" 2>/dev/null || true' EXIT
wait -n "$web_pid" "$jobs_pid"

```

Он состоит из следующих элементов:

<details>
<summary>Миграции</summary>

```sh:scripts/ServerLaunch.sh:s:migrations
python src/manage.py makemigrations
python src/manage.py migrate
```
</details>
<details>
<summary>Создание групп доступа</summary>

Группы пользователей с различными правами в системе. Само создание прав происходит в файле [create_persmission_groups.py](src/users/management/commands/create_persmission_groups.py).

```sh:scripts/ServerLaunch.sh:s:permission_groups
python src/manage.py create_persmission_groups
```
</details>
<details>
<summary>Создание пользователей</summary>

Происходит создание подразделений и начальных пользователей.

Для теста пользователей можно создавать через команду `create_user`, задавая сразу группу и подразделение, но это можно делать и на самом сайте через аккаунт суперпользователя или человека, с правами создания новых пользователей.

```sh:scripts/ServerLaunch.sh:s:users
python src/manage.py create_department --name "${SUPERDEPARTMENT_NAME}"
python src/manage.py create_user --super -u "${SUPERUSER_USERNAME}" -p "${SUPERUSER_PASSWORD}" -d "${SUPERDEPARTMENT_NAME}" -f "${SUPERUSER_FIRSTNAME}" -l "${SUPERUSER_LASTNAME}" -t "${SUPERUSER_PATRONYMIC}"
python src/manage.py create_department --name "Подразделение 1"
python src/manage.py create_user -u "U1" -p "123" -d "Подразделение 1" -f "Антон" -l "Авраменко" -t "Анатольевич" -g Ученый
python src/manage.py create_user -u "U2" -p "123" -d "Подразделение 1" -f "Герасим" -l "Шевчено" -t "Дмитриевич" -g Ученый "Руководитель грантов" "Руководитель подразделения"
python src/manage.py create_user -u "U3" -p "123" -d "Подразделение 1" -f "Виктор" -l "Виолентьев" -t "Витальевич" -g Ученый
```
</details>

</details>

## Варианты запуска
### Минимальный запуск

После настройки запустить проект можно через следующую команду:

```sh
docker compose up -d --build web
```

Compose запустит `web` и его зависимость в лице `db`.

В таком варианте будет доступна базовая комплектация в виде самого приложения и базы данных.

### Полный запуск

После настройки запустить проект можно через следующую команду:

```sh
docker compose up -d --build
```

В таком варианте будет доступна полная комплектация: Приложение, база данный, локальная llm и планировщик заданий cron.

## Ограничения текущей версии.
Шаблоны DOCX составлены только как примеры.

Также llm хранит текущего пользователя в рамках cookie-сессии, что может вызывать некоторые проблемы.

## Изменения

- После изменения времени в [scripts/crontab](scripts/crontab) сохраните файл с LF
  и выполните `docker compose up -d --build cron`.
- Для нового задания добавьте обработчик в [scripts/run-cron-jobs.sh](scripts/run-cron-jobs.sh)
  и строку в расписание. После изменения скриптов или зависимостей
  пересоберите [web](Dockerfile.python) и [cron](Dockerfile.cron) командой
  `docker compose up -d --build web cron`.
- `docker compose down` остановит и удалит контейнеры, сохранив том с данными PostgreSQL.

## Условия использования

Эта версия RAN Site представлена для ознакомления в составе портфолио.
Открытая лицензия на авторский код проекта не предоставляется.

Коммерческое использование, разработка продуктов на основе кода, платная доработка и распространение исходных или изменённых версий требуют отдельного письменного разрешения правообладателя.

Уведомление не ограничивает права, предусмотренные законом, ранее выданными лицензиями
и [условиями GitHub](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#5-license-grant-to-other-users),
включая просмотр и создание форков на платформе. Для сторонних компонентов действуют их собственные лицензии.

По вопросам внедрения и заказной разработки обращайтесь к [автору проекта](https://github.com/Jrol123).
