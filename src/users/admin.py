from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


class CustomUserAdmin(UserAdmin):
    # Добавляем новые поля в отображение в админке
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('department', 'phone_number', 'birth_date')}),
    )
    # Добавляем новые поля в форму создания пользователя
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('department', 'phone_number', 'birth_date')}),
    )

admin.site.register(CustomUser, CustomUserAdmin)
