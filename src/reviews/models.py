from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django_jsonform.models.fields import ArrayField

from core.abstraction.abstractModels import (
    BAD_DATE,
    CreatedByMixin,
    GenericReportItemMixin,
    date_for_quartile,
)
from core.fields import Uint1Field, Uint2Field
from core.models import Author


# Основная модель Review
class Review(GenericReportItemMixin, CreatedByMixin, models.Model):
    REVIEW_TYPE_CHOICES = [
        ("scientific", "Научная"),
        ("qualifying", "Квалификационная"),
    ]

    id: models.AutoField = models.AutoField(primary_key=True)
    publication_type: models.CharField = models.CharField(
        max_length=21, choices=REVIEW_TYPE_CHOICES, verbose_name="Вид работы"
    )
    author = GenericRelation(Author)

    year: Uint2Field = Uint2Field(verbose_name="Год публикации работы")
    quartile: Uint1Field = Uint1Field(verbose_name="Квартал")
    date: models.DateField = models.DateField(default=BAD_DATE)
    total_affiliation: models.FloatField = models.FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        default=0,
        # editable=False
    )

    class Meta:
        verbose_name = "Рецензия"
        verbose_name_plural = "Рецензии"
        abstract = True

    def save(self, *args, **kwargs) -> None:
        if self.year and self.quartile:
            self.date = date_for_quartile

        authors = self.author.all()
        authors_count = len(authors)
        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors
        result = self_authors_part * (authors_count / (authors_count))
        self.total_affiliation = result

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Рецензия {self.id} ({self.year})"

    # def delete(self, *args, **kwargs):
    #     authors = self.get_authors()
    #     authors.delete()

    #     return super().delete(*args, **kwargs)


# Модель ScientificWork (связана с Review через OneToOne)
class ScientificWork(Review):
    journal: models.CharField = models.CharField(
        "Журнал", max_length=255, null=True, blank=True
    )

    authors: ArrayField = ArrayField(
        models.CharField(max_length=255),
        blank=True,
        null=True,
        verbose_name="Авторы работы",
    )

    class Meta:
        verbose_name = "Научная работа"
        verbose_name_plural = "Научные работы"

    def __str__(self):
        return f"Научная работа для журнала {self.journal}"


# Модель QualifyingWork (связана с Review через OneToOne)
class QualifyingWork(Review):
    TYPES = {"degree": "Диссертация", "masters": "Магистерская"}
    TYPE_WORK_CHOICES = list(TYPES.items())

    work_author: models.CharField = models.CharField("Автор работы", max_length=255)
    work_name: models.CharField = models.CharField("Название работы", max_length=100)
    work_type: models.CharField = models.CharField(
        "Вид работы", max_length=255, choices=TYPE_WORK_CHOICES
    )

    class Meta:
        verbose_name = "Квалификационная работа"
        verbose_name_plural = "Квалификационные работы"

    def __str__(self):
        return f'Квалификационная работа: "{self.work_name}" от {self.work_author}'


# Модель DissertationCouncil (связана с DegreeWork)
class DissertationCouncil(models.Model):
    id: models.AutoField = models.AutoField(primary_key=True)
    id_council: models.IntegerField = models.IntegerField(
        verbose_name="№ Совета", help_text="Внутренний номер совета", unique=True
    )
    organization: models.CharField = models.CharField(
        max_length=100, verbose_name="Организация"
    )

    class Meta:
        verbose_name = "Диссертационный совет"
        verbose_name_plural = "Диссертационные советы"

    def __str__(self):
        return f"Диссертационный совет {self.id} из {self.organization}"


# Модель DegreeWork (наследуется от QualifyingWork)
class DegreeWork(models.Model):
    DEGREE_CHOICES = [
        ("doctor", "Доктор"),
        ("candidat", "Кандидат"),
    ]

    TYPE_WORK_CHOICES = [
        ("Отзыв на автореферат", "Отзыв на автореферат"),
        ("Оппонирование", "Оппонирование"),
        (
            "Подготовка заключения ведущей организации",
            "Подготовка заключения ведущей организации",
        ),
    ]

    qualifying_work: models.OneToOneField = models.OneToOneField(
        QualifyingWork,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="degree",
    )
    degree: models.CharField = models.CharField(
        "Степень", max_length=100, choices=DEGREE_CHOICES
    )
    type_work: models.CharField = models.CharField(
        "Вид работы", max_length=255, choices=TYPE_WORK_CHOICES
    )
    defence_date: models.DateField = models.DateField("Дата защиты")
    dissertation_council: models.ForeignKey = models.ForeignKey(
        DissertationCouncil,
        verbose_name="Диссертационный совет",
        on_delete=models.SET_NULL,
        null=True,
        related_name="dissertation_council",
    )
    total_affiliation: models.FloatField = models.FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        default=0,
        # editable=False
    )

    @property
    def author(self):
        return self.qualifying_work.author

    def save(self, *args, **kwargs) -> None:
        authors = self.author.all()
        authors_count = len(authors)
        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors
        result = self_authors_part * (authors_count / (authors_count))
        self.total_affiliation = result

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Диссертационная работа"
        verbose_name_plural = "Диссертационные работы"

    def __str__(self):
        return f"Диссертационная работа: {self.degree} - {self.type_work}"


# Модель MastersWork (наследуется от QualifyingWork)
class MastersWork(models.Model):
    qualifying_work: models.OneToOneField = models.OneToOneField(
        QualifyingWork,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="masters",
    )
    university: models.CharField = models.CharField("Университет", max_length=100)
    total_affiliation: models.FloatField = models.FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        default=0,
        # editable=False
    )

    @property
    def author(self):
        return self.qualifying_work.author

    def save(self, *args, **kwargs) -> None:
        authors = self.author.all()
        authors_count = len(authors)
        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors
        result = self_authors_part * (authors_count / (authors_count))
        self.total_affiliation = result

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Магистерская работа"
        verbose_name_plural = "Магистерские работы"

    def __str__(self):
        return (
            f"Магистерская работа из {self.university} от {self.qualifying_work.author}"
        )
