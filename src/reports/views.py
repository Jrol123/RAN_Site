from datetime import date
import json
from typing import Type

from django import forms
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db.models import Model, Q
from django.db.models.query import QuerySet
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from docxtpl import DocxTemplate
from dal import autocomplete
from django.template.loader import render_to_string

from conferences_presentations.models import (
    Conference,
    ConferencePresentation,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from core.abstraction.abstractFunctions import get_object_or_none
from core.abstraction.abstractModels import current_year, dates_for_year
from core.models import CPPSRate, Department
from expertise.models import Expertise
from field_study.models import FieldResearchReport, FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import (
    Article,
    Collection,
    Monograph,
    Publication,
)
from reports.services import StatisticsService
from reviews.models import DegreeWork, MastersWork, QualifyingWork, ScientificWork
from scientific_guidance.models import ScientificGuidance
from teaching_activities.models import TeachingActivities
from users.models import CustomUser

from .models import (
    CPPSArbitrary,
    CPPSReport,
    DepartmentReport,
    IndividualReport,
    ReportItem,
)

User = get_user_model()

LIST_MODELS: list[Type[Model]] = [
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

MODELS: list[Type[Model] | dict[Type[Model], list[str]]] = [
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
    raise forms.ValidationError("FIX MODELS!")


def _get_content_type_map() -> dict[Type[Model], ContentType]:
    """Возвращает словарь `{Model: content_type_id}`"""
    mapping: dict[Type[Model], ContentType] = {}
    for obj in LIST_MODELS:
        mapping[obj] = ContentType.objects.get_for_model(obj)
    return mapping


class GetUsersForEditingAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        c_user = self.request.user
        groups = c_user.groups.all()
        if c_user.is_superuser or groups.filter(name="Секретарь института").exists():
            return CustomUser.objects.all()
        elif groups.filter(name="Руководитель подразделения").exists():
            return CustomUser.objects.filter(department=c_user.department)
        return [c_user]


class StatisticsForm(forms.Form):
    STATISTIC_TYPES = [
        ("dep", "По подразделению"),
        ("user", "По пользователю"),
    ]
    statistic_type = forms.ChoiceField(
        choices=STATISTIC_TYPES, label="Тип статистики", initial="user"
    )
    start_date = forms.DateField(
        label="Начальная дата", widget=forms.DateInput(attrs={"type": "date"})
    )
    end_date = forms.DateField(
        label="Конечная дата", widget=forms.DateInput(attrs={"type": "date"})
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(), required=False, label="Подразделение"
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.all(),
        required=False,
        label="Пользователь",
    )

    def __init__(self, c_user, *args, **kwargs):
        super().__init__(*args, **kwargs)

        def get_users_queryset(c_user) -> QuerySet[CustomUser, CustomUser]:
            groups = c_user.groups.all()
            if (
                c_user.is_superuser
                or groups.filter(name="Секретарь института").exists()
            ):
                return CustomUser.objects.all()
            elif groups.filter(name="Руководитель подразделения").exists():
                return CustomUser.objects.filter(department=c_user.department)
            return User.objects.filter(id=c_user.id)

        def get_departments_queryset(c_user) -> QuerySet[Department, Department]:
            groups = c_user.groups.all()
            if (
                c_user.is_superuser
                or groups.filter(name="Секретарь института").exists()
            ):
                return Department.objects.all()
            elif groups.filter(name="Руководитель подразделения").exists():
                return Department.objects.filter(pk=c_user.department.id)
            return Department.objects.filter(name="NONEXISTENT")

        self.fields["user"].queryset = get_users_queryset(c_user)
        self.fields["department"].queryset = get_departments_queryset(c_user)

    def clean(self):
        cleaned_data = super().clean()
        stat_type = cleaned_data.get("statistic_type")
        department = cleaned_data.get("department")
        user = cleaned_data.get("user")

        if stat_type == "dep" and not department:
            raise forms.ValidationError("Необходимо выбрать подразделение!")
        if stat_type == "user" and not user:
            raise forms.ValidationError("Необходимо выбрать пользователя!")
        return cleaned_data

    # class Meta:
    #     widgets = {
    #         "user": autocomplete.Select2(
    #             url="get_users_for_editing-autocomplete",
    #             attrs={"data-allow-clear": "false"},
    #         )
    #     }


def get_filtered_objects(filters: list[Q]) -> list[Model]:
    """Возвращает отфильтрованные `Model` из всех моделей из `MODELS`"""

    def _bad_model(mod_dict: dict, model_name) -> bool:
        return not (
            isinstance(mod_dict[model_name], list)
            and all(isinstance(x, str) for x in mod_dict[model_name])
        )

    result: list[Model] = []
    for model in MODELS:
        if isinstance(model, dict):
            main_model = list(model.keys())[0]
            if _bad_model(model, main_model):
                raise ValueError(
                    "Неправильно задана model в MODELS: ",
                    main_model,
                    model,
                )

            qs = main_model.objects.filter(*filters).distinct().select_related()
            for item in qs:
                for sub in model[main_model]:
                    if hasattr(item, sub):
                        result.append(getattr(item, sub))
                        break
        else:
            qs = model.objects.filter(*filters).distinct()
            result.extend(qs)
    return result


def date_filter(dates: tuple[date, date]) -> Q:
    return Q(date__gte=dates[0]) & Q(date__lte=dates[1])


def user_filter(user: "User") -> Q:
    return Q(author__employee=user)


def department_filter(department: Department) -> Q:
    return Q(author__department_at_moment=department)


@staff_member_required
def get_user_cppsRates(request):
    """Возвращает HTML таблицы с баллами для выбранного пользователя."""
    user_id = request.GET.get("user_id")
    if not user_id:
        return HttpResponse("")

    try:
        user = get_user_model().objects.get(pk=user_id)
    except get_user_model().DoesNotExist:
        return HttpResponse("")

    # Берём даты для текущего года (как в save_model)
    start_date, end_date = dates_for_year(current_year())
    current_cpps_rate = get_object_or_none(CPPSRate, year=start_date.year)

    if not current_cpps_rate:
        return HttpResponse("<p class='errornote'>Не заполнены критерии КБПР</p>")

    filtered_objects = StatisticsService.get_filtered_objects(
        (start_date, end_date), user
    )

    objects_urls_values = []
    for obj in filtered_objects:
        obj_type = ContentType.objects.get_for_model(obj)
        real_type = _get_parent_content_type(obj_type)
        app_label = real_type.app_label
        model_name = real_type.model
        url = reverse(f"admin:{app_label}_{model_name}_change", args=[obj.pk])
        rate = current_cpps_rate.evaluate(obj, user)
        objects_urls_values.append((obj, url, rate))

    context = {
        "objects_urls_values": objects_urls_values,
    }
    html = render_to_string(
        "admin/reports/CPPS/user_cpps_rates.html", context, request=request
    )
    return HttpResponse(html)


@staff_member_required
def statistics_view(request) -> HttpResponse:
    form = StatisticsForm(data=request.POST or None, c_user=request.user)
    statistics_data = None

    if request.method == "POST" and form.is_valid():
        stat_type = form.cleaned_data["statistic_type"]
        start_date = form.cleaned_data["start_date"]
        end_date = form.cleaned_data["end_date"]
        dates = (start_date, end_date)

        filters = [date_filter(dates)]

        if stat_type == "dep":
            department = form.cleaned_data["department"]
            filters.append(department_filter(department))
            objs = get_filtered_objects(filters)
            objects_urls = []
            for obj in objs:
                obj_type = ContentType.objects.get_for_model(obj)
                real_type = _get_parent_content_type(obj_type)
                app_label = real_type.app_label
                model_name = real_type.model
                url = reverse(f"admin:{app_label}_{model_name}_change", args=[obj.pk])
                objects_urls.append((obj, url))
            statistics_data = {
                "type": "dep",
                "department": department,
                "total_objects": len(objs),
                "objects": objects_urls,
            }
        elif stat_type == "user":
            user = form.cleaned_data["user"]
            filters.append(user_filter(user))
            objs = get_filtered_objects(filters)
            statistics_data = {
                "type": "user",
                "user": user,
                "total_objects": len(objs),
                "objects": objs,
            }

    context = {
        "form": form,
        "statistics_data": statistics_data,
    }
    return render(request, "admin/reports/Statistics/statistics.html", context)


@staff_member_required
def create_individual_report(request):
    """
    AJAX-обработчик для создания индивидуального отчёта сотрудника.
    Ожидает JSON с полями:
        - employee_id: ID пользователя, для которого создаётся отчёт
        - department_report_id: ID родительского отчёта отдела (опционально)
    """
    try:
        data = json.loads(request.body)
        employee_id = data.get("employee_id")
        department_report_id = data.get("department_report_id")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not employee_id:
        return JsonResponse({"error": "employee_id is required"}, status=400)

    employee = get_object_or_404(User, pk=employee_id)

    # Определяем период отчёта
    if department_report_id:
        dept_report = get_object_or_404(DepartmentReport, pk=department_report_id)
        start_date = dept_report.start_date
        end_date = dept_report.end_date
    else:
        start_date, end_date = dates_for_year(current_year())

    # Создаём или получаем существующий отчёт
    report, created = IndividualReport.objects.get_or_create(
        created_by=employee,
        start_date=start_date,
        end_date=end_date,
        edited_by=request.user,
        defaults={"status": "in_progress"},
    )

    # Если отчёт только что создан, сразу заполняем его объектами
    if created:
        available_objects = StatisticsService.get_filtered_objects(
            input_dates=(start_date, end_date), user=employee
        )

        for work_obj in available_objects:
            ct = ContentType.objects.get_for_model(work_obj)
            ReportItem.objects.create(
                report=report,
                content_type=ct,
                object_id=work_obj.pk,
                comment_fields={},
                is_selected_user=False,
            )

    return JsonResponse({"success": True, "report_id": report.pk, "created": created})


@staff_member_required
def generate_individual_report(
    request, object_id
) -> HttpResponse | HttpResponseRedirect:
    obj = get_object_or_404(IndividualReport, pk=object_id)

    content_types = _get_content_type_map()

    if request.method == "POST":
        user = obj.created_by
        report_items = obj.r_items.select_related().all()

        dict_objects = {}
        for model in [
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
        ]:
            filtered_objs = report_items.filter(content_type=content_types[model])
            lt = []
            for filtered_obj in filtered_objs:
                lt.append((filtered_obj, filtered_obj.content_object))
            dict_objects[model._meta.model_name] = {
                "title": model._meta.verbose_name,
                "params": lt,
            }

        response = HttpResponse(content_type="text/docx")
        response["Content-Disposition"] = (
            f'attachment; filename="IndividualReport_{obj.start_date.year}.docx"'
        )

        doc = DocxTemplate(
            "./src/reports/report_templates/IndividualReportTemplate.docx"
        )
        doc_context = {
            "user": user,
            "dict_objects": dict_objects,
        }
        doc.render(doc_context)
        doc.save(response)

        # Если возвращаете файл, браузер останется на текущей странице
        return response
    # print("I didn't return anything")

    # Если GET-запрос – возможно, просто редирект на страницу редактирования
    return redirect(reverse("admin:reports_individualreport_change", args=[object_id]))


@staff_member_required
def generate_department_report(
    request, object_id
) -> HttpResponse | HttpResponseRedirect:
    obj = get_object_or_404(DepartmentReport, pk=object_id)

    content_types = _get_content_type_map()

    if request.method == "POST":
        user = obj.created_by
        report_ids = request.POST.getlist("IndividualReport")  # список ID
        filtered_reports = [
            IndividualReport.objects.filter(pk=idx).select_related().first()
            for idx in report_ids
        ]
        filtered_objects: list[ReportItem] = []

        for report in filtered_reports:
            filtered_objects.extend(report.r_items.select_related().all())
        selected_objects: list[ReportItem] = list(
            filter(lambda rp: rp.is_selected_department, filtered_objects)
        )
        """Объекты с пометкой 'главный результат подразделения'"""

        dict_objects = {}
        for model in [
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
        ]:
            filtered_objs = filter(
                lambda rp: rp.content_type == content_types[model], filtered_objects
            )
            lt = []
            for filtered_obj in filtered_objs:
                lt.append((filtered_obj, filtered_obj.content_object))
            dict_objects[model._meta.model_name] = {
                "title": model._meta.verbose_name,
                "selected_objects": selected_objects,
                "params": lt,
            }

        response = HttpResponse(content_type="text/docx")
        response["Content-Disposition"] = (
            f'attachment; filename="DepartmentReport_{obj.start_date.year}.docx"'
        )

        doc = DocxTemplate(
            "./src/reports/report_templates/DepartmentReportTemplate.docx"
        )
        doc_context = {
            "user": user,
            "dict_objects": dict_objects,
        }
        doc.render(doc_context)
        doc.save(response)

        # Если возвращаете файл, браузер останется на текущей странице
        return response
    # print("I didn't return anything")

    # Если GET-запрос – возможно, просто редирект на страницу редактирования
    return redirect(reverse("admin:reports_departmentreport_change", args=[object_id]))


@staff_member_required
def generate_cpps_report(request, object_id) -> HttpResponse | HttpResponseRedirect:
    obj = get_object_or_404(CPPSReport, pk=object_id)

    if request.method == "POST":
        user = obj.created_by
        input_dates = obj.dates
        current_CPPSRate = CPPSRate.objects.get(year=input_dates[0].year)

        filtered_objects: list[Model]
        """Объекты пользователя"""
        if user is not None and input_dates is not None:
            filtered_objects = StatisticsService.get_filtered_objects(input_dates, user)

        rates = []
        for object in filtered_objects:
            rates.append(current_CPPSRate.evaluate(object, request.user))
        objects_values = zip(filtered_objects, rates)

        response = HttpResponse(content_type="text/docx")
        response["Content-Disposition"] = (
            f'attachment; filename="CPPSReport_{obj.start_date.year}.docx"'
        )

        arbitrary_values = CPPSArbitrary.objects.filter(cpps=obj).values_list(
            "name", "value"
        )

        doc = DocxTemplate("./src/reports/report_templates/CPPSReportTemplate.docx")
        doc_context = {
            "user": user,
            "objects_values": objects_values,
            "arbitrary_values": arbitrary_values,
        }
        doc.render(doc_context)
        doc.save(response)

        # Если возвращаете файл, браузер останется на текущей странице
        return response
    # print("I didn't return anything")

    # Если GET-запрос – возможно, просто редирект на страницу редактирования
    return redirect(reverse("admin:reports_cppsreport_change", args=[object_id]))
