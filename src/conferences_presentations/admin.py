# conferences/admin.py
from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.forms import RangeWidget
from django.forms import ValidationError
from polymorphic.admin import PolymorphicInlineSupportMixin, StackedPolymorphicInline
from psycopg2.extras import DateRange
from core.authorAdmin import AuthorWithoutRoleInline

# from django.contrib.postgres.fields import DateRange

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


class ConferenceInline(admin.StackedInline):
    model = Conference
    extra = 1
    can_delete = False
    fields = ()  # Нет дополнительных полей у Conference

    classes = ("conference-inline",)


# Полиморфные инлайны для Presentation
PRESENTATION_COMMON_FIELDS = []

MINIMAL_INLINES = 1


class PresentationInline(StackedPolymorphicInline):
    class MediaPresentationInline(StackedPolymorphicInline.Child):
        model = MediaPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["name_media", "type_media"]

        # def get_fieldsets(self, request, obj=None):
        #     return (
        #         # (None, {"fields": ("presentation_type",)}),
        #         (
        #             "Медиа",
        #             {
        #                 "fields": ("name_media", "type_media"),
        #                 "classes": ("specific-fields", "media-fields"),
        #                 "description": "Параметры",
        #             },
        #         ),
        #     )

    class EducationalScientificPresentationInline(StackedPolymorphicInline.Child):
        model = EducationalScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["school", "auditory"]

        # def get_fieldsets(self, request, obj=None):
        #     return (
        #         # (None, {"fields": ("presentation_type",)}),
        #         (
        #             "Образовательное",
        #             {
        #                 "fields": ("school", "auditory"),
        #                 "classes": ("specific-fields", "school-fields"),
        #                 "description": "Параметры",
        #             },
        #         ),
        #     )

    class ScientificPresentationInline(StackedPolymorphicInline.Child):
        model = ScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + []  # Нет дополнительных полей

        # def get_fieldsets(self, request, obj=None):
        #     return (
        #         # (None, {"fields": ("presentation_type",)}),
        #         (
        #             "Научное",
        #             {
        #                 "fields": (),
        #                 "classes": ("specific-fields", "scientific-fields"),
        #                 "description": "Научное выступление не требует дополнительных параметров",
        #             },
        #         ),
        #     )

    class PopScientificPresentationInline(StackedPolymorphicInline.Child):
        model = PopScientificPresentation
        fields = PRESENTATION_COMMON_FIELDS + ["organizer", "auditory"]

        # def get_fieldsets(self, request, obj=None):
        #     return (
        #         # (None, {"fields": ("presentation_type",)}),
        #         (
        #             "Научно-популярное",
        #             {
        #                 "fields": ("organizer", "auditory"),
        #                 "classes": ("specific-fields", "popscientific-fields"),
        #                 "description": "Параметры",
        #             },
        #         ),
        #     )

    # child_models = [
    #     MediaPresentation,
    #     EducationalScientificPresentation,
    #     ScientificPresentation,
    #     PopScientificPresentation,
    # ]

    model = Presentation
    child_inlines = (
        MediaPresentationInline,
        EducationalScientificPresentationInline,
        ScientificPresentationInline,
        PopScientificPresentationInline,
    )
    # extra = 1
    # can_delete = False
    max_num = 1
    # min_num = 1 # Не используется min_num, т. к. почему-то он считается за extra = 1

    def get_formset(self, request, obj=None, **kwargs):
        """Переопределяем formset для добавления валидации"""
        formset = super().get_formset(request, obj, **kwargs)
        original_clean = formset.clean

        def custom_clean(self):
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
                        form.instance.presentation_type = "media"
                    elif isinstance(form.instance, EducationalScientificPresentation):
                        form.instance.presentation_type = "school"
                    elif isinstance(form.instance, ScientificPresentation):
                        form.instance.presentation_type = "scientific"
                    elif isinstance(form.instance, PopScientificPresentation):
                        form.instance.presentation_type = "popscientific"

        formset.clean = custom_clean
        return formset

    classes = ("presentation-inline",)


from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db.models import Q
from .models import ConferencePresentation

User = get_user_model()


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

    def get_queryset(self, request):
        # Получаем стандартный queryset
        qs = super().get_queryset(request)

        # Если пользователь суперпользователь - всё видит
        if request.user.is_superuser:
            print("ADMIN DETECTED")
            return qs

        # Получаем группы пользователя
        user_groups = list(request.user.groups.values_list("name", flat=True))

        # Секретари института видят всё
        if "Секретари института" in user_groups:
            return qs

        # Применяем фильтрацию в зависимости от модели
        return self.apply_rls_filter(qs, request.user, user_groups)

    def apply_rls_filter(self, queryset, user, user_groups):
        """Применяем RLS фильтрацию"""
        model_name = queryset.model._meta.model_name

        # if model_name == "conferencepresentation":
        #     return self.filter_conference_presentations(queryset, user, user_groups)

        # Для других моделей можно добавить методы

        return queryset.filter(author__employee=user)

    def filter_conference_presentations(self, queryset, user, user_groups):
        """Фильтрация для ConferencePresentation"""

        # Руководители грантов видят всё
        if "Руководители грантов" in user_groups:
            return queryset

        # Руководители департаментов
        if "Руководители департаментов" in user_groups:
            try:
                from core.models import Employee

                employee = Employee.objects.get(user=user)
                if employee.department:
                    # Получаем пользователей департамента
                    department_users = User.objects.filter(
                        employee__department=employee.department
                    )
                    return queryset.filter(
                        Q(created_by__in=department_users)
                        | Q(author__employee__department=employee.department)
                    ).distinct()
            except Exception:
                pass

        # Ученые
        if "Ученые" in user_groups:
            return queryset.filter(
                Q(created_by=user) | Q(author__employee__user=user)
            ).distinct()

        # По умолчанию - только свои записи
        return queryset.filter(created_by=user)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Ограничиваем выбор в ForeignKey"""
        # Ограничиваем выбор created_by только самим собой для не-секретарей
        if db_field.name == "created_by":
            if (
                not request.user.is_superuser
                and "Секретари института"
                not in request.user.groups.values_list("name", flat=True)
            ):
                kwargs["queryset"] = User.objects.filter(id=request.user.id)
                kwargs["initial"] = request.user
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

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

    display_dates.short_description = "Даты проведения"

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
                return [
                    (formset, inline)
                    for formset, inline in formsets_with_inlines
                    if isinstance(inline, ConferenceInline)
                    or isinstance(inline, AuthorWithoutRoleInline)
                ]
            elif publication_type == "oral":
                return [
                    (formset, inline)
                    for formset, inline in formsets_with_inlines
                    if isinstance(inline, PresentationInline)
                    or isinstance(inline, AuthorWithoutRoleInline)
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

    def render_change_form(self, request, context, *args, **kwargs):
        # Добавляем mapping типов в контекст для JavaScript

        if "add" not in request.path and "change" in request.path:
            obj = context.get("original")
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

        return super().render_change_form(request, context, *args, **kwargs)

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

    def has_add_permission(self, request):
        """Запрещаем создание `Review` напрямую"""
        return False

    def has_change_permission(self, request, obj=None):
        """Запрещаем изменение `Review` напрямую"""
        return False


@admin.register(EducationalScientificPresentation)
class EducationalScientificPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation", "school", "auditory")

    def has_add_permission(self, request):
        """Запрещаем создание `Review` напрямую"""
        return False

    def has_change_permission(self, request, obj=None):
        """Запрещаем изменение `Review` напрямую"""
        return False


@admin.register(ScientificPresentation)
class ScientificPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation",)

    def has_add_permission(self, request):
        """Запрещаем создание `Review` напрямую"""
        return False

    def has_change_permission(self, request, obj=None):
        """Запрещаем изменение `Review` напрямую"""
        return False


@admin.register(PopScientificPresentation)
class PopScientificPresentationAdmin(admin.ModelAdmin):
    list_display = ("conferencePresentation", "organizer", "auditory")

    def has_add_permission(self, request):
        """Запрещаем создание `Review` напрямую"""
        return False

    def has_change_permission(self, request, obj=None):
        """Запрещаем изменение `Review` напрямую"""
        return False
