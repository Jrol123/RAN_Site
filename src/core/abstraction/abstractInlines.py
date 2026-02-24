from typing import TYPE_CHECKING

from django.contrib.admin import StackedInline

from core.managers import RLSManagerPermissions

if TYPE_CHECKING:
    pass


class RLSInlineMixin:
    def has_change_permission(self, request, obj=None) -> bool:
        """Проверяет, может ли пользователь изменять записи."""
        if obj:
            return RLSManagerPermissions.can_edit_object(request.user, obj)  # type: ignore

        return True

    def has_delete_permission(self, request, obj=None) -> bool:
        return self.has_change_permission(request, obj)


class DatesInlineMixin(StackedInline):
    readonly_fields = ("formatted_dates",)

    # class Meta:
    exclude = [
            "formatted_dates",
        ]

    def get_fields(self, request, obj):
        fields = list(super().get_fields(request, obj))

        if obj and not self.has_change_permission(request, obj):
            # В режиме просмотра заменяем dates на formatted_dates
            if "dates" in fields:
                idx = fields.index("dates")
                fields.remove("dates")
                fields.insert(idx, "formatted_dates")

        return fields
