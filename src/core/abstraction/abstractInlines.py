from typing import TYPE_CHECKING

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
