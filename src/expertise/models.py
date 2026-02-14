from datetime import datetime

from django.contrib.contenttypes.fields import GenericRelation
from django.db.models import (
    AutoField,
    BooleanField,
    CharField,
    CheckConstraint,
    DateField,
    Model,
    Q,
)
from django.utils import timezone

from core.abstraction.abstractModels import BAD_DATE, CreatedByMixin
from core.fields import Uint1Field, Uint2Field
from core.models import Author


class Expertise(CreatedByMixin, Model):
    EXPERTISE_TYPES_CHOICES = [
        ("goverment_bodies", "Органы власти"),
        ("budget_org", "Бюджетная организация"),
        ("public_org", "Общественная организация"),
        ("other", "Другое"),
    ]

    def _get_date(self) -> datetime:
        return datetime(
            self.year,
            1 + 3 * (self.quarter - 1),
            1,
            tzinfo=timezone.get_current_timezone(),
        )

    # def calculate_total_affiliation(self) -> float:
    #     """Высчитывание `float` аффиляции

    #     Returns:
    #         float: Настоящая аффиляция объекта
    #     """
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

    id: AutoField = AutoField(primary_key=True)
    author = GenericRelation(Author)

    material_type: CharField = CharField(verbose_name="Тип работы")
    work_name: CharField = CharField(verbose_name="Название работы")
    year: Uint2Field = Uint2Field(
        verbose_name="Год (выпуска работы?)", default=timezone.now().year
    )
    quarter = Uint1Field(
        verbose_name="Квартал публикации",
        # validators=[
        #     MinValueValidator(1, message="Квартал не может быть меньше 1"),
        #     MaxValueValidator(4, message="Квартал не может быть больше 4"),
        # ],
    )
    date: DateField = DateField(default=BAD_DATE)
    is_commercial_base: BooleanField = BooleanField(
        verbose_name="Сделано ли на коммерческой основе"
    )
    client_type: CharField = CharField(
        verbose_name="Вид клиента", choices=EXPERTISE_TYPES_CHOICES, max_length=25
    )

    def save(self, *args, **kwargs):
        if self.year and self.quarter:
            self.date = self._get_date()
        # self.total_affiliation = self.calculate_total_affiliation()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "экспертиза"
        verbose_name_plural = "экспертизы"
        constraints = [
            CheckConstraint(
                check=Q(
                    client_type__in=[
                        "goverment_bodies",
                        "budget_org",
                        "public_org",
                        "other",
                    ]
                ),
                name="cns_client_type",
            ),
        ]
