from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.forms import RangeWidget
from django.forms import ValidationError
from polymorphic.admin import PolymorphicInlineSupportMixin, StackedPolymorphicInline
from psycopg2.extras import DateRange

from core.abstraction.abstractAdmin import AbstractAdmin, AffiliationMixin
from core.abstraction.abstractInlines import RLSInlineMixin
from core.authorAdmin import AuthorWithoutRoleInline

from .models import (
    Conference,
    ConferencePresentation,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    Presentation,
    ScientificPresentation,
)


class DateInput(forms.DateInput):
    input_type = "date"


class ConferencePresentationForm(forms.ModelForm):
    # dates = DateRangeField(widget=RangeWidget(AdminDateWidget()))

    class Meta:
        model = ConferencePresentation
        exclude = ("single_date",)
        widgets = {
            "dates": RangeWidget(AdminDateWidget()),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # def __init__(self, user=None, *args, **kwargs):
        #         super().__init__(*args, **kwargs)
        #         if user:
        if self.instance:
            if not self.instance.dates:
                self.initial["dates"] = DateRange(
                    self.instance.single_date, self.instance.single_date
                )


class ConferenceForm(forms.ModelForm):
    class Meta:
        model = Conference
        fields = "__all__"

    def has_changed(self):
        # Если у объекта ещё нет pk (новый), считаем форму изменённой
        if not self.instance.pk:
            return True
        return super().has_changed()


class ConferenceInline(RLSInlineMixin, admin.StackedInline):
    model = Conference
    form = ConferenceForm
    min_num = 1
    can_delete = False

    classes = ("conference-inline",)


# Полиморфные инлайны для Presentation
PRESENTATION_COMMON_FIELDS: list[str] = []

MINIMAL_INLINES = 1


class PresentationInline(RLSInlineMixin, StackedPolymorphicInline):
    class MediaPresentationInline(RLSInlineMixin, StackedPolymorphicInline.Child):
        model = MediaPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["name_media", "type_media"]  # type: ignore

    class EducationalScientificPresentationInline(
        RLSInlineMixin, StackedPolymorphicInline.Child
    ):
        model = EducationalScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["school", "auditory"]  # type: ignore

    class ScientificPresentationInline(RLSInlineMixin, StackedPolymorphicInline.Child):
        model = ScientificPresentation
        fields = (
            PRESENTATION_COMMON_FIELDS + []  # Нет дополнительных полей # type: ignore
        )

    class PopScientificPresentationInline(
        RLSInlineMixin, StackedPolymorphicInline.Child
    ):
        model = PopScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["organizer", "auditory"]  # type: ignore

    model = Presentation
    child_inlines = (
        MediaPresentationInline,
        EducationalScientificPresentationInline,
        ScientificPresentationInline,
        PopScientificPresentationInline,
    )  # type: ignore
    # extra = 1
    # can_delete = False
    max_num = 1
    # min_num = 1 # Не используется min_num, т. к. почему-то он считается за extra = 1

    def get_formset(self, request, obj=None, **kwargs):
        """Переопределяем formset для добавления валидации"""
        formset = super().get_formset(request, obj, **kwargs)
        original_clean = formset.clean

        has_change_permission = super().has_change_permission(request, obj)

        def custom_clean(self):
            if obj and not has_change_permission:
                return
            # Вызываем оригинальный clean
            original_clean(self)

            # Проверяем количество форм
            forms = [
                form for form in self.forms if form.has_changed() or form.instance.pk
            ]

            if len(forms) != MINIMAL_INLINES:
                raise ValidationError("Вы добавили слишком мало выступлений!")

            # Проверяем, что выбран тип
            for form in forms:
                if (
                    form.cleaned_data
                    and "DELETE" in form.cleaned_data
                    and form.cleaned_data["DELETE"]
                ):
                    continue

                if form.instance:
                    # Определяем тип по экземпляру модели
                    if isinstance(form.instance, MediaPresentation):
                        form.instance.presentation_type = "media"  # type: ignore
                    elif isinstance(form.instance, EducationalScientificPresentation):
                        form.instance.presentation_type = "school"  # type: ignore
                    elif isinstance(form.instance, ScientificPresentation):
                        form.instance.presentation_type = "scientific"  # type: ignore
                    elif isinstance(form.instance, PopScientificPresentation):
                        form.instance.presentation_type = "popscientific"  # type: ignore

        formset.clean = custom_clean
        return formset

    classes = ("presentation-inline",)


@admin.register(ConferencePresentation)
class ConferencePresentationAdmin(PolymorphicInlineSupportMixin, AbstractAdmin, AffiliationMixin):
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

    def save_model(self, request, obj, form, change):
        """Автоматически устанавливаем created_by"""
        if not change:  # Только при создании
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def display_dates(self, obj):
        """Отображение дат в читаемом формате"""
        if obj.dates:
            return f"{obj.dates.lower} - {obj.dates.upper}"
        return obj.single_date

    display_dates.short_description = "Даты проведения"  # type: ignore

    def get_formsets_with_inlines(self, request, obj=None):
        """Динамически показываем нужные инлайны в зависимости от типа публикации"""
        formsets_with_inlines = super().get_formsets_with_inlines(request, obj)

        if obj:
            # Для существующего объекта фильтруем инлайны
            filtered_formsets = []
            for formset, inline in formsets_with_inlines:
                if isinstance(inline, AuthorWithoutRoleInline):
                    filtered_formsets.append((formset, inline))
                elif (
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
                filtered_formsets = [
                    (formset, inline)
                    for formset, inline in formsets_with_inlines
                    if isinstance(inline, (ConferenceInline, AuthorWithoutRoleInline))
                ]
            elif publication_type == "oral":
                filtered_formsets = [
                    (formset, inline)
                    for formset, inline in formsets_with_inlines
                    if isinstance(inline, (PresentationInline, AuthorWithoutRoleInline))
                ]
            return filtered_formsets

        return formsets_with_inlines

    def save_related(self, request, form, formsets, change):
        """
        Автоматически обновляем presentation_type в дочерних моделях Presentation
        на основе выбранного подтипа
        """
        super().save_related(request, form, formsets, change)

        # Обновляем presentation_type для всех связанных Presentation
        if form.instance.publication_type == "oral":
            presentations = form.instance.oral  # через related_name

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

    def render_change_form(self, request, context, *args, **kwargs):
        # Добавляем mapping типов в контекст для JavaScript

        obj = kwargs.get("obj")

        if "add" not in request.path and "change" in request.path:
            if obj and obj.publication_type == "oral":
                # Получаем mapping ID content types
                content_types = {}
                for model_class in [
                    MediaPresentation,
                    EducationalScientificPresentation,
                    ScientificPresentation,
                    PopScientificPresentation,
                ]:
                    ct = ContentType.objects.get_for_model(model_class)
                    content_types[model_class.__name__.lower()] = str(ct.id)

                context["presentation_type_mapping"] = content_types

        if obj:
            context["is_already_created"] = True
            context["publication_type_value"] = obj.publication_type
            context["can_edit"] = super()._has_full_access(request, obj)
        else:
            context["is_already_created"] = False
            context["can_edit"] = True

        return super().render_change_form(request, context, *args, **kwargs)

    change_form_template = (
        "admin/conferences_presentations/ConferencePresentation/change_form.html"
    )

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/conference_admin.js",
        )


# TODO!: Нужно скрыть всё, что находится ниже!
# @admin.register(MediaPresentation)
# class MediaPresentationAdmin(AbstractAdmin):
#     list_display = ("conferencePresentation", "name_media", "type_media")

#     def has_add_permission(self, request):
#         """Запрещаем создание `Review` напрямую"""
#         return False

#     def has_change_permission(self, request, obj=None):
#         """Запрещаем изменение `Review` напрямую"""
#         return False


# @admin.register(EducationalScientificPresentation)
# class EducationalScientificPresentationAdmin(AbstractAdmin):
#     list_display = ("conferencePresentation", "school", "auditory")

#     def has_add_permission(self, request):
#         """Запрещаем создание `Review` напрямую"""
#         return False

#     def has_change_permission(self, request, obj=None):
#         """Запрещаем изменение `Review` напрямую"""
#         return False


# @admin.register(ScientificPresentation)
# class ScientificPresentationAdmin(AbstractAdmin):
#     list_display = ("conferencePresentation",)

#     def has_add_permission(self, request):
#         """Запрещаем создание `Review` напрямую"""
#         return False

#     def has_change_permission(self, request, obj=None):
#         """Запрещаем изменение `Review` напрямую"""
#         return False


# @admin.register(PopScientificPresentation)
# class PopScientificPresentationAdmin(AbstractAdmin):
#     list_display = ("conferencePresentation", "organizer", "auditory")

#     def has_add_permission(self, request):
#         """Запрещаем создание `Review` напрямую"""
#         return False

#     def has_change_permission(self, request, obj=None):
#         """Запрещаем изменение `Review` напрямую"""
#         return False
