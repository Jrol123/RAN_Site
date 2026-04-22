from datetime import timedelta
from math import ceil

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
    PositiveIntegerField,
    QuerySet,
    TextField,
    F,
)
from django.utils.html import format_html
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
from core.models import (
    Author,
    Grant,
    Journal,
    JournalType,
    JournalTypeAssignment,
    JournalTypeLevel,
)
from django.db.models import Subquery, OuterRef


class Publication(GenericReportItemMixin, CreatedByMixin, models.Model):
    TYPES = {
        "article": "Статья",
        "monograph": "Монография",
        "collection": "Сборник",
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
    count_foreign_work: PositiveIntegerField = PositiveIntegerField(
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
    year_publication: PositiveIntegerField = PositiveIntegerField(
        verbose_name="Год публикации",
        default=current_year,
        blank=True,
        null=True,
    )
    quarter_publication: PositiveIntegerField = PositiveIntegerField(
        verbose_name="Квартал публикации",
        blank=True,
        null=True,
        # validators=[
        #     MinValueValidator(1, message="Квартал не может быть меньше 1"),
        #     MaxValueValidator(4, message="Квартал не может быть больше 4"),
        # ],
    )
    volume_printed_sheets: PositiveIntegerField = PositiveIntegerField(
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
        verbose_name = "Публикация"
        verbose_name_plural = "Публикации"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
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
                name="QuartileCheck",
                condition=models.Q(publication_type__in=["field_research_report"])
                | (
                    ~models.Q(quarter_publication=None)
                    & models.Q(quarter_publication__gte=1)
                    & models.Q(quarter_publication__lte=4)
                ),
                violation_error_message="Квартал публикации должен быть между 1 и 4",
            ),
            models.CheckConstraint(
                name="YearCheck",
                condition=models.Q(publication_type__in=["field_research_report"])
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
        verbose_name="Базы журнала",
    )
    journal_types_levels: models.ManyToManyField = models.ManyToManyField(
        "core.JournalTypeLevel",
        blank=True,
        verbose_name="Квартили баз журнала",
    )
    
    def __str__(self) -> str:
        return f"Статья в {self.journal} за {ceil(int(self.date.month) / 4) + 1} квартал {self.date.year} года"
    
    @property
    def author(self):
        return self.publication.author

    # def formatted_journal_types(self):
    #     ajt = self.journal_types.all()
    #     return format_html('<span id="id_journal_type">{}</span>', ', '.join([jt.name for jt in ajt]))

    # formatted_journal_types.short_description = "Типы журнала"

    # def formatted_journal_types_levels(self):
    #     ajtl = self.journal_types_levels.all()
    #     return format_html('<span id="id_journal_type_level">{}</span>', ', '.join([jtl.name for jtl in ajtl]))

    # formatted_journal_types_levels.short_description = "Уровни типов журнала"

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
            # print("None!")
            return None

        best_level_obj: JournalTypeLevel = self.journal_types_levels.filter(
            journal_type=best_id_obj
        ).first()

        return best_id_obj, best_level_obj

    @property
    def count_foreign_work(self):
        return self.publication.count_foreign_work
    
    @property
    def date(self) -> DateField:
        return self.publication.date
    
    @property
    def total_affiliation(self):
        return self.publication.total_affiliation

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_journal_id = None
        if not is_new:
            old_journal_id = (
                Article.objects.filter(pk=self.pk)
                .values_list("journal__pk", flat=True)
                .first()
            )

        if not (self.journal and (is_new or old_journal_id != self.journal.pk)):
            return

        JTA = JournalTypeAssignment.objects.filter(journal=self.journal).values_list(
            "journal_type", "level"
        )

        journal_types_ids = [jt[0] for jt in JTA]
        journal_types_levels_ids = [jt[1] for jt in JTA]

        # journal_types_objs = JournalType.objects.filter(pk__in=journal_types_ids)
        # journal_types_levels_objs = JournalTypeLevel.objects.filter(pk__in=journal_types_levels_ids)

        self.journal_types.set(journal_types_ids)
        self.journal_types_levels.set(journal_types_levels_ids)

        # print(
        #     self.journal_types.all(),
        #     journal_types_ids,
        #     "------",
        #     self.journal_types_levels.all(),
        #     journal_types_levels_ids,
        #     sep="\n",
        # )

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Статья"
        verbose_name_plural = "Статьи"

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
    is_scientific: BooleanField = BooleanField(
        verbose_name="Является научной монографией"
    )
    has_stamp: BooleanField = BooleanField(
        verbose_name="Имеет гриф Вашего института"
    )
    
    @property
    def count_foreign_work(self):
        return self.publication.count_foreign_work
    
    @property
    def author(self):
        return self.publication.author
    
    @property
    def total_affiliation(self):
        return self.publication.total_affiliation

    @property
    def date(self) -> DateField:
        return self.publication.date
    
    class Meta:
        verbose_name = "Монография"
        verbose_name_plural = "Монографии"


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
    def count_foreign_work(self):
        return self.publication.count_foreign_work
    
    @property
    def author(self):
        return self.publication.author
    
    @property
    def total_affiliation(self):
        return self.publication.total_affiliation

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
        verbose_name = "Отчёт о полевом исследовании"
        verbose_name_plural = "Отчёты о полевых исследованиях"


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
        verbose_name = "Сборник"
        verbose_name_plural = "Сборники"
        
    @property
    def count_foreign_work(self):
        return self.publication.count_foreign_work
        
    @property
    def author(self):
        return self.publication.author
    
    @property
    def total_affiliation(self):
        return self.publication.total_affiliation

    @property
    def date(self) -> DateField:
        return self.publication.date
