from typing import TYPE_CHECKING

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.fields import DateRangeField
from django.db import models
from django.db.models import (
    AutoField,
    BooleanField,
    CharField,
    DateTimeField,
    Field,
    ForeignKey,
    ManyToManyField,
    PositiveIntegerField,
    QuerySet,
    TextField,
)
from polymorphic.models import PolymorphicModel

from core.abstraction.abstractModels import DateMixin, current_year
from core.fields import Uint1Field, Uint2Field

if TYPE_CHECKING:
    from typing import Literal

    from django.db.models import Model

    criteria_output = int | Literal[0]


# region Arbitrary
class Department(models.Model):
    name: CharField = CharField(
        max_length=255,
        primary_key=True,
        verbose_name="Название",
    )

    class Meta:
        verbose_name = "Подразделение"
        verbose_name_plural = "Подразделения"

    def __str__(self):
        return f"{self.name}"


class Author(models.Model):
    content_type: ForeignKey = ForeignKey(
        ContentType, on_delete=models.CASCADE, null=True, blank=True
    )
    object_id: models.PositiveIntegerField = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    employee: ForeignKey = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="author",
        verbose_name="Автор",
    )
    department_at_moment: ForeignKey = ForeignKey(
        Department,
        # to_field="name",
        on_delete=models.CASCADE,
        related_name="author",
        verbose_name="Подразделение",
        help_text="Подразделение, в котором автор был на момент работы",
    )
    int_affiliation: Uint1Field = Uint1Field(
        default=1, verbose_name="Количество аффиляций"
    )
    role: CharField = CharField(
        max_length=20, blank=True, null=True, verbose_name="Роль"
    )
    has_read: BooleanField = BooleanField(
        default=False,
        db_comment="Прочитал ли пользователь объект, в котором его указали",
    )  # 33

    class Meta:
        # db_table = "schema_public.authors"
        verbose_name = "Автор работы из Вашего института"
        verbose_name_plural = "Авторы работы из Вашего института"
        # constraints = [
        #     models.UniqueConstraint(
        #         fields=["id_object", "idx"], name="unique_author_role_per_object"
        #     )
        # ]

    # def save(self, *args, **kwargs):
    #     if not self.pk:  # Только для новых объектов, а не при обновлении
    #         max_idx = Author.objects.filter(id_object=self.id_object).aggregate(
    #             models.Max("idx")
    #         )["idx__max"]
    #         self.idx = (max_idx + 1) if max_idx is not None else 1
    #     super().save(*args, **kwargs)

    def __str__(self):
        return f"Автор {self.id}"


class Grant(DateMixin, models.Model):
    ROLE_CHOICES = [
        ("Исполнитель", "Исполнитель"),
        ("Руководитель", "Руководитель"),
    ]

    id: AutoField = AutoField(primary_key=True)
    name: CharField = CharField(max_length=100, verbose_name="Название гранта")
    organization_exec: CharField = CharField(
        max_length=100, verbose_name="Организация-исполнитель"
    )
    organization_giver: CharField = CharField(
        max_length=100, verbose_name="Организация-грантодатель"
    )
    index_grant: PositiveIntegerField = PositiveIntegerField(
        verbose_name="Индекс гранта"
    )
    dates: DateRangeField = DateRangeField(verbose_name="Сроки гранта")
    role: CharField = CharField(
        max_length=20, choices=ROLE_CHOICES, verbose_name="Роль"
    )

    url: models.URLField = models.URLField(max_length=255, blank=True, null=True)

    class Meta:
        # db_table = "schema_public.grants"
        verbose_name = "Грант"
        verbose_name_plural = "Гранты"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=["Исполнитель", "Руководитель"]),
                name="role_check",
            ),
        ]

    def __str__(self):
        return f"Грант {self.id}"


class StateAssignment(models.Model):
    name: CharField = CharField(max_length=100, verbose_name="Тема задания")
    index: PositiveIntegerField = PositiveIntegerField(verbose_name="Номер задания")
    subindex: PositiveIntegerField = PositiveIntegerField(
        verbose_name="Номер подзадания"
    )
    url: models.URLField = models.URLField(max_length=255, blank=True, null=True)

    def __str__(self) -> str:
        return f"Гос. задание {self.pk}"

    class Meta:
        verbose_name = "Гос. задание"
        verbose_name_plural = "Гос. задания"


class TaskExecution(models.Model):
    task_name = models.CharField(max_length=100, unique=True)
    last_run = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.task_name


# endregion Arbitrary


# region Journal
class JournalType(models.Model):
    id: AutoField = AutoField(primary_key=True)
    name: CharField = CharField(
        max_length=50, unique=True, verbose_name="Название базы"
    )
    # code: CharField = CharField(max_length=20, unique=True, verbose_name="Код")
    priority: Uint1Field = Uint1Field(
        default=10, verbose_name="Приоритет", help_text="меньше = важнее"
    )

    class Meta:
        ordering = ["priority"]
        verbose_name = "База журнала"
        verbose_name_plural = "Базы журналов"

    def __str__(self):
        return self.name


class JournalTypeLevel(models.Model):
    id: AutoField = AutoField(primary_key=True)
    journal_type: ForeignKey = ForeignKey(
        JournalType,
        on_delete=models.CASCADE,
        related_name="levels",
        verbose_name="База квартиля",
    )
    name: CharField = CharField(
        max_length=15,
        verbose_name="Название квартиля",
    )
    order: PositiveIntegerField = PositiveIntegerField(
        verbose_name="Порядковый номер",
        help_text="меньше = важнее",
    )

    class Meta:
        unique_together = ("journal_type", "name")
        ordering = ["journal_type", "order"]
        verbose_name = "Квартиль базы журналов"
        verbose_name_plural = "Квартили баз журналов"

    def __str__(self) -> str:
        return f"{self.name}"


class Journal(models.Model):
    id: AutoField = AutoField(primary_key=True)
    name: CharField = CharField(
        max_length=255,
        verbose_name="Название журнала",
    )
    types: ManyToManyField = ManyToManyField(
        JournalType,
        through="JournalTypeAssignment",
        related_name="journals",
        # on_delete=models.PROTECT,
        verbose_name="Базы журнала",
    )
    levels: ManyToManyField = ManyToManyField(
        JournalTypeLevel,
        related_name="journals",
        through="JournalTypeAssignment",
        # on_delete=models.PROTECT,
        # null=True,
        verbose_name="Квартили",
    )
    issn: CharField = CharField(verbose_name="ISSN", unique=True)

    # primary_type = models.GeneratedField(
    #     expression=Subquery(
    #         JournalTypeAssignment.objects.filter(journal=OuterRef("pk"))
    #         .order_by("journal_type__priority")
    #         .first(),
    #     ),
    #     output_field=models.ForeignKey(
    #         JournalType,
    #         on_delete=models.DO_NOTHING,  # ограничение не создаётся автоматически
    #         null=True,
    #         blank=True,
    #     ),
    #     db_persist=True,
    #     null=True,
    # )

    def get_journal_types(self) -> dict[int, tuple[str, int, str]]:
        assignments = self.journaltypeassignments.select_related(
            "journal_type", "level"
        ).order_by("journal_type__priority")
        if not assignments.exists():
            return {}

        types = {}
        for assignment in assignments:
            type_id = assignment.journal_type.pk
            type_name = assignment.journal_type.name
            level_id = assignment.level.pk
            level_name = assignment.level.name if assignment.level else ""

            types[type_id] = (type_name, level_id, level_name)
        return types

    def get_primary_type_and_level(self):
        """Возвращает кортеж `(type_name, level_name)` для самого приоритетного типа."""
        assignments = self.journaltypeassignments.select_related(
            "journal_type", "level"
        ).order_by("journal_type__priority")
        if not assignments.exists():
            return "", "", ""

        primary = assignments.first()
        type_id = primary.journal_type.pk
        type_name = primary.journal_type.name
        level_name = primary.level.name if primary.level else ""
        return type_id, type_name, level_name

    @property
    def primary_type(self) -> JournalType:
        type_id, type_name, level_name = self.get_primary_type_and_level()
        return JournalType.objects.get(id=type_id)

    @property
    def primary_level(self) -> JournalTypeLevel:
        type_id, type_name, level_name = self.get_primary_type_and_level()
        return JournalTypeLevel.objects.get(name=level_name)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Журнал"
        verbose_name_plural = "Журналы"


class JournalTypeAssignment(models.Model):
    """Связь журнала с типом и указанием конкретного квартиля."""

    journal: ForeignKey = ForeignKey(
        Journal,
        on_delete=models.CASCADE,
        related_name="journaltypeassignments",
        verbose_name="Журнал",
    )
    journal_type: ForeignKey = ForeignKey(
        JournalType,
        on_delete=models.CASCADE,
        verbose_name="База",
    )
    level: ForeignKey = ForeignKey(
        JournalTypeLevel,
        on_delete=models.PROTECT,
        verbose_name="Квартиль",
    )

    class Meta:
        unique_together = ("journal", "journal_type")
        verbose_name = "Назначение базы"
        verbose_name_plural = "Назначения баз"

    def __str__(self):
        return f"{self.journal.name} – {self.journal_type.name} ({self.level})"


# endregion Journal


# region CPPS
class CPPSRate(models.Model):
    """Условия для КБПР"""

    year: Uint2Field = Uint2Field(
        verbose_name="Год",
        unique=True,
        default=current_year,
    )

    def evaluate(self, object: "Model", author) -> float:
        result_rate = 0

        object_authors: QuerySet = object.author.all()
        object_author: QuerySet = object_authors.filter(
            employee=author
        )  # Как учитывать, если занимал несколько ролей????
        if object_author.count() > 1:
            # Если автор несколько раз присутствует в объекте, то у этого объекта нет аффиляций
            author_affiliation = object_author.count() / object_authors.count()
        else:
            # Есть аффилиация
            author_affiliation = (
                1 / object_authors.count()
            ) / object_author.first().int_affiliation
        if hasattr(object, "count_foreign_work"):
            author_affiliation *= object_authors.count() / (
                object_authors.count() + object.count_foreign_work
            )

        for criteria in self.criteria.all():  # type: ignore
            result_rate += criteria.check_object(object)

        return result_rate * author_affiliation

    class Meta:
        verbose_name = "Настройка КБПР"
        verbose_name_plural = "Настройки КБПР"


class Criteria(PolymorphicModel):
    rate: ForeignKey = ForeignKey(
        CPPSRate,
        on_delete=models.CASCADE,
        related_name="criteria",
    )
    value: Uint1Field = Uint1Field(
        verbose_name="Количество баллов",
    )

    def check_object(self, object: "Model") -> "criteria_output":  # type: ignore
        """
        Возврат количества баллов по критерию.

        Возвращает 0 в случае отсутствия баллов по критерию
        """
        pass

    class Meta:
        verbose_name = "критерий"
        verbose_name_plural = "критерии"


class JournalLevelCriteria(Criteria):
    journal_type: ManyToManyField = ManyToManyField(
        JournalType,
        related_name="journal_level_criterias",
        # on_delete=models.PROTECT,
        verbose_name="Базы журнала",
    )
    level: ManyToManyField = ManyToManyField(
        JournalTypeLevel,
        related_name="journal_level_criterias",
        # on_delete=models.PROTECT,
        # null=True,
        verbose_name="Квартили",
    )

    def check_object(self, object: "Model") -> "criteria_output":  # type: ignore
        # jrs = Journal.objects.filter(
        #     Q(types__in=self.journal_type.all()) & Q(levels__in=self.level.all())
        # )
        # list_jrs: list[Journal] = []
        # for journal in jrs:
        if (
            hasattr(object, "journal")
            and object.journal.primary_type in self.journal_type.all()
            and object.journal.primary_level in self.level.all()
        ):
            return self.value
        return 0

    class Meta:
        verbose_name = "Уровень журнала"
        verbose_name_plural = "Уровни журналов"


class HasValueCriteria(Criteria):
    content_type: ForeignKey = ForeignKey(
        ContentType,
        on_delete=models.PROTECT,
        verbose_name="Тип объекта",
    )
    verbose_attribute_name: CharField = CharField(
        max_length=100,
        verbose_name="Имя атрибута (поля)",
    )
    attribute_name: CharField = CharField(
        max_length=100,
        verbose_name="Утилитарное имя атрибута (поля)",
    )

    def check_object(self, object: "Model") -> "criteria_output":
        if (
            ContentType.objects.get_for_model(object) == self.content_type
            and getattr(object, self.attribute_name) is not None
        ):
            return self.value
        return 0

    def save(self, *args, **kwargs):
        model_class = self.content_type.model_class()
        if model_class:
            for field in model_class._meta.get_fields():
                field: Field
                if field.verbose_name == self.verbose_attribute_name:
                    self.attribute_name = field.name
                    break
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Имеет параметр"
        verbose_name_plural = "Имеет параметр"


# endregion CPPS


# region LLM
class ChatSession(models.Model):
    user: ForeignKey = ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_sessions"
    )
    title: CharField = CharField(max_length=255, blank=True, default="Новый диалог")
    created_at: DateTimeField = DateTimeField(auto_now_add=True)
    updated_at: DateTimeField = DateTimeField(auto_now=True)
    # Можно хранить системный промпт для этой сессии (если нужна кастомизация)
    system_prompt: TextField = TextField(
        default="Ты — помощник на научном объекте. Отвечай серьезно и профессионально."
    )

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"Session {self.id} for {self.user.username}"


class ChatMessage(models.Model):
    session: ForeignKey = ForeignKey(
        ChatSession, on_delete=models.CASCADE, related_name="messages"
    )
    role: CharField = CharField(
        max_length=10, choices=[("user", "User"), ("assistant", "Assistant")]
    )
    content: TextField = TextField()
    created_at: DateTimeField = DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


# endregion LLM
