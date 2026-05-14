import json
import os
from dataclasses import dataclass, field
from typing import Dict, Optional

from django.contrib.auth import get_user_model
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_ollama import ChatOllama

from core.abstraction.abstractModels import current_date
from core.models import Department
from publications.models import Publication
from teaching_activities.models import TeachingActivities

User = get_user_model()

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://llm:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")


def form_url(model):
    return f"/admin/{model._meta.app_label}/{model._meta.model_name}"


PUBLICATION_BASE_URL = form_url(Publication)


@dataclass
class AppRoute:
    internal_name: str
    """"Articles", "TeachingActivities" и т.д."""
    verbose_name: str
    """"Статьи", "Учебные активности" и т. д."""
    base_url: str
    """шаблон URL, например 'admin/teaching_activities/teachingactivities/'"""
    filters: Dict[str, str | list | None] = field(default_factory=dict)
    """какие поля можно фильтровать и какой тип фильтрации (exact, icontains и т.п.)"""
    parent_url: Optional[str] = None
    """если это inline-объект (например, статьи внутри публикаций), можно указать родительский URL"""
    # extractor: Optional[Callable] = None
    # """функция, которая преобразует пользовательский запрос в словарь фильтров (опционально)"""


@dataclass
class StatisticsGen:
    internal_name: str
    """"user", "department" """
    verbose_name: str
    """"Пользователь", "Подразделение" """
    filters: dict[str, str | None] = field(default_factory=dict)
    """Фильтры статистики"""


LIST_APPS = [
    AppRoute(
        internal_name="Publications",
        verbose_name="Публикации",
        base_url=PUBLICATION_BASE_URL,
        filters={
            "publication_type__exact": None,
            # можно добавить другие поля, например "title__icontains", "author__name__exact"
        },
        # Статьи — это inline публикаций, поэтому мы просто добавим publication_type=article
    ),
    AppRoute(
        internal_name="Articles",
        verbose_name="Статьи",
        base_url=PUBLICATION_BASE_URL,
        filters={
            "publication_type__exact": "article",
            # можно добавить другие поля, например "title__icontains", "author__name__exact"
        },
        # Статьи — это inline публикаций, поэтому мы просто добавим publication_type=article
    ),
    AppRoute(
        internal_name="Monographs",
        verbose_name="Монографии",
        base_url=PUBLICATION_BASE_URL,
        filters={"publication_type__exact": "monograph"},
    ),
    AppRoute(
        internal_name="Collections",
        verbose_name="Сборники",
        base_url=PUBLICATION_BASE_URL,
        filters={"publication_type__exact": "collection"},
    ),
    AppRoute(
        internal_name="TeachingActivities",
        verbose_name="Учебные активности",
        base_url=form_url(TeachingActivities),
        filters={
            "activity_type__exact": [
                "Учебная",
                "Научно-просветительская",
            ],  # значение подставится из запроса
            "auditory__exact": ["Студенты", "Аспиранты"],
            "is_inner__exact": None,
        },
    ),
]

LIST_STATISTICS = [
    StatisticsGen(
        "user",
        "Пользователь",
        {
            "date_start": None,
            "date_end": None,
            "user": None,
        },
    ),
    StatisticsGen(
        "department",
        "Подразделение",
        {
            "date_start": None,
            "date_end": None,
            "department": None,
        },
    ),
    StatisticsGen(
        "global",
        "Общая",
        {
            "date_start": None,
            "date_end": None,
        },
    ),
]


def generate_apps_description():
    desc = []
    for app in LIST_APPS:
        filter_desc = ", ".join(
            [
                f"{k} (значение: {v if v else 'уточняется у пользователя'})"
                for k, v in app.filters.items()
            ]
        )
        desc.append(
            f"- {app.verbose_name} (internal='{app.internal_name}'): фильтры: {filter_desc}"
        )
    return "\n".join(desc)


def generate_statistics_description():
    desc = []
    for statvar in LIST_STATISTICS:
        filter_desc = ", ".join(
            [
                f"{key}, (значение: {value if value else 'уточняется у пользователя'})"
                for key, value in statvar.filters.items()
            ]
        )
        desc.append(
            f"- {statvar.verbose_name} (interal='{statvar.internal_name}'): фильтры: {filter_desc}"
        )
    return "\n".join(desc)


SYSTEM_PROMPT_TEMPLATE = """
Ты — помощник на научном объекте. Отвечай серьёзно
У тебя есть доступ к инструментам:
- open_page: открыть страницу с фильтрацией.
- statistics: Получить статистику.
- get_department: Получить департамент по наименованию.
- get_user: Получить пользователя по наименованию.
- get_date: Получить текущую дату.

Доступные страницы (для open_page):
{apps_description}

Правила использования open_page:
- Если пользователь не указал значения для фильтров, не передавай их.
- Всегда старайся применить фильтры, чтобы открыть нужную страницу.
Примеры использования open_page:
- Если пользователь просит показать внешние научно-просветительские учебные активности для студентов, вызови open_page с page_name='TeachingActivities' и filters={{'activity_type__exact': 'Научно-просветительская', 'auditory__exact': 'Студенты', 'is_inner__exact': '0'}}.

Доступные виды статистики (для statistics):
{statistics_description}

Правила использования statistics:
- В качестве date_start бери минимальную дату из запроса
- В качестве date_end бери максимальную дату из запроса
- Если пользователь просит показать статистику по своему подразделению вызывай с  department=None
- Если пользователь просит показать статистику по себе вызывай с user=None
Примеры использования statistics:
- Если пользователь просит показать статистику по подразделению "Философы" за год, сначала получи его департамент с помощью инструмента get_department, затем вызови statistics с аргументами: statistic_type='department', filters={{'date_start': <ДАТА ГОД НАЗАД>, 'date_end': <ТЕКУЩАЯ ДАТА>, 'department': <ПОЛУЧЕННОЕ НАЗВАНИЕ ПОДРАЗДЕЛЕНИЯ>}}.

Правила использования get_date:
- При когда требуется получить текущую дату, всегда используй эту функцию.

"""

# - Если просит "открой статьи по физике, используй filters={{'title__icontains': 'физика'}} (если такое поле поддерживается) или просто открой статьи без фильтра.


def build_url_with_filters(app_route: AppRoute, filter_values: Dict[str, str]) -> str:
    """
    Строит полный URL, объединяя базовый путь и параметры фильтрации.

    Args:
        filter_values: словарь, где ключ - имя поля фильтра (из app_route.filters), значение - то, что подставится.
    """
    # Начинаем с базового URL
    url = app_route.base_url.rstrip("/") + "/"

    # Собираем параметры запроса
    params = []
    for filter_field, default_value in app_route.filters.items():
        # Если в filter_values передан конкретный параметр для этого поля, берём его
        value = filter_values.get(filter_field, default_value)
        if value is not None:
            params.append(f"{filter_field}={value}")

    # Добавляем параметры, которые были переданы дополнительно (не описанные в filters)
    for key, value in filter_values.items():
        if key not in app_route.filters and value is not None:
            params.append(f"{key}={value}")

    if params:
        url += "?" + "&".join(params)
    return url


@dataclass
class Context:
    user_id: str
    session_id: int


# Инструменты


@tool
def open_page(
    runtime: ToolRuntime[Context],
    page_name: str,
    filters: Optional[Dict[str, str]] = None,
) -> str:
    """
    Открывает страницу с возможностью фильтрации.
    """
    # Находим AppRoute по internal_name
    app_route = next((app for app in LIST_APPS if app.internal_name == page_name), None)
    if not app_route:
        return json.dumps({"error": f"Приложение '{page_name}' не найдено"})

    # Строим URL
    full_url = build_url_with_filters(app_route, filters or {})

    # Возвращаем команду для фронтенда
    return json.dumps(
        {
            "action": "navigate",
            "url": full_url,
            "app": page_name,
            "filters": filters,
            "user_id": runtime.context.user_id,
            "session_id": runtime.context.session_id,
        }
    )


@tool
def get_department(runtime: ToolRuntime[Context], department_name: str) -> str:
    """Получить подразделение по наименованию"""
    obj = Department.objects.filter(name__icontains=department_name)
    if len(obj) == 0:
        return "По данному запросу не нашлось подразделений"
    if len(obj) != 1:
        return "По данному запросу нашлось несколько подразделений"
    return obj[0].name


@tool
def get_user(runtime: ToolRuntime[Context], user_full_name: str) -> str:
    """Получить пользователя по наименованию"""
    obj = User.objects.filter(full_name=user_full_name)
    if len(obj) == 0:
        return "По данному запросу не нашлось пользователей"
    if len(obj) != 1:
        return "По данному запросу нашлось несколько пользователей"
    return obj[0].pk


@tool
def get_date(runtime: ToolRuntime[Context]):
    """Получить текущую дату."""
    return current_date().strftime("%d.%m.%Y")


@tool
def statistics(
    runtime: ToolRuntime[Context],
    statistic_type: str,
    filters: Optional[dict[str, str | None]] = None,
):
    """
    Получает статистику.
    """
    return f"Функция в разработке. Для проверки, statistic_type: {statistic_type}, filters: {filters}"


_agent = None


def init_agent():
    global _agent
    model = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, reasoning=False)
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(
        apps_description=generate_apps_description(),
        statistics_description=generate_statistics_description(),
    )
    _agent = create_agent(
        model=model,
        tools=[open_page, get_date, get_department, get_user, statistics],
        system_prompt=system_prompt,
        # checkpointer не передаём — состояние не сохраняем между вызовами
    )
    return _agent


def get_agent():
    global _agent
    if _agent is None:
        init_agent()
    return _agent


# Глобальный кэш для модели
_cached_model = None


def get_model():
    """Возвращает экземпляр ChatOllama для разовых запросов (без чекпоинтеров и инструментов)."""
    global _cached_model
    if _cached_model is None:
        _cached_model = ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            reasoning=True,
            # temperature=0.3,  # низкая температура для более детерминированных ответов
        )
    return _cached_model
