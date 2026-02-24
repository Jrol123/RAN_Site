from django.shortcuts import render

from dal import autocomplete
from django.db.models import Q
from .models import JournalTypeLevel

class LevelAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # 1. Базовый queryset
        qs = JournalTypeLevel.objects.all()

        # 2. Фильтрация по переданному journal_type (это и есть forward)
        journal_type = self.forwarded.get('journal_type', None)
        if journal_type:
            qs = qs.filter(journal_type_id=journal_type)
        else:
            # Если тип не выбран, не показываем ничего или можно показать все
            return JournalTypeLevel.objects.none()

        # 3. Фильтрация по поисковому запросу пользователя (self.q)
        if self.q:
            qs = qs.filter(Q(name__icontains=self.q))

        return qs
