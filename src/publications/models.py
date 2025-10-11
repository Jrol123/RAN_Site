import datetime
from django.utils import timezone

from django.contrib.postgres.fields import ArrayField, DateRangeField
from django.db import models

from core.fields import Uint1Field, Uint2Field
from core.models import Grant


class Publication(models.Model):
    PUBLICATION_TYPE_CHOICES = [
        ("article", "Статья"),
        ("monograph", "Монография"),
        ("collection", "Сборник"),
        ("field_research_report", "Отчёт о полевом исследовании"),
    ]

    id = models.AutoField(primary_key=True)
    # authors = models.ForeignKey(
    #     ObjectAuthors,
    #     on_delete=models.CASCADE,
    #     related_name="publications",
    #     verbose_name="Авторы",
    # )
    grant = models.ForeignKey(
        Grant, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Грант"
    )
    int_total_affiliation = Uint2Field(
        verbose_name="Общая целочисленная аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
    )
    foreign_work = ArrayField(
        models.CharField(max_length=255),
        blank=True,
        null=True,
        db_comment="Участники не из нашего института (с нулевой аффиляцией)",
    )
    count_foreign_work = models.IntegerField(
        default=0, db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ"
    )
    udc = models.CharField(max_length=100, blank=True, null=True, verbose_name="УДК")
    annotation = models.TextField(blank=True, null=True, verbose_name="Аннотация")
    year_publication = Uint2Field(
        verbose_name="Год публикации", default=timezone.now().year
    )
    quarter_publication = Uint1Field(verbose_name="Квартал публикации") #! TODO: Сделать проверку, что квартал находится от 1 до 4
    volume_printed_sheets = Uint1Field(
        blank=True, null=True, verbose_name="Количество печатных страниц"
    )
    publication_type = models.CharField(
        max_length=21, choices=PUBLICATION_TYPE_CHOICES, verbose_name="Вид публикации"
    )

    # def get_specific_publication(self):
    #     """Возвращает конкретный объект публикации (статью, монографию и т.д.)"""
    #     try:
    #         if self.publication_type == "article":
    #             return self.article
    #         elif self.publication_type == "monograph":
    #             return self.monograph
    #         elif self.publication_type == "collection":
    #             return self.collection
    #         elif self.publication_type == "field_research_report":
    #             return self.field_research_report
    #     except (Article.DoesNotExist, Monograph.DoesNotExist, Collection.DoesNotExist):
    #         return None
    #     return None

    class Meta:
        verbose_name = "публикация"
        verbose_name_plural = "публикации"
        constraints = [
            models.CheckConstraint(
                check=models.Q(
                    publication_type__in=[
                        "article",
                        "monograph",
                        "collection",
                        "field_research_report",
                    ]
                ),
                name="cns_publications",
            ),
        ]


class Article(models.Model):
    TYPE_JOURNAL_CHOICES = [
        ("ВАК", "ВАК"),
        ("РИНЦ", "РИНЦ"),
        ("Белый список", "Белый список"),
        ("Другое", "Другое"),
    ]
    publication = models.OneToOneField(
        Publication, on_delete=models.CASCADE, primary_key=True
    )
    journal_name = models.CharField(max_length=255, verbose_name="Журнал")
    issue_number = Uint1Field(verbose_name="№ выпуска")
    pages = Uint2Field(verbose_name="Страницы")
    doi = models.CharField(max_length=100, blank=True, null=True, verbose_name="ДОИ")
    type_journal = models.CharField(
        max_length=20,
        choices=TYPE_JOURNAL_CHOICES,
        blank=True,
        null=True,
        verbose_name="Вид журнала",
    )


class Monograph(models.Model):
    publication = models.OneToOneField(
        Publication, on_delete=models.CASCADE, primary_key=True
    )
    isbn = models.CharField(max_length=20)
    printing = Uint2Field(blank=True, null=True)
    publisher = models.CharField(max_length=100)
    authors_monographs_id = models.IntegerField()
    chapter = models.TextField(blank=True, null=True)
    has_stamp = models.BooleanField(blank=True, null=True)


class FieldResearchReport(models.Model):
    publication = models.OneToOneField(
        Publication, on_delete=models.CASCADE, primary_key=True
    )
    place = models.CharField(max_length=20)
    dates = DateRangeField()
    place_with_report = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        verbose_name = "отчёт о полевом исследовании"
        verbose_name = "отчёты о полевых исследованиях"


class Collection(models.Model):
    publication = models.OneToOneField(
        Publication, on_delete=models.CASCADE, primary_key=True
    )
    name_object = models.CharField(max_length=100)
    name_conference = models.CharField(max_length=100)

    class Meta:
        verbose_name = "сборник"
        verbose_name_plural = "сборники"
