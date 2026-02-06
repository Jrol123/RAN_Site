from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.fields import DateRangeField
from django.db.models import Model, OneToOneField, AutoField, CharField, DateField, F
from django.db import models
from polymorphic.models import PolymorphicModel
from polymorphic.managers import PolymorphicManager
from psycopg2.extras import DateRange
from django.utils.functional import cached_property

from core.abstraction.abstractModels import CreatedByMixin
from core.fields import Uint1Field, Uint2Field
from core.models import Author


class ConferencePresentation(CreatedByMixin, Model):
    # def calculate_total_affiliation(self) -> float:
    #     authors = Author.objects.filter(
    #         content_type__model="publication", object_id=self.id
    #     )

    #     authors_count = len(authors)

    #     sum_authors = sum(author.int_affiliation for author in authors)
    #     self_authors_part = authors_count / sum_authors

    #     result = self_authors_part * (
    #         authors_count / (authors_count + self.count_foreign_work)
    #     )

    #     return result

    STATUS_CHOICES = [
        ("Международная", "Международная"),
        ("Всероссийская", "Всероссийская"),
        ("Региональная", "Региональная"),
    ]

    FORMAT_EVENT_CHOICES = [
        ("Очный", "Очный"),
        ("Онлайн", "Онлайн"),
    ]

    FORMAT_PARTICIPATION_CHOICES = [
        ("Очный", "Очный"),
        ("Онлайн", "Онлайн"),
        ("Стендовый", "Стендовый"),
    ]

    PUBLICATION_TYPE_CHOICES = [
        ("oral", "Презентация"),
        ("conference", "Конференция"),
    ]

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)
    conference_name: CharField = CharField(max_length=255, verbose_name="Название")
    place: CharField = CharField(max_length=255, verbose_name="Место проведения")
    dates: DateRangeField = DateRangeField(verbose_name="Даты проведения")
    single_date: DateField = DateField(null=True, blank=True)
    format_event: CharField = CharField(
        max_length=20, choices=FORMAT_EVENT_CHOICES, verbose_name="Формат проведения"
    )
    format_participation: CharField = CharField(
        max_length=20,
        choices=FORMAT_PARTICIPATION_CHOICES,
        verbose_name="Формат участия",
    )
    publication_type: CharField = CharField(
        max_length=20,
        choices=PUBLICATION_TYPE_CHOICES,
        verbose_name="Формат публикации",
    )
    status: CharField = CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        blank=True,
        null=True,
        verbose_name="Статус",
    )
    approx_count_participants = Uint2Field(
        blank=True, null=True, verbose_name="Приблизительное количество участников"
    )
    url: models.URLField = models.URLField(
        max_length=255, blank=True, null=True, verbose_name="Ссылка на мероприятие"
    )

    def save(self, *args, **kwargs):
        if self.dates and self.dates.lower and self.dates.upper:
            if self.dates.lower == self.dates.upper:
                self.single_date = self.dates.lower
                # self.dates = DateRange(self.dates.lower, self.dates.upper, bounds='[]')

        super().save(*args, **kwargs)

    class Meta:
        # db_table = 'schema_public.conference_presentations'
        verbose_name = "Конференция / Выступление"
        verbose_name_plural = "Конференции / Выступления"
        constraints = [
            models.CheckConstraint(
                check=Q(
                    status__in=["Международная", "Всероссийская", "Региональная"]
                ),
                name="cns_conference_presentations",
            ),
            models.CheckConstraint(
                check=Q(format_event__in=["Очный", "Онлайн"]),
                name="cns_conference_presentations_0",
            ),
            models.CheckConstraint(
                check=Q(
                    format_participation__in=["Очный", "Онлайн", "Стендовый"]
                ),
                name="cns_conference_presentations_1",
            ),
            models.CheckConstraint(
                check=Q(publication_type__in=["oral", "conference"]),
                name="cns_conference_presentations_2",
            ),
        ]
        rls_policies = [
            ModelPolicy('access_policy', filters=Q(format_event="Очный"))
        ]


class Conference(Model):
    conference: OneToOneField = OneToOneField(
        ConferencePresentation,
        on_delete=models.CASCADE,
        related_name="conference",
        primary_key=True,
    )

    class Meta:
        verbose_name = "Конференция"
        verbose_name_plural = "Конференции"


class Presentation(PolymorphicModel):
    conferencePresentation: OneToOneField = OneToOneField(
        ConferencePresentation,
        on_delete=models.CASCADE,
        related_name="ConferencePresentation",
        primary_key=True,
    )
    PRESENTATION_CHOICES = [
        ("media", "Медиа"),
        ("school", "Образовательное"),
        ("scientific", "Научное"),
        ("popscientific", "Научно-популярное"),
    ]
    # presentation_type: CharField = CharField(max_length=50, choices=PRESENTATION_CHOICES, verbose_name="Вид выступления")

    class Meta:
        verbose_name = "Выступление"
        verbose_name_plural = "Выступления"


# Presentation.objects.annotate(author=F("conferencePresentation__author"))


class MediaPresentation(Presentation):
    name_media: CharField = CharField(
        max_length=100, verbose_name="Название программы / передачи"
    )
    type_media: CharField = CharField(
        max_length=255, verbose_name="Вид медиа", help_text="Радио, ТВ и т.д."
    )

    @property
    def author(self):
        return super().conferencePresentation.author

    class Meta:
        verbose_name = "Выступление в медиа"
        verbose_name_plural = "Выступления в медиа"


class EducationalScientificPresentation(Presentation):
    school: CharField = CharField(max_length=255, verbose_name="Школ")
    auditory: CharField = CharField(
        max_length=255,
        verbose_name="Вид аудитории",
        help_text="Школьники, Родители, Учителя и т.д.",
    )

    @property
    def author(self):
        return super().conferencePresentation.author

    class Meta:
        verbose_name = "Выступление в школе"
        verbose_name_plural = "Выступления в школах"


class ScientificPresentation(Presentation):
    @property
    def author(self):
        return super().conferencePresentation.author

    class Meta:
        verbose_name = "Научное выступление"
        verbose_name_plural = "Научные выступления"


class PopScientificPresentation(Presentation):
    organizer: CharField = CharField(max_length=255)
    auditory: CharField = CharField(max_length=255)

    class Meta:
        verbose_name = "Научно-популярное выступление"
        verbose_name_plural = "Научно-популярные выступления"
