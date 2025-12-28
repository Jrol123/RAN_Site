from django.contrib import admin
from .models import Expertise
from core.authorAdmin import AuthorOnlyInline


@admin.register(Expertise)
class ExpertiseAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "material_type",
        "work_name",
        # ""
    )
    list_filter = (
        "material_type",
        # "work_name",
        # ""
    )
    search_fields = (
        # "material_type",
        "work_name",
    )
    inlines = [AuthorOnlyInline]
