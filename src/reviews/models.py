from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.contenttypes.models import ContentType
# from django.contrib.postgres.fields import ArrayField
from django.db import models
from django_jsonform.models.fields import ArrayField

from core.abstraction.abstractModels import CreatedByMixin
from core.fields import Uint1Field, Uint2Field
from core.models import Author


# Основная модель Review
class Review(CreatedByMixin, models.Model):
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

    class Meta:
        verbose_name = "Рецензия"
        verbose_name_plural = "Рецензии"

    def __str__(self):
        return f"Рецензия {self.id} ({self.year})"

    def _get_work_content_type(self):
        if self.publication_type == "scientific":
            content_type = ContentType.objects.get_for_model(ScientificWork)
        elif self.publication_type == "qualifying":
            content_type = ContentType.objects.get_for_model(QualifyingWork)
        return content_type, self.id

    def get_authors(self):
        """`AuthorObject`ы привязанные к `Review`"""
        content_type, work_id = self._get_work_content_type()
        return Author.objects.filter(content_type=content_type, object_id=work_id)

    # def delete(self, *args, **kwargs):
    #     authors = self.get_authors()
    #     authors.delete()

    #     return super().delete(*args, **kwargs)


# Модель ScientificWork (связана с Review через OneToOne)
class ScientificWork(CreatedByMixin, models.Model):
    publication: models.OneToOneField = models.OneToOneField(
        Review,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="scientific_work",
    )
    journal: models.CharField = models.CharField(
        "Журнал", max_length=255, null=True, blank=True
    )
    author = GenericRelation(Author)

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
class QualifyingWork(CreatedByMixin, models.Model):
    publication: models.OneToOneField = models.OneToOneField(
        Review,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="qualifying_work",
    )
    author = GenericRelation(Author)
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
        related_name="degree_work",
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
        related_name="masters_work",
    )
    university: models.CharField = models.CharField("Университет", max_length=100)

    class Meta:
        verbose_name = "Магистерская работа"
        verbose_name_plural = "Магистерские работы"

    def __str__(self):
        return (
            f"Магистерская работа из {self.university} от {self.qualifying_work.author}"
        )
