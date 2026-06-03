import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q, QuerySet
from django.forms import ValidationError
from django.urls import reverse
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langchain_ollama import ChatOllama

from conferences_presentations.models import (
    Conference,
    ConferencePresentation,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from core.abstraction.abstractFunctions import get_object_or_none
from core.abstraction.abstractModels import current_date
from core.models import Department
from expertise.models import Expertise
from field_study.models import FieldResearchReport, FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import Article, Collection, Monograph, Publication
from reports.services import StatisticsService
from reviews.models import DegreeWork, MastersWork, QualifyingWork, ScientificWork
from scientific_guidance.models import ScientificGuidance
from teaching_activities.models import TeachingActivities
from users.models import CustomUser

User = get_user_model()

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://llm:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")


LIST_MODELS = [
    Expertise,
    FieldStudy,
    OrganizationalWork,
    ScientificWork,
    ScientificGuidance,
    DegreeWork,
    MastersWork,
    Conference,
    MediaPresentation,
    EducationalScientificPresentation,
    ScientificPresentation,
    PopScientificPresentation,
    Article,
    Monograph,
    FieldResearchReport,
    Collection,
]

MODELS = [
    {Publication: list(Publication.TYPES.keys())},
    {ConferencePresentation: list(ConferencePresentation.TYPES.keys())},
    Expertise,
    FieldStudy,
    OrganizationalWork,
    ScientificWork,
    {QualifyingWork: list(QualifyingWork.TYPES.keys())},
    ScientificGuidance,
]


def _get_parent_content_type(model: ContentType) -> ContentType:
    """Функция для определения родительского `ContentType`"""
    MODELS_simple: list[ContentType] = [
        ContentType.objects.get_for_model(Expertise),
        ContentType.objects.get_for_model(FieldStudy),
        ContentType.objects.get_for_model(FieldResearchReport),
        ContentType.objects.get_for_model(OrganizationalWork),
        ContentType.objects.get_for_model(ScientificWork),
        ContentType.objects.get_for_model(ScientificGuidance),
        ContentType.objects.get_for_model(TeachingActivities),
    ]
    MODELS_list: list[tuple[list[str], ContentType]] = [
        (
            list(Publication.TYPES.keys()),
            ContentType.objects.get_for_model(Publication),
        ),
        (
            list(ConferencePresentation.FULL_TYPES),
            ContentType.objects.get_for_model(ConferencePresentation),
        ),
        (
            list(QualifyingWork.FULL_TYPES),
            ContentType.objects.get_for_model(QualifyingWork),
        ),
    ]
    if model in MODELS_simple:
        return model
    for keylist, modeltype in MODELS_list:
        # print(model.model, keylist)
        if model.model in keylist:
            return modeltype
    raise ValidationError("FIX MODELS!")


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
            f"- {statvar.verbose_name} (internal='{statvar.internal_name}'): фильтры: {filter_desc}"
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
- Если пользователь просит показать статистику по своему подразделению не вызывай get_department. Вызывай сразу statistics вызывай с department_name=''
- Если пользователь просит показать статистику по самому себе не вызывай get_user. Вызывай сразу statistics вызывай с user_pk=''
- Обязательно пиши тип статистики (statistic_type) беря название из internal
- Если пользователь не указывает дату в сообщении, используй дату за всё время.
- Если требуется взять дату за всё время, бери в качестве date_start='01.01.2026', date_end=<КОНЕЦ ТЕКУЩЕГО ГОДА>
- В качестве выхода этой функции будет набор объектов, ссылки на них и их краткое описание. Набор объектов может быть пустым. Бери статистику ТОЛЬКО ПО ЭТИМ ОБЪЕКТАМ.
- На выходе перечисляй объекты вместе с их ссылками. К примеру: <a href="ССЫЛКА">НАЗВАНИЕ СТАТЬИ</a>.
- Все аргументы передавай как строки.
Примеры использования statistics:
- Если пользователь просит показать статистику по подразделению "Философы" за прошлый год, сначала получи подразделение с помощью инструмента get_department, затем вызови statistics с аргументами: statistic_type='department', filters={{'date_start': <ПЕРВОЕ ЯНВАРЯ ПРОШЛОГО ГОДА>, 'date_end': <ТРИДЦАТЬ ПЕРВОЕ ДЕКАБРЯ ПРОШЛОГО ГОДА>, 'department_name': <ПОЛУЧЕННОЕ НАЗВАНИЕ ПОДРАЗДЕЛЕНИЯ>}}.
- Если пользователь просит показать статистику по человеку "Андрей Владимирович" из подразделения "Философы" за этот месяц, сначала получи человека с помощью инструмента get_user(user_firstname='Андрей', user_lastname='Владимирович', user_department='Философы'), затем вызови statistics с аргументами: statistic_type='user', filters={{'date_start': <НАЧАЛО ТЕКУЩЕГО МЕСЯЦА>, 'date_end': <КОНЕЦ ЭТОГО МЕСЯЦА>, 'user_pk': <ПОЛУЧЕННОЕ ЗНАЧЕНИЕ ПОЛЬЗОВАТЕЛЯ ИЗ get_user>}}.
- Если пользователь просит показать статистику по себе, вызови statistic_type='user', filters={{'date_start': '01.01.2026', 'date_end': <КОНЕЦ ТЕКУЩЕГО ГОДА>, 'user_pk': ''}}
Правила использования get_date:
- Когда требуется получить текущую дату, всегда используй эту функцию.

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
def get_user(
    runtime: ToolRuntime[Context],
    user_firstname: Optional[str] = None,
    user_lastname: Optional[str] = None,
    user_patronymic: Optional[str] = None,
    user_department: Optional[str] = None,
) -> str:
    """Получить пользователя по наименованию"""
    filters: list[Q] = []
    if user_department:
        dep = Department.objects.filter(name__icontains=user_department)
        if len(dep) == 1:
            filters.append(Q(department=dep[0]))
    if user_firstname:
        filters.append(Q(first_name__icontains=user_firstname))
    if user_lastname:
        filters.append(Q(last_name__icontains=user_lastname))
    if user_patronymic:
        filters.append(Q(patronymic__icontains=user_patronymic))

    obj = User.objects.filter(*filters)
    if len(obj) == 0:
        return "По данному запросу не нашлось пользователей"
    if len(obj) != 1:
        return "По данному запросу нашлось несколько пользователей"
    return obj[0].pk


@tool
def get_date(runtime: ToolRuntime[Context]):
    """Получить текущую дату."""
    return current_date().strftime("%d.%m.%Y")


def get_users_queryset(c_user: User) -> QuerySet[CustomUser, CustomUser]:
    groups = c_user.groups.all()
    if c_user.is_superuser or groups.filter(name="Секретарь института").exists():
        return CustomUser.objects.all()
    elif groups.filter(name="Руководитель подразделения").exists():
        return CustomUser.objects.filter(department=c_user.department)
    return User.objects.filter(id=c_user.id)


def get_departments_queryset(c_user: User) -> QuerySet[Department, Department]:
    groups = c_user.groups.all()
    if c_user.is_superuser or groups.filter(name="Секретарь института").exists():
        return Department.objects.all()
    elif groups.filter(name="Руководитель подразделения").exists():
        return Department.objects.filter(name=c_user.department.name)
    return Department.objects.filter(name="NONEXISTENT")


@tool
def statistics(
    runtime: ToolRuntime[Context],
    statistic_type: str,
    filters: dict[str, str | None],
):
    """
    Получает статистику.
    """

    def check_department_privilegies(
        c_user: CustomUser, department: Department | None
    ) -> bool:
        avaiable_departments = get_departments_queryset(c_user)
        return department in avaiable_departments

    def check_user_privilegies(c_user: User, user: User | None) -> bool:
        avaiable_users = get_users_queryset(c_user)
        return user in avaiable_users

    def check_global_privilegies(c_user: User) -> bool:
        groups = c_user.groups.all()
        return c_user.is_superuser or groups.filter(name="Секретарь института").exists()

    current_user = CustomUser.objects.get(id=runtime.context.user_id)

    if "date_start" not in filters:
        return "Не указана начальная дата!"
    if "date_end" not in filters:
        return "Не указана конечная дата!"
    dates = (
        datetime.strptime(filters["date_start"], "%d.%m.%Y").date(),
        datetime.strptime(filters["date_end"], "%d.%m.%Y").date(),
    )

    if statistic_type == "global":
        if not check_global_privilegies(current_user):
            return "У пользователя недостаточно прав для выполнения общей статистики"

        filtered_objects = StatisticsService.get_filtered_objects(dates, is_global=True)

    if statistic_type == "user":
        if "user_pk" not in filters:
            return "Не указан пользователь!"
        if filters["user_pk"] == "":
            user = current_user
        else:
            user = get_object_or_none(User, pk=filters["user_pk"])
        if not check_user_privilegies(current_user, user):
            return "У текущего пользователя нет прав получать статистику по этому пользователю"

        filtered_objects = StatisticsService.get_filtered_objects(dates, user=user)

    if statistic_type == "department":
        if "department_name" not in filters:
            return "Не указано подразделение!"
        if filters["department_name"] == "":
            department = current_user.department
        else:
            department = get_object_or_none(
                Department, name__icontains=filters["department_name"]
            )
        if not check_department_privilegies(current_user, department):
            return "У текущего пользователя нет прав получать статистику по этому подразделению"

        filtered_objects = StatisticsService.get_filtered_objects(
            dates, department=department
        )

    if len(filtered_objects) == 0:
        return "Нет объектов за этот промежуток времени"

    urls = []
    for obj in filtered_objects:
        obj_type = ContentType.objects.get_for_model(obj)
        real_type = _get_parent_content_type(obj_type)
        app_label = real_type.app_label
        model_name = real_type.model
        url = reverse(f"admin:{app_label}_{model_name}_change", args=[obj.pk])
        urls.append(url)
    objs = list(zip(filtered_objects, urls))

    return objs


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
