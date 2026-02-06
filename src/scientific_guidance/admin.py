from django.contrib import admin

from core.abstraction.abstractAdmin import AbstractAdmin
from core.authorAdmin import AuthorOnlyInline

from .models import ScientificGuidance


@admin.register(ScientificGuidance)
class ScientificGuidanceAdmin(AbstractAdmin):
    list_display = (
        "id",
        "student_full_name",
        "work_type",
        "year_start",
        "defence_date",
        "status",
    )

    list_filter = (
        "work_type",
        "year_start",
    )

    search_fields = (
        "first_name",
        "second_name",
        "last_name",
    )

    fieldsets = (
        (
            "Информация о кандидате",
            {"fields": (("last_name", "first_name", "second_name"),)},
        ),
        (
            "Информация о работе",
            {
                "fields": (
                    "work_type",
                    "year_start",
                    "defence_date",
                )
            },
        ),
    )

    # def get_readonly_fields(self, request, obj=None):
    #     """Делаем year_start неизменяемым после создания"""
    #     if obj:  # редактирование существующего объекта
    #         return self.readonly_fields + ("year_start",)
    #     return self.readonly_fields
    
    inlines = [AuthorOnlyInline]
