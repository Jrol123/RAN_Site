from django.db.models.query import QuerySet
from django.http import JsonResponse
from django.shortcuts import render

from dal import autocomplete
from django.db.models import Q
from .models import Journal, JournalTypeLevel


class LevelAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self) -> QuerySet[JournalTypeLevel, JournalTypeLevel]:
        qs = JournalTypeLevel.objects.all()

        journal_type = self.forwarded.get("journal_type", None)
        if journal_type:
            if isinstance(journal_type, (int, str)):
                qs = qs.filter(journal_type_id=int(journal_type))
            elif isinstance(journal_type, list):
                list_jt = []
                for item in journal_type:
                    list_jt.append(int(item))
                qs = qs.filter(journal_type_id__in=list_jt)
        else:
            return JournalTypeLevel.objects.none()

        if self.q:
            qs = qs.filter(Q(name__icontains=self.q))

        return qs


class JournalAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self) -> QuerySet[Journal, Journal]:
        qs = Journal.objects.all()
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs


def journal_details(request, journal_id) -> JsonResponse:
    try:
        journal = Journal.objects.get(pk=journal_id)
        journal_types = journal.get_journal_types()
        # type_id, type_name, level_name = journal.get_primary_type_and_level()
        return JsonResponse(journal_types)
    except Journal.DoesNotExist:
        return JsonResponse(
            {
                "type": "",
                "type_id": "",
                "level_id": "",
                "level": "",
            }
        )
