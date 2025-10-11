from django_jsonform.models.fields import ArrayField
from django.utils import timezone

from django.contrib.postgres.fields import DateRangeField
from django.db import models

from core.fields import Uint1Field, Uint2Field
from core.models import Grant, Author


class Publication(models.Model):
    PUBLICATION_TYPE_CHOICES = [
        ("article", "Статья"),
        ("monograph", "Монография"),
        ("collection", "Сборник"),
        ("field_research_report", "Отчёт о полевом исследовании"),
    ]

    def calculate_total_affiliation(self) -> float:
        authors = Author.objects.filter(
            content_type__model="publication", object_id=self.id
        )

        authors_count = len(authors)

        # Суммируем обратные значения аффилиаций авторов
        authors_sum = sum(1 / author.int_affiliation for author in authors)

        # Вычитаем количество иностранных работников (проверяем на None)
        foreign_count = len(self.foreign_work) if self.foreign_work else 0
        
        result = authors_sum * (authors_count / (authors_count + foreign_count))
        
        print(authors_count, authors_sum, foreign_count, result)

        return result

    id = models.AutoField(primary_key=True)

    total_affiliation = models.FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        # editable=False
    )
    foreign_work = ArrayField(
        models.CharField(max_length=255),
        blank=True,
        null=True,
        db_comment="Участники не из нашего института (с нулевой аффиляцией)",
    )
    count_foreign_work = models.IntegerField(
        default=0,
        # editable=False,
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
    )

    grant = models.ForeignKey(
        Grant, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Грант"
    )
    udc = models.CharField(max_length=100, blank=True, null=True, verbose_name="УДК")
    annotation = models.TextField(blank=True, null=True, verbose_name="Аннотация")
    year_publication = Uint2Field(
        verbose_name="Год публикации", default=timezone.now().year
    )
    quarter_publication = Uint1Field(
        verbose_name="Квартал публикации",
        # validators=[
        #     MinValueValidator(1, message="Квартал не может быть меньше 1"),
        #     MaxValueValidator(4, message="Квартал не может быть больше 4"),
        # ],
    )
    volume_printed_sheets = Uint1Field(
        blank=True, null=True, verbose_name="Количество печатных страниц"
    )
    publication_type = models.CharField(
        max_length=21, choices=PUBLICATION_TYPE_CHOICES, verbose_name="Вид публикации"
    )

    def save(self, *args, **kwargs):
        self.total_affiliation = self.calculate_total_affiliation()
        if self.foreign_work:
            self.count_foreign_work = len(self.foreign_work)
        else:
            self.count_foreign_work = 0
        super().save(*args, **kwargs)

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
            models.CheckConstraint(
                check=models.Q(quarter_publication__gte=1)
                & models.Q(quarter_publication__lte=4),
                name="Квартал публикации должен быть между 1 и 4",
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
