from django import forms
from typing import TYPE_CHECKING
from django.contrib.contenttypes.admin import (
    BaseGenericInlineFormSet,  # type: ignore
    GenericTabularInline,
)
from django.contrib.admin.options import InlineModelAdmin

from core.managers import RLSManagerPermissions

if TYPE_CHECKING:
    pass


class RLSInlineMixin(InlineModelAdmin):
    def has_change_permission(self, request, obj=None) -> bool:
        """Проверяет, может ли пользователь изменять записи."""
        if request.user.is_superuser:  # type: ignore
            return True

        if obj:
            return RLSManagerPermissions.can_edit_object(request.user, obj)  # type: ignore

        return False

    # def get_formset(self, request, obj=None, **kwargs):
    #     FormSet = super().get_formset(request, obj, **kwargs)

    #     class RequestFormSet(FormSet):
    #         def __init__(self, *args, **kwargs):
    #             kwargs["request"] = request
    #             super().__init__(*args, **kwargs)

    #     return RequestFormSet
