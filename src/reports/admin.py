from datetime import date, datetime
from typing import Any

from django.contrib.admin import ModelAdmin, register
from django.contrib.contenttypes.models import ContentType
from django.db.models import Model
from django.forms import CharField, ModelForm, TextInput
from django.http.request import HttpRequest
from django.http.response import HttpResponse

from core.abstraction.abstractAdmin import AbstractAdmin
from core.abstraction.abstractModels import current_date, current_year, dates_for_year
from core.models import Author

from .models import (
    BaseReport,
    DepartmentReport,
    IndividualReport,
    ReportItem,
    Statistic,
)
from .services import StatisticsService


class IndividualReportForm(ModelForm):
    model = IndividualReport

    fields = "__all__"  # type: ignore

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


@register(IndividualReport)
class IndividualReportAdmin(AbstractAdmin):
    readonly_fields = ["status"]
    fields = readonly_fields  # type:ignore
    form = IndividualReportForm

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
            department = request.user.department  # type: ignore
            input_dates = dates_for_year(current_year())
        # endregion

        filtered_objects: list[Model]
        """Объекты пользователя"""
        if user is not None and input_dates is not None:
            filtered_objects = StatisticsService.get_filtered_objects(input_dates, user)

        previous_ids: dict[int, list[int]] = {}
        previous_comments: dict[tuple[int, int], str] = {}
        """Объект: id по существующим ReportItem"""
        if obj:
            previous_items = obj.items.all().values_list(
                "content_type_id", "object_id", "comment_fields"
            )
            for ct_id, obj_id, comment_json in previous_items:
                if previous_ids.get(ct_id):
                    previous_ids[ct_id].append(obj_id)
                else:
                    previous_ids[ct_id] = [obj_id]
                previous_comments[(ct_id, obj_id)] = comment_json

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

        print(
            f"Context:\nUser: {user}\nDates: {input_dates}\nFO: {filtered_objects}\nPI: {previous_ids}\nPC: {previous_comments}\nCTM: {content_type_map}\nEF: {extra_fields}",
        )

        return super().render_change_form(request, context, add, change, form_url, obj)

    def save_model(self, request, obj, form, change):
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
            (item.content_type_id, item.object_id): item for item in obj.items.all()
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
                if is_selected:
                    # Если выбран, сохраняем словарь (даже пустой)
                    item.comment_fields = extra_data if extra_data else {}
                else:
                    item.comment_fields = None
                item.save()
            else:
                # Создаём запись всегда, даже если не выбран (comment_fields = None)
                comment_fields = extra_data if is_selected else None
                ReportItem.objects.create(
                    report=obj,
                    content_type=ct,
                    object_id=work_obj.pk,
                    comment_fields=comment_fields,
                )

    def _get_content_type_map(self, objects):
        """Возвращает словарь `{object: content_type_id}` для быстрого использования в шаблоне"""
        mapping = {}
        for obj in objects:
            mapping[obj] = ContentType.objects.get_for_model(obj).pk
        return mapping

    change_form_template = "admin/reports/IndividualReport/change_form.html"


@register(DepartmentReport)
class DepartmentReportAdmin(AbstractAdmin):
    pass


@register(Statistic)
class StatisticAdmin(ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    # def get_changelist(self, request, **kwargs):
    #     """
    #     Используем стандартный ChangeList, но позже полностью заменим его содержимое.
    #     """
    #     return super().get_changelist(request, **kwargs)

    def changelist_view(self, request, extra_context=None):
        """
        Основное представление списка (change list).
        Здесь мы формируем данные для отчёта.
        """
        # 1. Получаем параметры фильтрации из GET-запроса
        #    Например: ?user_id=5&date_from=2023-01-01&date_to=2023-12-31
        user_id = request.GET.get("user")
        date_from = request.GET.get("date_from")
        date_to = request.GET.get("date_to")
        # date_from = datetime(2026, 1, 1)
        # date_to = datetime(2026, 12, 31)

        # 2. Вызываем ваш сервис
        stats_service = StatisticsService.get_filtered_objects(
            (date_from, date_to), request.user
        )
        print("GOTTEN OBJECTS:")
        print(stats_service)
        print("THEIR AUTHORS: ")
        for obj in stats_service:
            print(obj.publication._get_authors())
        # Предположим, GetStatistic принимает user_id, date_from, date_to
        # и возвращает список словарей или объектов с указанными полями
        raw_data = stats_service.GetStatistic(
            user_id=user_id, date_from=date_from, date_to=date_to
        )

        # 3. Превращаем полученные данные в список экземпляров нашей модели
        fake_queryset = []
        for idx, item in enumerate(raw_data, start=1):
            # item — предположительно словарь
            fake_queryset.append(
                UserWorkStatistic(
                    work_id=item.get("id", idx),
                    title=item.get("title", ""),
                    date=item.get("date"),
                    status=item.get("status", ""),
                    user_name=item.get("user_name", ""),
                )
            )

        # 4. Создаём объект ChangeList, но заменим его result_list
        cl = super().changelist_view(request, extra_context).context_data["cl"]
        cl.result_list = fake_queryset
        cl.full_result_count = len(fake_queryset)
        cl.result_count = len(fake_queryset)

        # 5. Передаём в контекст дополнительные переменные (например, для формы фильтра)
        extra_context = extra_context or {}
        extra_context["user_id"] = user_id
        extra_context["date_from"] = date_from
        extra_context["date_to"] = date_to

        return super().changelist_view(request, extra_context=extra_context)
