from django.contrib import admin
from django.contrib.contenttypes.admin import (GenericStackedInline,
                                               GenericTabularInline)
from django.forms.models import BaseInlineFormSet

from .models import Author, Department


class AuthorInlineFormset(BaseInlineFormSet): 
    @classmethod
    def get_default_prefix(cls):
        # Заменяем cls.fk на cls.ct_field для generic-связи
        return cls.ct_field.remote_field.get_accessor_name(model=cls.model).replace('+', '')

    @property
    def fk(self):
        # Создаем свойство fk, которое возвращает ct_field
        return self.ct_field
    
    def save_new(self, form, commit=True):
        # Сначала сохраняем объект без коммита, чтобы получить его экземпляр
        instance = super(AuthorInlineFormset, self).save_new(form, commit=False)
        
        # Заполняем поле department_at_moment из данных сотрудника
        # Предполагается, что у модели employee есть связь с Department
        instance.department_at_moment = instance.employee.department  # Или другой логика
        
        if commit:
            instance.save()
            if form.cleaned_data.get('save_m2m', True):
                form.save_m2m()
        return instance


class AuthorInline(GenericTabularInline):
    ct_field = 'content_type'  # Указываем поля GenericForeignKey
    ct_fk_field = 'object_id'
    
    model = Author
    extra = 1
    
    formset = AuthorInlineFormset

    fields = ("employee",
            #   "department_at_moment", # Сохранять автоматически
              "affiliation",
              "role")


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = ["department_at_moment"]  # Включение автодополнения
