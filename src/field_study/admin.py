from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from psycopg2.extras import DateRange

from core.authorAdmin import AuthorWithoutAffiliationInline
from core.abstraction.abstractAdmin import AbstractAdmin

from .models import FieldStudy


class FieldStudyForm(forms.ModelForm):
    # dates = DateRangeField(widget=RangeWidget(AdminDateWidget()))

    class Meta:
        model = FieldStudy
        exclude = ["created_by", "single_date"]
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
                
                
@admin.register(FieldStudy)
class FieldStudyAdmin(AbstractAdmin):
    form = FieldStudyForm
    
    inlines = [AuthorWithoutAffiliationInline]
    
    fields = ["goal", "region", "dates", "financing_type", "grant"]
