# conferences/admin.py
from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import DateRangeField, RangeWidget
from polymorphic.admin import PolymorphicInlineSupportMixin, StackedPolymorphicInline

from core.admin import AuthorWithoutRoleInline

from .models import (
    ConferencePresentation,
    Conference,
    Presentation,
    MediaPresentation,
    EducationalScientificPresentation,
    ScientificPresentation,
    PopScientificPresentation,
)


class DateInput(forms.DateInput):
    input_type = "date"


class ConferencePresentationForm(forms.ModelForm):
    dates = DateRangeField(widget=RangeWidget(AdminDateWidget()))

    class Meta:
        model = ConferencePresentation
        fields = "__all__"


class ConferenceInline(admin.StackedInline):
    model = Conference
    extra = 1
    can_delete = False
    fields = ()  # Нет дополнительных полей у Conference

    classes = ("conference-inline",)


# Полиморфные инлайны для Presentation
PRESENTATION_COMMON_FIELDS = ["presentation_type"]
class PresentationInline(StackedPolymorphicInline):
    class MediaPresentationInline(StackedPolymorphicInline.Child):
        model = MediaPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["name_media", "type_media"]

    class EducationalScientificPresentationInline(StackedPolymorphicInline.Child):
        model = EducationalScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["school", "auditory"]

    class ScientificPresentationInline(StackedPolymorphicInline.Child):
        model = ScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + []  # Нет дополнительных полей

    class PopScientificPresentationInline(StackedPolymorphicInline.Child):
        model = PopScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["organizer", "auditory"]

    model = Presentation
    child_inlines = (
        MediaPresentationInline,
        EducationalScientificPresentationInline,
        ScientificPresentationInline,
        PopScientificPresentationInline,
    )
    extra = 1
    can_delete = False
    max_num = 1
    

    classes = ("presentation-inline",)


@admin.register(ConferencePresentation)
class ConferencePresentationAdmin(PolymorphicInlineSupportMixin, admin.ModelAdmin):
    form = ConferencePresentationForm

    list_display = (
        "id",
        "conference_name",
        "place",
        "display_dates",
        "publication_type",
        "status",
    )
    list_filter = ("publication_type", "status", "format_event")
    search_fields = ("conference_name", "place")

    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    "conference_name",
                    "place",
                    "dates",
                    "url",
                )
            },
        ),
        (
            "Форматы участия",
            {
                "fields": (
                    "format_event",
                    "format_participation",
                    "publication_type",
                )
            },
        ),
        (
            "Дополнительная информация",
            {
                "fields": (
                    "status",
                    "approx_count_participants",
                )
            },
        ),
    )

    inlines = [AuthorWithoutRoleInline, PresentationInline, ConferenceInline]

    def display_dates(self, obj):
        """Отображение дат в читаемом формате"""
        if obj.dates:
            return f"{obj.dates.lower} - {obj.dates.upper}"
        return "-"

    display_dates.short_description = "Даты проведения"

    def get_formsets_with_inlines(self, request, obj=None):
        """Динамически показываем нужные инлайны в зависимости от типа публикации"""
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

        if obj:
            # Для существующего объекта фильтруем инлайны
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if (
                    isinstance(inline, ConferenceInline)
                    and obj.publication_type == "conference"
                ):
                    filtered_formsets.append((formset, inline))
                elif (
                    isinstance(inline, PresentationInline)
                    and obj.publication_type == "oral"
                ):
                    filtered_formsets.append((formset, inline))
            return filtered_formsets

        # Для нового объекта определяем по данным из запроса
        if request.method == "POST":
            publication_type = request.POST.get("publication_type")
            if publication_type == "conference":
                return [
                    (formset, inline)
                    for formset, inline in formsets_with_inlines
                    if isinstance(inline, ConferenceInline)
                ]
            elif publication_type == "oral":
                return [
                    (formset, inline)
                    for formset, inline in formsets_with_inlines
                    if isinstance(inline, PresentationInline)
                ]

        return formsets_with_inlines

    def save_related(self, request, form, formsets, change):
        """
        Автоматически обновляем presentation_type в дочерних моделях Presentation
        на основе выбранного подтипа
        """
        super().save_related(request, form, formsets, change)

        # Обновляем presentation_type для всех связанных Presentation
        if form.instance.publication_type == "oral":
            presentations = form.instance.ConferencePresentation  # через related_name

            if hasattr(presentations, "specific"):  # Используем полимофную связь
                presentation = presentations.specific
                if isinstance(presentation, MediaPresentation):
                    presentations.presentation_type = "media"
                elif isinstance(presentation, EducationalScientificPresentation):
                    presentations.presentation_type = "school"
                elif isinstance(presentation, ScientificPresentation):
                    presentations.presentation_type = "scientific"
                elif isinstance(presentation, PopScientificPresentation):
                    presentations.presentation_type = "popscientific"
                presentations.save(update_fields=["presentation_type"])

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/conference_admin.js",  # Создадим этот файл для динамического скрытия/показа инлайнов
        )
        # css = {"all": ("css/conference_admin.css",)}


# Дополнительная админка для отдельных типов Presentation (опционально)
@admin.register(MediaPresentation)
class MediaPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation", "name_media", "type_media")


@admin.register(EducationalScientificPresentation)
class EducationalScientificPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation", "school", "auditory")


@admin.register(ScientificPresentation)
class ScientificPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation",)


@admin.register(PopScientificPresentation)
class PopScientificPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation", "organizer", "auditory")
