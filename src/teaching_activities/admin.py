# admin.py
from django.contrib import admin
from django import forms
from .models import TeachingActivities

from core.admin import AuthorOnlyInline


# class TeachingActivitiesForm(forms.ModelForm):
#     class Meta:
#         model = TeachingActivities
#         fields = "__all__"

#     def clean(self):
#         cleaned_data = super().clean()
#         is_inner = cleaned_data.get("is_inner")
#         organization = cleaned_data.get("organization")

#         # Валидация: для внешней деятельности organization обязательно
#         if not is_inner and not organization:
#             raise forms.ValidationError(
#                 {
#                     "organization": "Для внешней деятельности необходимо указать организацию."
#                 }
#             )

#         return cleaned_data


@admin.register(TeachingActivities)
class TeachingActivitiesAdmin(admin.ModelAdmin):
    # form = TeachingActivitiesForm

    list_display = (
        "id",
        "course_name",
        "auditory_display",
        "activity_type_display",
        "count_hours",
        "quartet",
        "is_inner_display",
        "organization",
    )

    list_filter = (
        "auditory",
        "activity_type",
        "is_inner",
        "quartet",
    )

    search_fields = (
        "course_name",
        "organization",
    )

    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    "course_name",
                    "activity_type",
                    "auditory",
                )
            },
        ),
        (
            "Параметры",
            {
                "fields": (
                    "count_hours",
                    "quartet",
                )
            },
        ),
        (
            "Тип деятельности",
            {
                "fields": (
                    "is_inner",
                    "organization",
                ),
            #     "description": """
            #     <div class="help">
            #         <strong>Примечание:</strong> Если деятельность внешняя, 
            #         необходимо заполнить поле "Организация".
            #     </div>
            # """,
            },
        ),
    )
    inlines=[AuthorOnlyInline]

    def is_inner_display(self, obj):
        """Отображение типа деятельности (внутренняя/внешняя)"""
        return "Внутренняя" if obj.is_inner else "Внешняя"

    is_inner_display.short_description = "Тип"

    def save_model(self, request, obj, form, change):
        """Сохранение модели с дополнительной логикой"""
        # Если деятельность внутренняя, очищаем организацию
        if obj.is_inner:
            obj.organization = None

        super().save_model(request, obj, form, change)

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/teaching_activities_admin.js",  # JavaScript для динамического управления
        )


# JavaScript для динамического управления полями
# static/js/teaching_activities_admin.js
