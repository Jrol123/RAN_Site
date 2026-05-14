import json
import re
from dataclasses import dataclass
from typing import Callable, Dict

from dal import autocomplete
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.db.models.query import QuerySet
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from langchain_core.messages import HumanMessage
from django.template.loader import render_to_string
from conferences_presentations.models import (
    Conference,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from core.abstraction.abstractFunctions import get_object_or_none
from expertise.models import Expertise
from field_study.models import FieldResearchReport, FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import Article, Collection, Monograph
from reviews.models import DegreeWork, MastersWork, ScientificWork
from scientific_guidance.models import ScientificGuidance

from .models import Author, ChatMessage, ChatSession, Journal, JournalTypeLevel
from .services.llm import Context, get_agent, get_model

# LIST_MODELS: list[Type[Model]] = [
#     Expertise,
#     FieldStudy,
#     OrganizationalWork,
#     ScientificWork,
#     ScientificGuidance,
#     DegreeWork,
#     MastersWork,
#     Conference,
#     MediaPresentation,
#     EducationalScientificPresentation,
#     ScientificPresentation,
#     PopScientificPresentation,
#     Article,
#     Monograph,
#     FieldResearchReport,
#     Collection,
# ]


@dataclass
class CitationParseRoute:
    internal_name: str
    """article"""
    verbose_name: str
    """Статья"""
    fields: Dict[str, tuple[str, str, Callable]]
    """Имя поля: verbose, путь, функция обработки"""


def _getJournal(journal_name: str) -> str | None:
    pobj = get_object_or_none(Journal, name=journal_name)
    if pobj:
        return "_".join([journal_name, str(pobj.pk)])
    return None


PUBLICATION_GENERAL_FIELDS: Dict[str, tuple[str, str, Callable]] = {
    "name_publication": ("Название публикации", "name_publication", str),
    "year_publication": ("Год публикации", "year_publication", int),
    "quarter_publication": ("Квартал публикации", "quarter_publication", int),
}


LIST_CITATIONS = [
    CitationParseRoute(
        internal_name="article",
        verbose_name="Статья",
        fields=PUBLICATION_GENERAL_FIELDS
        | {
            "journal": ("Название журнала", "article-0-journal", _getJournal),
            "issue_number": ("№ выпуска", "article-0-issue_number", str),
            "pages": ("Страницы", "article-0-pages", str),
            "doi": ("ДОИ", "article-0-doi", str),
        },
    ),
    CitationParseRoute(
        internal_name="monograph",
        verbose_name="Монография",
        fields=PUBLICATION_GENERAL_FIELDS
        | {
            "isbn": ("ISBN", "monograph-0-isbn", str),
            "printing": ("Тираж", "monograph-0-printing", int),
            "publisher": ("Издатель", "monograph-0-publisher", str),
            "chapter": ("Раздел", "monograph-0-chapter", str),
            "is_scientific": (
                "Является научной монографией",
                "monograph-0-is_scientific",
                bool,
            ),
            "has_stamp": ("Имеет гриф института", "monograph-0-has_stamp", bool),
        },
    ),
    CitationParseRoute(
        internal_name="collection",
        verbose_name="Сборник",
        fields=PUBLICATION_GENERAL_FIELDS
        | {
            "name_object": ("Название доклада", "collection-0-name_object", str),
            "pages": ("Страницы доклада в сборнике", "collection-0-pages", str),
        },
    ),
]


def generate_citations_description(type_option: str):
    citation_route = next(
        (
            citation_route
            for citation_route in LIST_CITATIONS
            if citation_route.internal_name == type_option
        ),
        None,
    )
    if not citation_route:
        return json.dumps({"error": f"Тип публикации '{type_option}' не найден"})

    filter_desc = "\n".join(
        [
            f"- {field} ({descr})"
            for field, (descr, path, func) in citation_route.fields.items()
        ]
    )
    return filter_desc


@login_required
@require_http_methods(["POST"])
def parse_citation(request, type_option: str):
    """Принимает строку цитирования, возвращает извлечённые поля."""
    data = json.loads(request.body)
    citation_text = data.get("citation", "").strip()
    if not citation_text:
        return JsonResponse({"error": "Пустое цитирование"}, status=400)

    model = get_model()
    citations_desc = generate_citations_description(type_option)
    prompt = f"""
Ты — помощник по извлечению библиографических данных. Из следующего цитирования извлеки:
{citations_desc}

Цитирование:
{citation_text}

Ответ дай ТОЛЬКО в формате JSON, без пояснений, например:
{{"journal": "Дальневост. матем. журн.", "doi": "123321", "issue_number": "2", "year_publication": "2024", "quarter_publication" : "", "pages": "193–199", "name_publication": "Оптимальное управление внутривенной лазерной абляцией"}}
Если поле не найдено, укажи пустую строку.
"""
    response = model.invoke([HumanMessage(content=prompt)])
    try:
        # Извлекаем JSON из ответа (модель может добавить текст)
        content = response.content
        # Ищем блок с JSON

        match = re.search(r"\{.*\}", content, re.DOTALL)
        if match:
            result = json.loads(match.group())
        else:
            result = json.loads(content)
    except Exception as e:
        return JsonResponse(
            {"error": f"Ошибка парсинга ответа LLM: {str(e)}", "raw": content},
            status=422,
        )

    result_func = {}

    for name_param, (_, path, func_param) in next(
        (
            citation_route
            for citation_route in LIST_CITATIONS
            if citation_route.internal_name == type_option
        ),
        None,
    ).fields.items():
        val = result[name_param]
        if val == "":
            val = None

        result_func[name_param] = {"val": func_param(val) if val else val, "path": path}

    return JsonResponse({"fields": result_func})


@login_required
@require_http_methods(["GET"])
def get_session_messages(request, session_id) -> JsonResponse:
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    messages = ChatMessage.objects.filter(session=session).order_by("created_at")
    data = [{"role": msg.role, "content": msg.content} for msg in messages]
    return JsonResponse({"messages": data})


@login_required
@require_http_methods(["POST"])
def create_session(request):
    session = ChatSession.objects.create(user=request.user)
    return JsonResponse({"session_id": session.id})


@login_required
@require_http_methods(["POST"])
def send_message(request, session_id):
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    data = json.loads(request.body)
    user_message = data.get("message", "").strip()
    if not user_message:
        return JsonResponse({"error": "Empty message"}, status=400)

    # Сохраняем сообщение пользователя
    ChatMessage.objects.create(session=session, role="user", content=user_message)

    # Берём последние 20 сообщений для контекста (скользящее окно)
    history = list(
        ChatMessage.objects.filter(session=session).order_by("-created_at")[:20]
    )
    history.reverse()  # в хронологическом порядке
    messages = [{"role": msg.role, "content": msg.content} for msg in history]

    agent = get_agent()
    context = Context(user_id=str(request.user.id), session_id=session.id)

    # Вызываем агента синхронно
    result = agent.invoke({"messages": messages}, context=context)

    # Извлекаем последний ответ ассистента
    last_message = result["messages"][-1]
    assistant_content = last_message.content

    # Сохраняем ответ
    ChatMessage.objects.create(
        session=session, role="assistant", content=assistant_content
    )

    # print(result["messages"])
    # print("---")
    # print(result)

    # Собираем команды от вызовов open_page
    # commands = []
    # for msg in result["messages"]:
    #     if hasattr(msg, "tool_calls") and msg.tool_calls:
    #         for tc in msg.tool_calls:
    #             if tc["name"] == "open_page":
    #                 commands.append(tc["args"])

    commands = []
    for idx, msg in enumerate(result["messages"]):
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                if tc["name"] == "open_page":
                    if hasattr(result["messages"][idx + 1], "content"):
                        commands.append(json.loads(result["messages"][idx + 1].content))
                    elif hasattr(result["messages"][idx + 1], "args"):
                        commands.append(result["messages"][idx + 1].args)

    return JsonResponse({"response": assistant_content, "commands": commands})


class ContentTypeAutocomplete(autocomplete.Select2QuerySetView):

    list_model_verbose_names: list[str] = [
        Expertise._meta.verbose_name,
        FieldStudy._meta.verbose_name,
        OrganizationalWork._meta.verbose_name,
        ScientificWork._meta.verbose_name,
        ScientificGuidance._meta.verbose_name,
        DegreeWork._meta.verbose_name,
        MastersWork._meta.verbose_name,
        Conference._meta.verbose_name,
        MediaPresentation._meta.verbose_name,
        EducationalScientificPresentation._meta.verbose_name,
        ScientificPresentation._meta.verbose_name,
        PopScientificPresentation._meta.verbose_name,
        Article._meta.verbose_name,
        Monograph._meta.verbose_name,
        FieldResearchReport._meta.verbose_name,
        Collection._meta.verbose_name,
    ]  # type: ignore

    list_model_inside_names: list[str] = [
        Expertise._meta.model_name,
        FieldStudy._meta.model_name,
        OrganizationalWork._meta.model_name,
        ScientificWork._meta.model_name,
        ScientificGuidance._meta.model_name,
        DegreeWork._meta.model_name,
        MastersWork._meta.model_name,
        Conference._meta.model_name,
        MediaPresentation._meta.model_name,
        EducationalScientificPresentation._meta.model_name,
        ScientificPresentation._meta.model_name,
        PopScientificPresentation._meta.model_name,
        Article._meta.model_name,
        Monograph._meta.model_name,
        FieldResearchReport._meta.model_name,
        Collection._meta.model_name,
    ]  # type: ignore

    list_model_names = {
        vn: ln for vn, ln in zip(list_model_verbose_names, list_model_inside_names)
    }

    @classmethod
    def _get_applicable_verbose_names(cls, q: str):
        """Возвращает список имён из `list_model_inside_names`, который подходит под запрос"""
        q = q.lower()
        result = []
        for vn in cls.list_model_verbose_names:
            if vn.lower().startswith(q):
                result.append(cls.list_model_names[vn])

        return result

    def get_queryset(self) -> QuerySet[ContentType, ContentType]:
        if not self.q:
            return ContentType.objects.filter(model__in=self.list_model_inside_names)
        filtered_inside_names = self._get_applicable_verbose_names(self.q)
        return ContentType.objects.filter(Q(model__in=filtered_inside_names))


class AttributeAutocomplete(autocomplete.Select2ListView):
    def get_list(self):
        content_types = self.forwarded.get("content_type", None)
        if not content_types:
            return []

        try:
            # content_types может быть списком (если используется множественный выбор)
            if isinstance(content_types, list):
                ids = [int(x) for x in content_types]
            else:
                ids = [int(content_types)]
            qs = ContentType.objects.filter(id__in=ids)
        except (ValueError, ContentType.DoesNotExist):
            return []

        # Получаем модели по выбранным типам контента
        model_classes = [ct.model_class() for ct in qs if ct.model_class()]
        if not model_classes:
            return []

        # Собираем имена полей, исключая служебные и связи
        fields_set = set()
        for mc in model_classes:
            # mc._meta.fields
            for field in mc._meta.get_fields():
                if field.is_relation or field.primary_key:
                    continue
                # field.name
                fields_set.add(field.verbose_name)

        fields = list(fields_set)

        # Фильтрация по введённой строке
        if self.q:
            fields = [f for f in fields if f.lower().startswith(self.q.lower())]

        return fields


class LevelAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self) -> QuerySet[JournalTypeLevel, JournalTypeLevel]:
        qs = JournalTypeLevel.objects.all()

        journal_type = self.forwarded.get("journal_type", None)
        if journal_type:
            if isinstance(journal_type, (int, str)):
                qs = qs.filter(journal_type_id=int(journal_type))
            elif isinstance(journal_type, list):
                list_jt = []
                for item in journal_type:
                    list_jt.append(int(item))
                qs = qs.filter(journal_type_id__in=list_jt)
        else:
            return JournalTypeLevel.objects.none()

        if self.q:
            qs = qs.filter(Q(name__icontains=self.q))

        return qs


class JournalAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self) -> QuerySet[Journal, Journal]:
        qs = Journal.objects.all()
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs


def journal_details(request, journal_id) -> JsonResponse:
    try:
        journal = Journal.objects.get(pk=journal_id)
        journal_types = journal.get_journal_types()
        # type_id, type_name, level_name = journal.get_primary_type_and_level()
        return JsonResponse(journal_types)
    except Journal.DoesNotExist:
        return JsonResponse(
            {
                "type": "",
                "type_id": "",
                "level_id": "",
                "level": "",
            }
        )


def get_user_unread_works(request) -> HttpResponse:
    user_id = request.GET.get("user_id")
    if not user_id:
        return HttpResponse("")

    try:
        user = get_user_model().objects.get(pk=user_id)
    except get_user_model().DoesNotExist:
        return HttpResponse("")

    objects = Author.objects.filter(employee=user, has_read=False)

    filtered_objects = []

    for obj in objects:
        object_ct = obj.content_type
        object_m = obj.content_object
        app_label = object_ct.app_label
        model_name = object_ct.model
        url = reverse(f"admin:{app_label}_{model_name}_change", args=[object_m.pk])

        filtered_objects.append((object_m, url))

    context = {
        "filtered_objects": filtered_objects,
    }
    html = render_to_string(
        "admin/coauthors_list.html", context, request=request
    )
    return HttpResponse(html)
