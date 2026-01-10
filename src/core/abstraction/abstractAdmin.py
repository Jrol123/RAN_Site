from typing import TYPE_CHECKING

from django.contrib.admin import ModelAdmin

from core.managers import RLSManager

if TYPE_CHECKING:
    from django.db.models import QuerySet


class CreatedByAdminMixin(ModelAdmin):
    """Mixin для ModelAdmin, автоматически заполняющий created_by."""

    def save_model(self, request, obj, form, change):
        """Сохраняет модель, устанавливая created_by при создании."""
        if not change:  # Только при создании нового объекта
            print(obj.created_by)
            obj.created_by = request.user
            if hasattr(obj, "created_by"):
                obj.created_by = request.user

        super().save_model(request, obj, form, change)
        
class CleanAbstractAdmin(ModelAdmin):
    def get_queryset(self, request) -> "QuerySet":
        """`get_queryset` с фильтрацией в зависимости от пользователя"""
        full_qs = super().get_queryset(request)
        return RLSManager.apply_queryset(full_qs, request.user, self.model)  # type: ignore


class AbstractAdmin(CreatedByAdminMixin, CleanAbstractAdmin):
    pass
