from django import forms
from django.contrib import admin
from django.contrib.postgres.forms import DateRangeField, RangeWidget
from django.contrib.admin.widgets import AdminDateWidget
from polymorphic.admin import (
    PolymorphicInlineSupportMixin,
    StackedPolymorphicInline,
    PolymorphicParentModelAdmin,
    PolymorphicChildModelAdmin,
    PolymorphicChildModelFilter,
)

from core.admin import AuthorOnlyInline, AuthorInline, AuthorWithoutRoleInline
from .models import (
    ConferencePresentation,
    Conference,
    Presentation,
    MediaPresentation,
    EducationalScientificPresentation,
    ScientificPresentation,
    PopScientificPresentation,
)


# class ConferencePresentationDateRangeWidget(RangeWidget):
#     def __init__(self, attrs=None):
#         widgets = (
#             forms.DateInput(attrs={"type": "date"}),
#             forms.DateInput(attrs={"type": "date"}),
#         )
#         super().__init__(widgets, attrs)


class ConferencePresentationForm(forms.ModelForm):
    dates = DateRangeField(widget=RangeWidget(AdminDateWidget()))

    class Meta:
        model = ConferencePresentation
        fields = "__all__"


class ConferenceInline(admin.StackedInline):
    model = Conference
    extra = 1
    can_delete = False
    max_num = 1  # Только одна конференция может быть связана

    classes = ("conference-inline",)


class PresentationPolymorphicInline(StackedPolymorphicInline):
    class MediaPresentationInline(StackedPolymorphicInline.Child):
        model = MediaPresentation
        fields = ("name_media", "type_media")

    class EducationalScientificPresentationInline(StackedPolymorphicInline.Child):
        model = EducationalScientificPresentation
        fields = ("school", "auditory")

    class ScientificPresentationInline(StackedPolymorphicInline.Child):
        model = ScientificPresentation
        # Если у ScientificPresentation нет специфичных полей, можно оставить пустым
        fields = ()

    class PopScientificPresentationInline(StackedPolymorphicInline.Child):
        model = PopScientificPresentation
        fields = ("organizer", "auditory")

    model = Presentation
    child_inlines = (
        MediaPresentationInline,
        EducationalScientificPresentationInline,
        ScientificPresentationInline,
        PopScientificPresentationInline,
    )
    extra = 1
    can_delete = False
    max_num = 1  # Только одно выступление может быть связано

    classes = ("presentation-inline",)


@admin.register(ConferencePresentation)
class ConferencePresentationAdmin(PolymorphicInlineSupportMixin, admin.ModelAdmin):
    form = ConferencePresentationForm

    list_display = (
        "id",
        "conference_name",
        "place",
        "get_dates_range",
        "publication_type",
        "status",
    )

    list_filter = (
        "publication_type",
        "status",
        "format_event",
        "format_participation",
    )

    search_fields = (
        "conference_name",
        "place",
    )

    # change_form_template = "admin/conferences/conference_presentation/change_form.html"

    inlines = [
        AuthorWithoutRoleInline, PresentationPolymorphicInline, ConferenceInline
    ]

    def get_dates_range(self, obj):
        """Форматирование DateRangeField для отображения в списке"""
        if obj.dates:
            return f"{obj.dates.lower} - {obj.dates.upper}"
        return ""

    get_dates_range.short_description = "Даты проведения"

    def get_fieldsets(self, request, obj=None):
        """Разделяем поля на логические группы"""
        fieldsets = (
            (
                "Основная информация",
                {
                    "fields": (
                        "conference_name",
                        "place",
                        "dates",
                        "status",
                    ),
                    "description": "Основные сведения о мероприятии",
                },
            ),
            (
                "Формат проведения",
                {
                    "fields": (
                        "format_event",
                        "format_participation",
                        "publication_type",
                    ),
                    "description": "Форматы проведения и участия",
                },
            ),
            (
                "Дополнительная информация",
                {
                    "fields": (
                        "approx_count_participants",
                        "url",
                    ),
                    "description": "Дополнительные параметры",
                },
            ),
        )
        return fieldsets

    def get_formsets_with_inlines(self, request, obj=None):
        """
        Динамически показываем нужные inline в зависимости от publication_type
        """
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

        if obj:
            # Если объект уже существует, фильтруем инлайны по типу публикации
            filtered_formsets = []

            for formset, inline in formsets_with_inlines:
                # Всегда показываем инлайн авторов
                if isinstance(
                    inline, (AuthorWithoutRoleInline, AuthorInline, AuthorOnlyInline)
                ):
                    filtered_formsets.append((formset, inline))

                # В зависимости от типа публикации показываем соответствующий инлайн
                elif (
                    isinstance(inline, ConferenceInline)
                    and obj.publication_type == "conference"
                ):
                    filtered_formsets.append((formset, inline))

                elif (
                    isinstance(inline, PresentationPolymorphicInline)
                    and obj.publication_type == "oral"
                ):
                    filtered_formsets.append((formset, inline))

            return filtered_formsets

        # При создании нового объекта показываем все инлайны
        return formsets_with_inlines

    def save_related(self, request, form, formsets, change):
        """
        Сохраняем связанные объекты и обновляем расчетные поля
        """
        super().save_related(request, form, formsets, change)

        # Здесь можно добавить расчеты, если они понадобятся
        # Например, расчет total_affiliation из твоего комментария в модели

        # Пример:
        # form.instance.total_affiliation = form.instance.calculate_total_affiliation()
        # form.instance.save(update_fields=["total_affiliation"])

    class Media:
        # css = {"all": ("css/conference_admin.css",)}
        js = (
            "admin/js/jquery.init.js",
            "js/conference_admin.js",
        )


# Админки для дочерних моделей Presentation (если нужен отдельный доступ)
@admin.register(MediaPresentation)
class MediaPresentationAdmin(PolymorphicChildModelAdmin):
    base_model = MediaPresentation
    list_display = ("conferencePresentation", "name_media", "type_media")
    list_filter = ("type_media",)


@admin.register(EducationalScientificPresentation)
class EducationalScientificPresentationAdmin(PolymorphicChildModelAdmin):
    base_model = EducationalScientificPresentation
    list_display = ("conferencePresentation", "school", "auditory")


@admin.register(ScientificPresentation)
class ScientificPresentationAdmin(PolymorphicChildModelAdmin):
    base_model = ScientificPresentation
    list_display = ("conferencePresentation",)


@admin.register(PopScientificPresentation)
class PopScientificPresentationAdmin(PolymorphicChildModelAdmin):
    base_model = PopScientificPresentation
    list_display = ("conferencePresentation", "organizer", "auditory")


# Родительская админка для всех типов Presentation (опционально)
@admin.register(Presentation)
class PresentationParentAdmin(PolymorphicParentModelAdmin):
    base_model = Presentation
    child_models = (
        MediaPresentation,
        EducationalScientificPresentation,
        ScientificPresentation,
        PopScientificPresentation,
    )
    list_display = (
        "conferencePresentation",
        "presentation_type",
        "get_conference_name",
        "get_conference_dates",
    )
    list_filter = (PolymorphicChildModelFilter, "presentation_type")

    def get_conference_name(self, obj):
        return obj.conferencePresentation.conference_name

    get_conference_name.short_description = "Конференция"

    def get_conference_dates(self, obj):
        return obj.conferencePresentation.dates

    get_conference_dates.short_description = "Даты конференции"
