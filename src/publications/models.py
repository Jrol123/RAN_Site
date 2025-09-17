from django.db import models
from django.contrib.postgres.fields import ArrayField, DateRangeField
from core.fields import Uint1Field, Uint2Field
from core.models import ObjectAuthors, Grant


class Publication(models.Model):
    PUBLICATION_TYPE_CHOICES = [
        ("article", "Статья"),
        ("monograph", "Монография"),
        ("collection", "Сборник"),
        ("field_research_report", "Отчёт о полевом исследовании"),
    ]

    id = models.AutoField(primary_key=True)
    authors = models.ForeignKey(
        ObjectAuthors, on_delete=models.CASCADE, related_name="publications", verbose_name="Авторы"
    )
    grant = models.ForeignKey(Grant, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Грант")
    total_affiliation = Uint2Field(db_comment="1 / real_affiliation") # Записывается как 1 / real_affiliation
    foreign_work = ArrayField(models.CharField(max_length=255), blank=True, null=True)
    count_foreign_work = models.IntegerField(default=0)
    udc = models.CharField(max_length=100, blank=True, null=True)
    annotation = models.TextField(blank=True, null=True)
    year_publication = Uint2Field()
    quarter_publication = Uint1Field()
    volume_printed_sheets = Uint1Field(blank=True, null=True)
    publication_type = models.CharField(max_length=21, choices=PUBLICATION_TYPE_CHOICES)
    
    def get_specific_publication(self):
        """Возвращает конкретный объект публикации (статью, монографию и т.д.)"""
        try:
            if self.publication_type == 'article':
                return self.article
            elif self.publication_type == 'monograph':
                return self.monograph
            elif self.publication_type == 'collection':
                return self.collection
        except (Article.DoesNotExist, Monograph.DoesNotExist, Collection.DoesNotExist):
            return None
        return None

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
                        "research_report",
                    ]
                ),
                name="cns_publications",
            ),
        ]


class Article(models.Model):
    publication = models.OneToOneField(
        Publication, on_delete=models.CASCADE, primary_key=True
    )
    journal_name = models.CharField(max_length=255)
    issue_number = Uint1Field()
    pages = Uint2Field()
    doi = models.CharField(max_length=100, blank=True, null=True)
    type_journal = models.CharField(max_length=20, blank=True, null=True)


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


class Collection(models.Model):
    publication = models.OneToOneField(
        Publication, on_delete=models.CASCADE, primary_key=True
    )
    name_object = models.CharField(max_length=100)
    name_conference = models.CharField(max_length=100)
    
    class Meta:
        verbose_name = "сборник"
        verbose_name_plural = "сборники"
