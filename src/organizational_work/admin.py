from django import forms
from django.contrib import admin

from core.abstraction.abstractAdmin import AbstractAdmin, DatesMixin
from core.abstraction.abstractForms import DatesFormMixin
from core.authorAdmin import AuthorOnlyInline

from .models import OrganizationalWork


class OrganizationalWorkForm(DatesFormMixin, forms.ModelForm):
    class Meta:
        model = OrganizationalWork
        exclude = DatesFormMixin.Meta.exclude + ["created_by"]
        widgets = DatesFormMixin.Meta.widgets


@admin.register(OrganizationalWork)
class OrganizationalWorkAdmin(DatesMixin, AbstractAdmin):
    form = OrganizationalWorkForm
    inlines = [AuthorOnlyInline]

    fields = (
        "dates",
        "city",
        "format_event",
        "status",
        "category",
        "work_type",
        "approx_count_participants",
    )

    class Media:
        js = (
            "admin/js/jquery.init.js",
            "js/organizational_work_admin.js",  # JavaScript для динамических ограничений
        )

    # change_form_template = "admin/organizational_work/OrganizationalWork/change_form.html"
    # change_form_template = "admin/hidden_types.html"
    # exclude = ["single_date", "created_by"]
