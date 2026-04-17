from datetime import timedelta
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.fields import DateRangeField
from django.db.models import FloatField, Model, OneToOneField, AutoField, CharField, DateField, Q
from django.db import models
from polymorphic.models import PolymorphicModel

from core.abstraction.abstractModels import (
    BAD_DATE,
    CreatedByMixin,
    DateMixin,
    GenericReportItemMixin,
)
from core.fields import Uint1Field, Uint2Field
from core.models import Author


class ConferencePresentation(GenericReportItemMixin, DateMixin, CreatedByMixin, Model):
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

    TYPES = {"oral": "Презентация", "conference": "Конференция"}
    FULL_TYPES = ["oral", "conference", "mediapresentation", "educationalscientificpresentation", "scientificpresentation", "popscientificpresentation"]

    PUBLICATION_TYPE_CHOICES = list(TYPES.items())

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)
    conference_name: CharField = CharField(max_length=255, verbose_name="Название")
    place: CharField = CharField(max_length=255, verbose_name="Место проведения")
    dates: DateRangeField = DateRangeField(verbose_name="Даты проведения")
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
    date: DateField = DateField(default=BAD_DATE)
    
    total_affiliation: FloatField = FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        default=0,
        # editable=False
    )

    def save(self, *args, **kwargs):
        if self.dates and self.dates.upper is not None:
            self.date = self.dates.upper
        
        super().save(*args, **kwargs)

    class Meta:
        # db_table = 'schema_public.conference_presentations'
        verbose_name = "Конференция / Выступление"
        verbose_name_plural = "Конференции / Выступления"
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=["Международная", "Всероссийская", "Региональная"]),
                name="cns_conference_presentations",
            ),
            models.CheckConstraint(
                condition=Q(format_event__in=["Очный", "Онлайн"]),
                name="cns_conference_presentations_0",
            ),
            models.CheckConstraint(
                condition=Q(format_participation__in=["Очный", "Онлайн", "Стендовый"]),
                name="cns_conference_presentations_1",
            ),
            models.CheckConstraint(
                condition=Q(publication_type__in=["oral", "conference"]),
                name="cns_conference_presentations_2",
            ),
        ]


class Conference(Model):
    publication: OneToOneField = OneToOneField(
        ConferencePresentation,
        on_delete=models.CASCADE,
        related_name="conference",
        primary_key=True,
    )
    
    @property
    def total_affiliation(self):
        return self.publication.total_affiliation
    
    @property
    def author(self):
        return self.publication.author
    
    def save(self, *args, **kwargs):
        authors = self.author.all()
        authors_count = len(authors)
        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors
        result = self_authors_part * (
            authors_count / (authors_count)
        )
        self.publication.total_affiliation = result
        
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Конференция"
        verbose_name_plural = "Конференции"


class Presentation(PolymorphicModel):
    publication: OneToOneField = OneToOneField(
        ConferencePresentation,
        on_delete=models.CASCADE,
        related_name="oral",
        primary_key=True,
    )

    @property
    def date(self):
        return self.publication.date

    @property
    def author(self):
        return self.publication.author
    
    def save(self, *args, **kwargs):
        authors = self.author.all()
        authors_count = len(authors)
        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors
        result = self_authors_part * (
            authors_count / (authors_count)
        )
        self.publication.total_affiliation = result
        
        super().save(*args, **kwargs)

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

    def __str__(self) -> str:
        return f"Образовательное выступление на {self.name_media} ({self.type_media})"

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

    def __str__(self) -> str:
        return f"Образовательное выступление в {self.school} для {self.auditory}"

    class Meta:
        verbose_name = "Выступление в школе"
        verbose_name_plural = "Выступления в школах"


class ScientificPresentation(Presentation):
    def __str__(self) -> str:
        return f"Научное выступление в {self.publication.conference}"

    class Meta:
        verbose_name = "Научное выступление"
        verbose_name_plural = "Научные выступления"


class PopScientificPresentation(Presentation):
    organizer: CharField = CharField(max_length=255)
    auditory: CharField = CharField(max_length=255)

    def __str__(self) -> str:
        return f"Научно-популярное выступление на {self.publication.conference} от {self.organizer} для {self.auditory}"

    class Meta:
        verbose_name = "Научно-популярное выступление"
        verbose_name_plural = "Научно-популярные выступления"
