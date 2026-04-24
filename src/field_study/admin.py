from django import forms
from django.contrib import admin
from django.contrib.admin.widgets import AdminDateWidget
from django.contrib.postgres.forms import RangeWidget
from psycopg2.extras import DateRange

from core.abstraction.abstractForms import DatesFormMixin
from core.abstraction.abstractInlines import DatesInlineMixin, RLSInlineMixin
from core.authorAdmin import AuthorOnlyInline, AuthorWithoutAffiliationInline
from core.abstraction.abstractAdmin import AbstractAdmin

from .models import FieldResearchReport, FieldStudy

class FieldResearchReportForm(DatesFormMixin, forms.ModelForm):

    class Meta:
        model = FieldResearchReport
        exclude = DatesFormMixin.Meta.exclude
        widgets = DatesFormMixin.Meta.widgets


@admin.register(FieldResearchReport)
class FieldResearchReportInline(AbstractAdmin):
    model = FieldResearchReport
    form = FieldResearchReportForm
    
    inlines = [AuthorOnlyInline]

    fields = ["dates", "place", "place_with_report"]

class FieldStudyForm(RLSInlineMixin, forms.ModelForm):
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
