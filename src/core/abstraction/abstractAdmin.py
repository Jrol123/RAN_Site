from typing import TYPE_CHECKING

from django.contrib.admin import ModelAdmin

from core.managers import RLSManager

if TYPE_CHECKING:
    from django.db.models import QuerySet


class AbstractAdmin(ModelAdmin):
    def get_queryset(self, request) -> "QuerySet":
        """`get_queryset` с фильтрацией в зависимости от пользователя"""
        full_qs = super().get_queryset(request)
        return RLSManager.apply(full_qs, request.user, self.model)  # type: ignore
