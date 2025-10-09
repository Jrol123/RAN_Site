from django import forms
from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline
from nested_admin import NestedModelAdmin, NestedStackedInline, NestedTabularInline
from .models import Department, Author, ObjectAuthors


class AuthorInline(admin.TabularInline):
    model = Author
    extra = 1

    fields = ("employee", "department_at_moment", "affiliation", "role")
    

class ObjectAuthorsInline(GenericTabularInline):
    model = ObjectAuthors
    extra = 1
    # Указываем inline для Author внутри ObjectAuthors
    inlines = [AuthorInline]
    # ct_field = 'content_type'
    # ct_fk_field = 'object_id'

# class ObjectAuthorsForm(forms.ModelForm):
#     class Meta:
#         model = ObjectAuthors
#         fields = '__all__'  # Keep all fields 


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    search_fields = ["name"]  # Поля, по которым будет выполняться поиск
    list_display = ["name"]  # Отображаемые поля в списке


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    autocomplete_fields = ["department_at_moment"]  # Включение автодополнения
