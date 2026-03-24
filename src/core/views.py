from dal import autocomplete
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.db.models.query import QuerySet
from django.http import JsonResponse
from django.shortcuts import render

from conferences_presentations.models import (
    Conference,
    EducationalScientificPresentation,
    MediaPresentation,
    PopScientificPresentation,
    ScientificPresentation,
)
from expertise.models import Expertise
from field_study.models import FieldStudy
from organizational_work.models import OrganizationalWork
from publications.models import Article, Collection, FieldResearchReport, Monograph
from reviews.models import DegreeWork, MastersWork, ScientificWork
from scientific_guidance.models import ScientificGuidance

from .models import Journal, JournalTypeLevel


class ContentTypeAutocomplete(autocomplete.Select2QuerySetView):
    list_model_names = [
        Expertise._meta.model_name,
        FieldStudy._meta.model_name,
        OrganizationalWork._meta.model_name,
        ScientificWork._meta.model_name,
        ScientificGuidance._meta.model_name,
        DegreeWork._meta.model_name,
        MastersWork._meta.model_name,
        Conference._meta.model_name,
        MediaPresentation._meta.model_name,
        EducationalScientificPresentation._meta.model_name,
        ScientificPresentation._meta.model_name,
        PopScientificPresentation._meta.model_name,
        Article._meta.model_name,
        Monograph._meta.model_name,
        FieldResearchReport._meta.model_name,
        Collection._meta.model_name,
    ]

    def get_queryset(self) -> QuerySet[ContentType, ContentType]:
        # TODO: Сделать ручную фильтрацию по verbose name
        qs = ContentType.objects.filter(model__in=self.list_model_names)

        if self.q:
            qs = qs.filter(Q(model__icontains=self.q) | Q(app_label__icontains=self.q))

        return qs


class AttributeAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        # Получаем ID типа контента из forwarded-параметра
        content_types = self.forwarded.get("content_type", None)
        if not content_types:
            return []

        try:
            content_type = ContentType.objects.filter(id__in=content_types).all()
        except (ContentType.DoesNotExist, ValueError):
            return []

        model_class = content_type.model_class()
        if not model_class:
            return []

        # Собираем имена полей, исключая служебные и отношения
        fields = []
        for field in model_class._meta.get_fields():
            # Пропускаем поля-отношения (ForeignKey, OneToOne, ManyToMany)
            if field.is_relation:
                continue
            # Пропускаем первичный ключ
            if field.primary_key:
                continue
            # Можно добавить другие условия (например, только CharField/TextField)
            # if not isinstance(field, (models.CharField, models.TextField)):
            #     continue
            fields.append(field.name)

        # Фильтрация по введённой строке (self.q)
        if self.q:
            fields = [f for f in fields if self.q.lower() in f.lower()]

        return fields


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
