from typing import TYPE_CHECKING
from polymorphic.admin import PolymorphicInlineModelAdmin
from django.forms import ModelForm as PolymorphicModelForm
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


class RLSPolymorphicForm(PolymorphicModelForm):
    """Форма для полиморфных моделей с RLS проверками."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Проверяем, может ли пользователь редактировать
        self.can_edit = kwargs.pop("has_change_permission", False)

        # Применяем ограничения к полям
        self._apply_field_restrictions()

    def _apply_field_restrictions(self):
        """Применяет ограничения к полям формы."""
        if not self.can_edit:
            # Делаем все поля readonly
            for field_name in self.fields:
                self.fields[field_name].disabled = True
                self.fields[field_name].widget.attrs["readonly"] = True


class RLSInlinePolymorphicMixin(RLSInlineMixin, PolymorphicInlineModelAdmin):
    def get_form(self, request, obj=None, **kwargs):
        """Передаем request и parent_object в форму."""
        form = super().get_form(request, obj, **kwargs)

        class CustomForm(form):
            def __new__(cls, *args, **kwargs):
                kwargs["has_change_permission"] = super().has_change_permission(
                    request, obj
                )
                return super().__new__(cls, *args, **kwargs)

        return CustomForm
