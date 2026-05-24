from django.contrib import admin

from core.abstraction.abstractAdmin import AbstractAdmin
from core.authorAdmin import AuthorOnlyInline

from .models import Expertise


@admin.register(Expertise)
class ExpertiseAdmin(AbstractAdmin):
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

    fields = [
        "work_name",
        "material_type",
        "year",
        "quarter",
        "client_type",
        "is_commercial_base",
    ]
