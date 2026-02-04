from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from psycopg2.extras import DateRange

from core.abstraction.abstractAdmin import AbstractAdmin
from core.authorAdmin import AuthorOnlyInline

from .models import OrganizationalWork


class OrganizationalWorkForm(forms.ModelForm):
    class Meta:
        model = OrganizationalWork
        exclude = ["single_date", "created_by"]
        widgets = {
            "dates": RangeWidget(AdminDateWidget()),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance:
            if not self.instance.dates:
                self.initial["dates"] = DateRange(
                    self.instance.single_date, self.instance.single_date
                )


@admin.register(OrganizationalWork)
class OrganizationalWorkAdmin(AbstractAdmin):
    form = OrganizationalWorkForm
    inlines = [AuthorOnlyInline]
    
    fields = ("dates", "city", "format_event", "status", "category", "work_type", "approx_count_participants")

    class Media:        
        js = (
            "admin/js/jquery.init.js",
            "js/organizational_work_admin.js",  # JavaScript для динамических ограничений
        )
        
    # change_form_template = "admin/organizational_work/OrganizationalWork/change_form.html"
    # change_form_template = "admin/hidden_types.html"
    # exclude = ["single_date", "created_by"]
