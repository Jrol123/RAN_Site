from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from core.fields import Uint2Field
# from publications.models import Publication


class Department(models.Model):
    name = models.CharField(max_length=255, primary_key=True, verbose_name="Название")

    class Meta:
        verbose_name = "Департамент"
        verbose_name_plural = "Департаменты"

    def __str__(self):
        return f"{self.name}"


class ObjectAuthors(models.Model):
    # OBJECT_TYPE_CHOICES = [
    #     ("publication", "Publication"),
    #     ("presentation", "Presentation"),
    # ]

    # id = models.AutoField(primary_key=True)
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True, blank=True
    )
    object_id = models.PositiveIntegerField(primary_key=True, default=0)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    # tp = models.ForeignKey(Publication, on_delete=models.CASCADE)
    # authors = models.ForeignKey(
    #     Author,
    #     to_field="id_object",
    #     on_delete=models.CASCADE,
    #     related_name="object_authors",
    # )
    # object_type = models.CharField(max_length=20, choices=OBJECT_TYPE_CHOICES)

    class Meta:
        # db_table = "schema_public.object_authors"
        verbose_name = "Автор работы *СМЕЖНАЯ*"
        verbose_name_plural = "Авторы работы *СМЕЖНАЯ*"
        # constraints = [
        #     models.CheckConstraint(
        #         check=models.Q(object_type__in=["publication", "presentation"]),
        #         name="cns_object_authors",
        #     ),
        # ]


class Author(models.Model):
    id = models.AutoField(primary_key=True)
    # pk = models.CompositePrimaryKey("id_object", "idx")
    id_object = models.ForeignKey(
        ObjectAuthors, on_delete=models.CASCADE, verbose_name="id работы"
    )
    idx = models.IntegerField(blank=True, verbose_name="id внутри работы")
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="author",
        verbose_name="Автор",
    )
    department_at_moment = models.ForeignKey(
        Department,
        to_field="name",
        on_delete=models.CASCADE,
        related_name="author",
        verbose_name="Департамент",
        help_text="Департамент, в котором автор был на момент работы",
    )
    affiliation = models.IntegerField(
        default=1, verbose_name="Аффилиация", help_text="1 / настоящую аффилиацию"
    )
    role = models.CharField(max_length=20, blank=True, null=True, verbose_name="Роль")

    class Meta:
        # db_table = "schema_public.authors"
        verbose_name = "Автор работы"
        verbose_name_plural = "Авторы работы"
        constraints = [
            models.UniqueConstraint(
                fields=["id_object", "idx"], name="unique_author_role_per_object"
            )
        ]

    def save(self, *args, **kwargs):
        if not self.pk:  # Только для новых объектов, а не при обновлении
            max_idx = Author.objects.filter(id_object=self.id_object).aggregate(
                models.Max("idx")
            )["idx__max"]
            self.idx = (max_idx + 1) if max_idx is not None else 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Автор {self.id_object}"


class Grant(models.Model):
    ROLE_CHOICES = [
        ("Исполнитель", "Исполнитель"),
        ("Руководитель", "Руководитель"),
    ]

    id = models.AutoField(primary_key=True)
    organization_exec = models.CharField(
        max_length=100, verbose_name="Организация-исполнитель"
    )
    organization_giver = models.CharField(
        max_length=100, verbose_name="Организация-грантодатель"
    )
    index_grant = Uint2Field(verbose_name="Индекс гранта")
    grant_term = models.DateField(verbose_name="Сроки гранта")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, verbose_name="Роль")
    url = models.URLField(max_length=255, blank=True, null=True)

    class Meta:
        # db_table = "schema_public.grants"
        verbose_name = "Грант"
        verbose_name_plural = "Гранты"
        constraints = [
            models.CheckConstraint(
                check=models.Q(role__in=["Исполнитель", "Руководитель"]),
                name="role_check",
            ),
        ]

    def __str__(self):
        return f"Грант {self.id}"
