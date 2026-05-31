from typing import TYPE_CHECKING

from django.contrib.admin import ModelAdmin

from core.abstraction.abstractFunctions import calculate_total_affiliation
from core.managers import RLSManagerPermissions, RLSManagerQuerySets

if TYPE_CHECKING:
    from django.db.models import QuerySet


class CreatedByAdminMixin(ModelAdmin):
    """Mixin для ModelAdmin, автоматически заполняющий created_by."""

    def save_model(self, request, obj, form, change):
        """Сохраняет объект, устанавливая created_by при его создании."""
        if not change and hasattr(obj, "created_by"):
            obj.created_by = request.user

        super().save_model(request, obj, form, change)


class EditedByAdminMixin(ModelAdmin):
    """Mixin для ModelAdmin, автоматически заполняющий `edited_by`."""

    def save_model(self, request, obj, form, change):
        """Сохраняет объект, устанавливая `edited_by` при его создании."""
        if hasattr(obj, "edited_by"):
            obj.edited_by = request.user

        super().save_model(request, obj, form, change)

    # class Media:
    #     exclude = ["created_by"]


class CleanAbstractAdmin(ModelAdmin):
    def get_queryset(self, request) -> "QuerySet":
        """`get_queryset` с фильтрацией в зависимости от пользователя"""
        full_qs = super().get_queryset(request)
        return RLSManagerQuerySets.apply_queryset(full_qs, request.user, self.model)  # type: ignore

    def _has_full_access(self, request, obj):
        """Пользователь может редактировать запись полностью"""
        return RLSManagerPermissions.can_edit_object(request.user, obj)

    def get_readonly_fields(self, request, obj=None):
        """Переопределяем readonly поля с учетом RLS."""
        readonly_fields = list(super().get_readonly_fields(request, obj))

        # Если пользователь не может редактировать объект, делаем все поля readonly
        if obj and not RLSManagerPermissions.can_edit_object(request.user, obj):  # type: ignore
            # Добавляем все поля модели
            all_fields = [field.name for field in self.model._meta.fields]
            readonly_fields = list(set(readonly_fields + all_fields))

        return readonly_fields


class AbstractAdmin(CreatedByAdminMixin, CleanAbstractAdmin):
    pass


class DatesMixin(AbstractAdmin):
    readonly_fields = ("formatted_dates",)

    def get_fields(self, request, obj):
        fields = list(super().get_fields(request, obj))

        if obj and not self._has_full_access(request, obj):
            # В режиме просмотра заменяем dates на formatted_dates
            if "dates" in fields:
                idx = fields.index("dates")
                fields.remove("dates")
                fields.insert(idx, "formatted_dates")

        return fields


class AffiliationMixin(ModelAdmin):
    """Миксин для добавления и высчитывания поля `total_affiliation`"""

    def save_related(self, request, form, formsets, change):
        form.save_m2m()
        for formset in formsets:
            self.save_formset(request, form, formset, change=change)

        count_foreign_work: int = 0
        if hasattr(form.instance, "count_foreign_work"):
            count_foreign_work = form.instance.count_foreign_work
        form.instance.total_affiliation = calculate_total_affiliation(
            form.instance.author.all(), count_foreign_work
        )
        form.instance.save(update_fields=["total_affiliation"])
