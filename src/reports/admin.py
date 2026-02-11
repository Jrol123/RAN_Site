from django.contrib import admin
from django.forms import CharField, ModelForm, TextInput

from core.abstraction.abstractAdmin import CleanAbstractAdmin

from .models import DepartmentReport, IndividualReport


class IndividualReportForm(ModelForm):
    model = IndividualReport

    fields = "__all__"  # type: ignore

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        print(self.fields["status"])


@admin.register(IndividualReport)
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


@admin.register(DepartmentReport)
class DepartmentReportAdmin(CleanAbstractAdmin):
    pass
