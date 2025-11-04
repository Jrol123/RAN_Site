from django.contrib.postgres.fields import DateRangeField
from django.db import models

from core.fields import Uint1Field, Uint2Field
from core.models import Author


class ConferencePresentation(models.Model):
    def calculate_total_affiliation(self) -> float:
        authors = Author.objects.filter(
            content_type__model="publication", object_id=self.id
        )

        authors_count = len(authors)

        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors

        result = self_authors_part * (
            authors_count / (authors_count + self.count_foreign_work)
        )

        return result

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
        ("oral", "Oral"),
        ("conference", "Conference"),
    ]

    id = models.AutoField(primary_key=True)
    conference_name = models.CharField(max_length=255, verbose_name="Название")
    place = models.CharField(max_length=255, verbose_name="Место проведения")
    dates = DateRangeField(verbose_name="Даты проведения")
    format_event = models.CharField(
        max_length=20, choices=FORMAT_EVENT_CHOICES, verbose_name="Формат проведения"
    )
    format_participation = models.CharField(
        max_length=20,
        choices=FORMAT_PARTICIPATION_CHOICES,
        verbose_name="Формат участия",
    )
    publication_type = models.CharField(
        max_length=20,
        choices=PUBLICATION_TYPE_CHOICES,
        verbose_name="Формат публикации",
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        blank=True,
        null=True,
        verbose_name="Статус",
    )
    approx_count_participants = Uint2Field(
        blank=True, null=True, verbose_name="Приблизительное количество участников"
    )
    url = models.URLField(max_length=255, blank=True, null=True)

    class Meta:
        # db_table = 'schema_public.conference_presentations'
        verbose_name = "Конференция / Выступление"
        verbose_name_plural = "Конференции / Выступления"
        constraints = [
            models.CheckConstraint(
                check=models.Q(
                    status__in=["Международная", "Всероссийская", "Региональная"]
                ),
                name="cns_conference_presentations",
            ),
            models.CheckConstraint(
                check=models.Q(format_event__in=["Очный", "Онлайн"]),
                name="cns_conference_presentations_0",
            ),
            models.CheckConstraint(
                check=models.Q(
                    format_participation__in=["Очный", "Онлайн", "Стендовый"]
                ),
                name="cns_conference_presentations_1",
            ),
            models.CheckConstraint(
                check=models.Q(publication_type__in=["oral", "conference"]),
                name="cns_conference_presentations_2",
            ),
        ]


class Conference(models.Model):
    conference_id = models.OneToOneField(
        ConferencePresentation,
        on_delete=models.CASCADE,
        related_name="conference",
        primary_key=True,
    )

    class Meta:
        verbose_name = "Конференция"
        verbose_name_plural = "Конференции"


class Presentation(models.Model):
    conference_id = models.OneToOneField(
        ConferencePresentation,
        on_delete=models.CASCADE,
        related_name="presentation",
        primary_key=True,
    )

    class Meta:
        verbose_name = "Выступление"
        verbose_name_plural = "Выступления"


class MediaPresentation(models.Model):
    presentation_id = models.OneToOneField(
        Presentation,
        on_delete=models.CASCADE,
        related_name="media_presentation",
        primary_key=True,
    )
    name_media = models.CharField(max_length=100)
    type_media = models.CharField(max_length=255)

    class Meta:
        verbose_name = "Выступление в медиа"
        verbose_name_plural = "Выступления в медиа"


class EducationalScientificPresentation(models.Model):
    presentation_id = models.OneToOneField(
        Presentation,
        on_delete=models.CASCADE,
        related_name="educational_scientific_presentation",
        primary_key=True,
    )
    school = models.CharField(max_length=255)
    auditory = models.CharField(max_length=255)

    class Meta:
        verbose_name = "Выступление в школе"
        verbose_name_plural = "Выступления в школах"


class ScientificPresentation(models.Model):
    presentation_id = models.OneToOneField(
        Presentation,
        on_delete=models.CASCADE,
        related_name="scientific_presentation",
        primary_key=True,
    )

    class Meta:
        verbose_name = "Научное выступление"
        verbose_name_plural = "Научные выступления"


class PopScientific(models.Model):
    presentation_id = models.OneToOneField(
        Presentation,
        on_delete=models.CASCADE,
        related_name="pop_scientific_presentation",
        primary_key=True,
    )
    organizer = models.CharField(max_length=255)
    auditory = models.CharField(max_length=255)

    class Meta:
        verbose_name = "Научно-популярное выступление"
        verbose_name_plural = "Научно-популярные выступления"
