from datetime import timedelta

from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.fields import DateRangeField
from django.db import models
from django.db.models import (
    AutoField,
    BooleanField,
    CharField,
    DateField,
    FloatField,
    ForeignKey,
    IntegerField,
    OneToOneField,
    QuerySet,
    TextField,
    F,
)
from django.utils import timezone
from django_jsonform.models.fields import ArrayField  # type:ignore

from core.abstraction.abstractModels import (
    BAD_DATE,
    CreatedByMixin,
    DateMixin,
    GenericReportItemMixin,
    current_year,
    date_for_quartile,
)
from core.fields import Uint1Field, Uint2Field
from core.models import Author, Grant, Journal, JournalType, JournalTypeLevel
from django.db.models import Subquery, OuterRef


class Publication(GenericReportItemMixin, CreatedByMixin, models.Model):
    TYPES = {
        "article": "Статья",
        "monograph": "Монография",
        "collection": "Сборник",
        "field_research_report": "Отчёт о полевом исследовании",
    }
    PUBLICATION_TYPE_CHOICES = list(TYPES.items())

    def _get_authors(self) -> QuerySet[Author, Author]:
        return Author.objects.filter(
            content_type__model="publication", object_id=self.id
        )

    def calculate_total_affiliation(self) -> float:
        """Высчитывание `float` аффиляции

        Returns:
            float: Настоящая аффиляция объекта
        """
        authors = self._get_authors()

        authors_count = len(authors)

        sum_authors = sum(author.int_affiliation for author in authors)
        self_authors_part = authors_count / sum_authors

        result = self_authors_part * (
            authors_count / (authors_count + self.count_foreign_work)
        )

        return result

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)

    total_affiliation: FloatField = FloatField(
        verbose_name="Общая аффиляция",
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
        default=0,
        # editable=False
    )
    foreign_work = ArrayField(
        models.CharField(max_length=255),
        blank=True,
        null=True,
        verbose_name="Участники из других институтов",
        db_comment="Участники не из нашего института (с нулевой аффиляцией)",
    )
    count_foreign_work: IntegerField = IntegerField(
        default=0,
        verbose_name="Количество участников из других институтов",
        # editable=False,
        db_comment="ВЫСЧИТЫВАЕТСЯ АВТОМАТИЧЕСКИ",
    )

    grant: ForeignKey = ForeignKey(
        Grant, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Грант"
    )
    udc: CharField = CharField(
        max_length=100, blank=True, null=True, verbose_name="УДК"
    )
    annotation: TextField = TextField(blank=True, null=True, verbose_name="Аннотация")
    year_publication = Uint2Field(
        verbose_name="Год публикации",
        default=current_year,
        blank=True,
        null=True,
    )
    quarter_publication = Uint1Field(
        verbose_name="Квартал публикации",
        blank=True,
        null=True,
        # validators=[
        #     MinValueValidator(1, message="Квартал не может быть меньше 1"),
        #     MaxValueValidator(4, message="Квартал не может быть больше 4"),
        # ],
    )
    volume_printed_sheets = Uint1Field(
        blank=True, null=True, verbose_name="Количество печатных страниц"
    )
    publication_type: CharField = CharField(
        max_length=21, choices=PUBLICATION_TYPE_CHOICES, verbose_name="Вид публикации"
    )
    date: DateField = DateField(default=BAD_DATE)

    def save(self, *args, **kwargs):
        if self.foreign_work:
            self.count_foreign_work = len(self.foreign_work)  # type: ignore
        else:
            self.count_foreign_work = 0
        if self.year_publication and self.quarter_publication:
            self.date = date_for_quartile(
                self.year_publication, self.quarter_publication
            )
        # self.total_affiliation = self.calculate_total_affiliation()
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
                name="PublicationTypeCheck",
            ),
            models.CheckConstraint(
                name="QuartalCheck",
                check=~models.Q(publication_type__in=["field_research_report"])
                | models.Q(quarter_publication__gte=1)
                & models.Q(quarter_publication__lte=4),
                violation_error_message="Квартал публикации должен быть между 1 и 4",
            ),
            models.CheckConstraint(
                name="YearCheck",
                check=~models.Q(publication_type__in=["field_research_report"])
                | ~models.Q(year_publication=None),
                violation_error_message="Укажите год публикации",
            ),
        ]


class AbstractManager(models.Manager):
    # 60
    def get_queryset(self):
        subq = Author.objects.filter(
            content_type__model=self.model, object_id=OuterRef("publication_id")
        ).values("employee")
        return (
            super()
            .get_queryset()
            .annotate(date=F("publication__date"), author__employee=Subquery(subq))
        )


class Article(models.Model):
    # objects = AbstractManager()
    publication: OneToOneField = OneToOneField(
        Publication,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="article",
    )
    # journal: CharField = CharField(
    #     max_length=255,
    #     verbose_name="Журнал",
    # )
    journal: ForeignKey = ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        verbose_name="Журнал",
    )
    issue_number = Uint1Field(verbose_name="№ выпуска")
    pages = Uint2Field(verbose_name="Страницы")
    doi: CharField = CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="ДОИ",
    )
    journal_types: models.ManyToManyField = models.ManyToManyField(
        "core.JournalType",
        blank=True,
        verbose_name="Типы журнала",
    )
    journal_types_levels: models.ManyToManyField = models.ManyToManyField(
        "core.JournalTypeLevel",
        blank=True,
        verbose_name="Уровни типов журнала",
        help_text="Как квартили у ВАК-а или уровни у белого списка",
        limit_choices_to={"journal_type": models.F("journal_type")},
    )

    @property
    def best_type_level(self) -> None | tuple[JournalType, JournalTypeLevel]:
        """
        Возвращает лучший `JournalType` и `JournalTypeLevel` для текущего объекта,
        учитывая приоритет типа и порядок уровня.

        Если подходящих уровней нет – возвращает None.
        """
        best_id_obj: JournalType | None = self.journal_types.order_by(
            "priority"
        ).first()
        if not best_id_obj:
            print("None!")
            return None

        best_level_obj: JournalTypeLevel = self.journal_types_levels.filter(
            journal_type=best_id_obj
        ).first()

        return best_id_obj, best_level_obj

    @property
    def date(self) -> DateField:
        return self.publication.date

    def save(self, *args, **kwargs):
        journal_types: dict[int, tuple[str, int, str]] = (
            self.journal.get_journal_types()
        )
        list_journal_types = []
        list_journal_types_levels = []
        for type_id, (type_name, level_id, level_name) in journal_types.items():
            jt = JournalType.objects.get(pk=type_id)
            list_journal_types.append(jt)
            jtl = JournalTypeLevel.objects.get(pk=level_id)
            list_journal_types_levels.append(jtl)

        self.journal_types.set(list_journal_types)
        self.journal_types_levels.set(list_journal_types_levels)

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "статья"
        verbose_name_plural = "статьи"

    # class ReadonlyMeta:
    #     readonly = [
    #         "journal_type",
    #         "journal_type_level",
    #     ]


class Monograph(models.Model):
    # objects = AbstractManager()

    publication: OneToOneField = OneToOneField(
        Publication,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="monograph",
    )
    isbn: CharField = CharField(max_length=20, verbose_name="ISBN")
    printing = Uint2Field(blank=True, null=True, verbose_name="Тираж")
    publisher: CharField = CharField(max_length=100, verbose_name="Издатель")
    chapter: TextField = TextField(blank=True, null=True, verbose_name="Раздел")
    has_stamp: BooleanField = BooleanField(
        blank=True, null=True, verbose_name="Наличие грифа"
    )

    @property
    def date(self) -> DateField:
        return self.publication.date


class FieldResearchReport(DateMixin, models.Model):
    # objects = AbstractManager()

    publication: OneToOneField = OneToOneField(
        Publication,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="field_research_report",
    )
    place: CharField = CharField(max_length=20, verbose_name="Место")
    dates = DateRangeField(verbose_name="Даты")
    place_with_report: CharField = CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="Где хранится отчёт",
        help_text="URL / архив",
    )

    @property
    def date(self) -> DateField:
        return self.publication.date

    def save(self, *args, **kwargs):
        if self.dates and self.dates.upper is not None:
            if self.dates.upper_inc:
                self.publication.date = self.dates.upper
            else:
                self.publication.date = self.dates.upper - timedelta(days=1)
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "отчёт о полевом исследовании"
        verbose_name_plural = "отчёты о полевых исследованиях"


class Collection(models.Model):
    # objects = AbstractManager()

    publication: OneToOneField = OneToOneField(
        Publication,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="collection",
    )
    name_object: CharField = CharField(max_length=100, verbose_name="Название доклада")
    # name_conference: CharField = CharField(
    #     max_length=100, verbose_name="Название конференции"
    # )
    # count_pages = Uint2Field(verbose_name="Количество страниц в сборнике")
    count_pages = Uint2Field(verbose_name="Страницы доклада в сборнике")

    class Meta:
        verbose_name = "сборник"
        verbose_name_plural = "сборники"

    @property
    def date(self) -> DateField:
        return self.publication.date
