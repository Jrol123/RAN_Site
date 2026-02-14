from datetime import datetime
from django.contrib.admin import register, ModelAdmin
from django.forms import CharField, ModelForm, TextInput

from core.abstraction.abstractAdmin import CleanAbstractAdmin
from core.models import Author
from .services import StatisticsService

from .models import DepartmentReport, IndividualReport, Statistic


class IndividualReportForm(ModelForm):
    model = IndividualReport

    fields = "__all__"  # type: ignore

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        print(self.fields["status"])


@register(IndividualReport)
class IndividualReportAdmin(CleanAbstractAdmin):
    readonly_fields = ["status"]
    fields = readonly_fields  # type:ignore
    form = IndividualReportForm

    # def get_fieldsets(self, request, obj=None):
    #     fieldsets = super().get_fieldsets(request, obj)
    #     if request.method == "POST" and "_generate_stats" in request.POST:
    #         # Динамически добавляем блок со статистикой
    #         fieldsets = list(fieldsets)
    #         fieldsets.append(("Статистика", {"fields": ("_generated_stats",)}))
    #     return fieldsets

    # def render_change_form(
    #     self, request, context, add=False, change=False, form_url="", obj=None
    # ):
    #     if "_generate_stats" in request.POST:
    #         stats = "123"
    #         context["adminform"].form.fields["_generated_stats"] = CharField(
    #             initial=stats,
    #             label="Сгенерированная статистика",
    #             required=False,
    #             widget=TextInput(attrs={"readonly": "readonly"}),
    #         )
    #         # Запоминаем в сессии или в контексте, что нужно показать поле
    #         context["show_stats"] = True
    #         context["stats_value"] = stats
    #     return super().render_change_form(request, context, add, change, form_url, obj)

    # change_form_template = "admin/reports/IndividualReport/change_form.html"


@register(DepartmentReport)
class DepartmentReportAdmin(CleanAbstractAdmin):
    pass


@register(Statistic)
class StatisticAdmin(ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def get_changelist(self, request, **kwargs):
        """
        Используем стандартный ChangeList, но позже полностью заменим его содержимое.
        """
        print("!!!!GET_CHANGELIST FUNCTION!!!!")
        return super().get_changelist(request, **kwargs)

    def changelist_view(self, request, extra_context=None):
        """
        Основное представление списка (change list).
        Здесь мы формируем данные для отчёта.
        """
        # 1. Получаем параметры фильтрации из GET-запроса
        #    Например: ?user_id=5&date_from=2023-01-01&date_to=2023-12-31
        user_id = request.GET.get("user_id")
        # date_from = request.GET.get('date_from')
        # date_to = request.GET.get('date_to')
        date_from = datetime(2026, 1, 1)
        date_to = datetime(2026, 12, 31)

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
