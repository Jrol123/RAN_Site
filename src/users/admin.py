from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


class CustomUserAdmin(UserAdmin):
    # Добавляем новые поля в отображение в админке

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        (
            ("Персональная информация"),
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "patronymic",
                    "department",
                    "rank",
                    "email",
                )
            },
        ),
        (
            ("Разрешения"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (("Important dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "username",
                    "first_name",
                    "last_name",
                    "patronymic",
                    "department",
                    "usable_password",
                    "password1",
                    "password2",
                ),
            },
        ),
    )

    # fieldsets = UserAdmin.fieldsets + (
    #     (None, {"fields": ("department", "patronymic")}),
    # )
    # Добавляем новые поля в форму создания пользователя
    # add_fieldsets = UserAdmin.add_fieldsets + (
    #     (None, {"fields": ("department", "patronymic")}),
    # )

    list_display = ["full_name", "department", "groups_str"]

    search_fields = ["first_name", "last_name", "patronymic", "department__name"]


admin.site.register(CustomUser, CustomUserAdmin)
