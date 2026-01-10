from typing import TYPE_CHECKING

from django.contrib.admin import ModelAdmin

from core.managers import RLSManagerPermissions, RLSManagerQuerySets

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
        return RLSManagerQuerySets.apply_queryset(full_qs, request.user, self.model)  # type: ignore

    def _has_full_access(self, request, obj):
        """Пользователь может редактировать запись полностью"""
        return RLSManagerPermissions.can_edit_object(request.user, obj)
    
    def get_readonly_fields(self, request, obj=None):
        """Переопределяем readonly поля с учетом RLS."""
        readonly_fields = list(super().get_readonly_fields(request, obj))
        
        # Если пользователь не может редактировать объект, делаем все поля readonly
        if obj and not RLSManagerPermissions.can_edit_object(request.user, obj):
            # Добавляем все поля модели
            all_fields = [field.name for field in self.model._meta.fields]
            readonly_fields = list(set(readonly_fields + all_fields))
        
        return readonly_fields


class AbstractAdmin(CreatedByAdminMixin, CleanAbstractAdmin):
    pass
