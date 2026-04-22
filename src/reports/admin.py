from datetime import date, datetime
from typing import Any, Type

from dal import autocomplete
from django.contrib.admin import ModelAdmin, TabularInline, register
from django.contrib.auth import get_user_model
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.contenttypes.models import ContentType
from django.db.models import Model, Q, QuerySet
from django.db.models.query import QuerySet
from django.forms import BaseFormSet, CharField, ModelForm, TextInput, ValidationError
from django.http.request import HttpRequest
from django.http.response import HttpResponse
from django.urls import path, reverse
from django.urls.resolvers import URLPattern

from conferences_presentations.models import (
    Conference,
    ConferencePresentation,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from core.abstraction.abstractAdmin import AbstractAdmin, CleanAbstractAdmin, EditedByAdminMixin
from core.abstraction.abstractModels import current_date, current_year, dates_for_year
from core.models import Author, CPPSRate, Department
from expertise.models import Expertise
from field_study.models import FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import (
    Article,
    Collection,
    FieldResearchReport,
    Monograph,
    Publication,
)
from reports.views import (
    create_individual_report,
    generate_cpps_report,
    generate_department_report,
    generate_individual_report,
)
from reviews.models import DegreeWork, MastersWork, QualifyingWork, ScientificWork
from scientific_guidance.models import ScientificGuidance
from teaching_activities.models import TeachingActivities

from .models import (
    BaseReport,
    CPPSArbitrary,
    CPPSReport,
    DepartmentReport,
    IndividualReport,
    ReportItem,
)
from .services import StatisticsService

User = get_user_model()

DRAFT = "draft"


def _get_content_type_map() -> dict[Type[Model], int]:
    """Возвращает словарь `{Model: content_type_id}`"""
    list_models: list[Type[Model]] = [
        Expertise,
        FieldStudy,
        FieldResearchReport,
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
    mapping = {}
    for obj in list_models:
        mapping[obj] = ContentType.objects.get_for_model(obj).pk
    return mapping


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
        print(model.model, keylist)
        if model.model in keylist:
            return modeltype
    raise ValidationError("FIX MODELS!")


class CPPSReportForm(ModelForm):
    request = None

    class Meta:
        model = CPPSReport
        fields = "__all__"  # type: ignore
        widgets = {
            "created_by": autocomplete.ModelSelect2(
                url="get_users_for_editing-autocomplete",
                attrs={"data-allow-clear": "false"},
            )
        }

    def clean(self):
        cleaned_data = super().clean()
        if self.instance.pk:
            # Объект уже создан. Не нужна проверка на уникальность
            return cleaned_data
        start_date, end_date = dates_for_year(current_year())
        user = self.request.user

        # Ищем существующий отчёт с такими же параметрами
        qs = CPPSReport.objects.filter(
            created_by=user, start_date=start_date, end_date=end_date
        )
        # При редактировании исключаем текущий объект
        qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise ValidationError(
                f"КБПР для пользователя «{user}» за период с {start_date} по {end_date} уже существует."
            )
        return cleaned_data


class IndividualReportForm(ModelForm):
    request = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    class Meta:
        model = IndividualReport
        fields = "__all__"  # type: ignore

    def clean(self):
        cleaned_data = super().clean()
        if self.instance.pk:
            # Объект уже создан. Не нужна проверка на уникальность
            return cleaned_data
        start_date, end_date = dates_for_year(current_year())
        user = self.request.user

        # Ищем существующий отчёт с такими же параметрами
        qs = IndividualReport.objects.filter(
            created_by=user, start_date=start_date, end_date=end_date
        )
        # При редактировании исключаем текущий объект
        qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise ValidationError(
                f"Отчёт для пользователя «{user}» за период с {start_date} по {end_date} уже существует."
            )
        return cleaned_data


class DepartmentReportForm(ModelForm):
    request = None

    def __init__(self, *args, **kwargs):
        # self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)

    class Meta:
        model = DepartmentReport
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        if self.instance.pk:
            # Объект уже создан. Не нужна проверка на уникальность
            return cleaned_data
        start_date, end_date = dates_for_year(current_year())
        department = self.request.user.department

        # Ищем существующий отчёт с такими же параметрами
        qs = DepartmentReport.objects.filter(
            department=department, start_date=start_date, end_date=end_date
        )
        # При редактировании исключаем текущий объект
        qs = qs.exclude(pk=self.instance.pk)

        print()
        print(qs)
        print()

        if qs.exists():
            raise ValidationError(
                f"Отчёт для подразделения «{department}» за период с {start_date} по {end_date} уже существует."
            )
        return cleaned_data


@register(IndividualReport)
class IndividualReportAdmin(EditedByAdminMixin, AbstractAdmin):
    fields = ["status", "edited_by"]
    list_display = ["created_by", "year_report", "status"]
    search_fields = ["created_by", "year_report"]
    readonly_fields = ["edited_by"]
    form = IndividualReportForm

    def get_urls(self) -> list[URLPattern]:
        urls = super().get_urls()
        custom_urls = [
            path(
                "<path:object_id>/generate-report/",
                self.admin_site.admin_view(generate_individual_report),
                name="individualreport-custom-report",
            ),
        ]
        return custom_urls + urls

    def get_form(self, request, obj=..., change=..., **kwargs):
        form = super().get_form(request, obj, change, **kwargs)
        form.request = request
        return form

    def render_change_form(
        self,
        request,
        context,
        add=False,
        change=False,
        form_url="",
        obj=None,
    ):
        # region Get data
        if obj:
            user = obj.created_by
            input_dates = obj.dates
        else:
            user = request.user
            input_dates = dates_for_year(current_year())
        # endregion

        filtered_objects: list[Model]
        """Объекты пользователя"""
        if user is not None and input_dates is not None:
            filtered_objects = StatisticsService.get_filtered_objects(input_dates, user)

        previous_ids: dict[int, list[int]] = {}
        previous_comments: dict[tuple[int, int], (str, str)] = {}
        """Объект: id по существующим ReportItem"""
        if obj:
            previous_items = obj.r_items.all().values_list(
                "is_selected_user",
                "is_selected_department",
                "content_type_id",
                "object_id",
                "comment_fields",
            )
            for (
                is_selected_user,
                is_selected_department,
                ct_id,
                obj_id,
                comment_json,
            ) in previous_items:
                if previous_ids.get(ct_id):
                    previous_ids[ct_id].append(obj_id)
                else:
                    previous_ids[ct_id] = [obj_id]
                previous_comments[(ct_id, obj_id)] = (
                    comment_json,
                    is_selected_user,
                    is_selected_department,
                )
                # 69

        # 65
        content_type_map = self._get_content_type_map(filtered_objects)

        extra_fields = BaseReport.JSON_FIELDS

        context.update(
            {
                "filtered_objects": filtered_objects,
                "previous_ids": previous_ids,
                "previous_comments": previous_comments,
                "content_type_map": content_type_map,
                "extra_fields": extra_fields,
            }
        )

        # print(
        #     f"Context:\nUser: {user}\nDates: {input_dates}\nFO: {filtered_objects}\nPI: {previous_ids}\nPC: {previous_comments}\nCTM: {content_type_map}\nEF: {extra_fields}",
        # )

        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
        # Выполняется, только если есть какие-то изменения
        if request.POST["status"] == "accepted":
            obj.status = "in_progress"
        elif request.POST["status"] == "declined":
            obj.status = DRAFT
        if not obj or not obj.pk:
            obj.start_date, obj.end_date = dates_for_year(current_year())
        super().save_model(request, obj, form, change)

        user = obj.created_by
        input_dates: tuple[date, date] = obj.dates

        available_objects = StatisticsService.get_filtered_objects(
            input_dates=input_dates, user=user
        )

        # Строим множество ключей для быстрой проверки
        new_keys = set()
        for work_obj in available_objects:
            ct = ContentType.objects.get_for_model(work_obj)
            new_keys.add((ct.pk, work_obj.pk))

        # Получаем все существующие ReportItem для этого отчёта
        existing_items = {
            (item.content_type_id, item.object_id): item for item in obj.r_items.all()
        }

        # Удаляем те, которых нет в new_keys
        for key, item in list(existing_items.items()):
            if key not in new_keys:
                item.delete()

        # Обрабатываем каждый объект из new_keys
        for work_obj in available_objects:
            ct = ContentType.objects.get_for_model(work_obj)
            key = (ct.pk, work_obj.pk)
            str_key = f"{ct.pk}_{work_obj.pk}"

            # Проверяем, был ли отмечен чекбокс в POST
            checkbox_name = f"selected_work_{ct.pk}_{work_obj.pk}"
            is_selected = checkbox_name in request.POST

            extra_data = {}
            prefix = f"extra_{str_key}_"

            for param in request.POST:
                if param.startswith(prefix):
                    field_name = param[len(prefix) :]
                    extra_data[field_name] = request.POST[param]

            if key in existing_items:
                item = existing_items[key]
                item.is_selected_user = is_selected
                item.comment_fields = extra_data if extra_data else {}
                item.save()
            else:
                comment_fields = extra_data if is_selected else {}
                ReportItem.objects.create(
                    report=obj,
                    content_type=ct,
                    object_id=work_obj.pk,
                    comment_fields=comment_fields,
                    is_selected_user=is_selected,
                )

    def _get_content_type_map(self, objects):
        """Возвращает словарь `{object: content_type_id}` для быстрого использования в шаблоне"""
        mapping = {}
        for obj in objects:
            mapping[obj] = ContentType.objects.get_for_model(obj).pk
        return mapping

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/individual_report_admin.js",
        )

    change_form_template = "admin/reports/IndividualReport/change_form.html"


def _get_users_for_department(
    department: Department,
) -> QuerySet[User, User]:
    sd = User.objects.filter(department=department)
    return sd


@register(DepartmentReport)
class DepartmentReportAdmin(AbstractAdmin):
    fields = ["status"]
    list_display = ["year_report", "department", "status"]
    search_fields = ["year_report"]

    form = DepartmentReportForm

    def get_urls(self) -> list[URLPattern]:
        urls = super().get_urls()
        custom_urls = [
            path(
                "<path:object_id>/generate-report/",
                self.admin_site.admin_view(generate_department_report),
                name="departmentreport-custom-report",
            ),
            path(
                "create-individual-report/",
                self.admin_site.admin_view(create_individual_report),
                name="create-individual-report",
            ),
        ]
        return custom_urls + urls

    def get_form(self, request, obj=..., change=..., **kwargs):
        form = super().get_form(request, obj, change, **kwargs)
        form.request = request
        return form

    def render_change_form(
        self,
        request,
        context,
        add=False,
        change=False,
        form_url="",
        obj=None,
    ):
        if obj and obj.pk:
            department = obj.department
            input_dates = obj.dates
        else:
            department = request.user.department  # type: ignore
            input_dates = dates_for_year(current_year())

        if not (department is not None and input_dates is not None):
            raise ValueError("Как у вас это вышло? У вас нет департамента и/или даты!")

        filtered_employees = _get_users_for_department(department)

        filtered_reports: dict[User, IndividualReport | str | None] = {}
        for employee in filtered_employees:
            user_report = (
                IndividualReport.objects.filter(
                    Q(created_by=employee) & Q(year_report=input_dates[0].year)
                )
                .select_related()
                .first()
            )
            if user_report is not None and user_report.status == DRAFT:
                filtered_reports[employee] = user_report.status
            else:
                filtered_reports[employee] = user_report

            # if qs:
            #     filtered_reports[employee] = qs.items
            # else:
            #     filtered_reports[employee] = None

        employee_objects: dict[
            User, list[tuple[ReportItem, Type[Model], int]] | None
        ] = {}
        for employee in filtered_employees:
            employee_report = filtered_reports[employee]

            if employee_report is None or isinstance(employee_report, str):
                employee_objects[employee] = None
                continue

            # print(f"I HAVE THESE ITEMS: {employee_report.r_items} WITH THE COUNT OF: {employee_report.r_items.count()}")

            if employee_report.r_items.count() == 0:
                employee_objects[employee] = []
                continue

            employee_items: list[tuple[ReportItem, Type[Model], int]] = []
            for report_item in employee_report.r_items.all():
                ct_id = ContentType.objects.get_for_model(report_item.content_object).pk
                employee_items.append(
                    (
                        report_item,
                        report_item.content_object,
                        ct_id,
                    )
                )
            employee_objects[employee] = employee_items

        extra_fields = BaseReport.JSON_FIELDS
        report_statuses = IndividualReport.FULL_STATUS_TYPES.copy()
        display_report_statuses = report_statuses.copy()
        display_report_statuses.pop(DRAFT)
        display_report_statuses.keys()

        context.update(
            {
                "filtered_employees": filtered_employees,
                "filtered_reports": filtered_reports,
                "report_statuses": report_statuses,
                "display_report_statuses": display_report_statuses,
                "employee_objects": employee_objects,
                "extra_fields": extra_fields,
            }
        )

        # print(
        #     f"Context:\nDepartment: {department}\nDates: {input_dates}\nFR: {filtered_reports}\nEF: {extra_fields}",
        # )

        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
        if not obj or not obj.pk:
            obj.start_date, obj.end_date = dates_for_year(current_year())
        super().save_model(request, obj, form, change)

        department = obj.department
        input_dates: tuple[date, date] = obj.dates

        filtered_employees = _get_users_for_department(department)

        for employee in filtered_employees:
            user_report = (
                IndividualReport.objects.filter(
                    Q(created_by=employee) & Q(year_report=input_dates[0].year)
                )
                .select_related()
                .first()
            )
            if not user_report:
                continue

            filtered_reportItems: list[ReportItem] = user_report.r_items.all()
            for report_item in filtered_reportItems:
                report_item_obj = report_item.content_object
                ct_id = ContentType.objects.get_for_model(report_item_obj).pk
                key = (employee.id, ct_id, report_item_obj.pk)
                str_key = "_".join(map(str, key))
                checkbox_dep = f"selected_department_{str_key}"  # chk_d_1_28_1
                is_selected_dep = checkbox_dep in request.POST
                # checkbox_emp = f"selected_user_{str_key}"
                # is_selected_emp = checkbox_emp in request.POST

                prefix = f"extra_{str_key}_"
                extra_data = {}

                for param in request.POST:
                    if not param.startswith(prefix):
                        continue
                    field_name = param[len(prefix) :]
                    extra_data[field_name] = request.POST[param]
                print("CHECK: ")
                print(extra_data, checkbox_dep, is_selected_dep, str_key)

                report_item.is_selected_department = is_selected_dep
                report_item.comment_fields = extra_data if extra_data else {}

                report_item.save()
            user_report_status = f"status_{employee.id}"
            if user_report_status:
                gotten_status = request.POST[user_report_status]
                user_report.status = gotten_status
                user_report.save()

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/department_report_admin.js",
        )

    change_form_template = "admin/reports/DepartmentReport/change_form.html"


class CPPSArbitraryInline(TabularInline):
    model = CPPSArbitrary
    extra = 0


@register(CPPSReport)
class CPPSReportAdmin(EditedByAdminMixin, CleanAbstractAdmin):
    fields = ["created_by", "edited_by"]
    list_display = ["created_by", "year_report"]
    search_fields = ["created_by", "year_report"]
    readonly_fields = ["edited_by"]

    form = CPPSReportForm

    inlines = [CPPSArbitraryInline]

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/CPPS_admin.js",
        )

    def get_form(self, request, obj=..., change=..., **kwargs):
        form = super().get_form(request, obj, change, **kwargs)
        form.request = request
        return form

    def save_model(self, request, obj, form, change):
        if not obj or not obj.pk:
            obj.start_date, obj.end_date = dates_for_year(current_year())
        super().save_model(request, obj, form, change)

    def get_urls(self) -> list[URLPattern]:
        urls = super().get_urls()
        custom_urls = [
            path(
                "<path:object_id>/generate-report/",
                self.admin_site.admin_view(generate_cpps_report),
                name="cpps-custom-report",
            ),
        ]
        return custom_urls + urls

    def get_readonly_fields(self, request, obj=None):
        append_fields = []
        if obj:
            append_fields.append("created_by")
        return list(set(append_fields + super().get_readonly_fields(request, obj)))

    def render_change_form(
        self,
        request,
        context,
        add=False,
        change=False,
        form_url="",
        obj=None,
    ):
        if obj:
            user = obj.created_by
            input_dates = obj.dates
        else:
            user = request.user
            input_dates = dates_for_year(current_year())

        current_CPPSRate = CPPSRate.objects.get(year=input_dates[0].year)

        filtered_objects: list[Model]
        """Объекты пользователя"""
        if user is not None and input_dates is not None:
            filtered_objects = StatisticsService.get_filtered_objects(input_dates, user)

        rates = []
        urls = []
        for object in filtered_objects:
            object_type = ContentType.objects.get_for_model(object)
            real_type = _get_parent_content_type(object_type)
            app_label = real_type.app_label
            model_name = real_type.model
            urls.append(
                reverse(f"admin:{app_label}_{model_name}_change", args=[object.pk])
            )

            rates.append(current_CPPSRate.evaluate(object, request.user))

        objects_urls_values = zip(filtered_objects, urls, rates)

        context.update({"objects_urls_values": objects_urls_values})

        return super().render_change_form(request, context, add, change, form_url, obj)

    change_form_template = "admin/reports/CPPS/change_form.html"
