from django.db import models
from django.contrib.postgres.fields import ArrayField, IntegerRangeField, DateRangeField
from .fields import Uint1Field, Uint2Field, Uint4Field


class Author(models.Model):
    id_object = models.IntegerField(primary_key=True)
    idx = models.IntegerField()
    id_employee = models.IntegerField()
    department_at_moment = models.IntegerField()
    affiliation = models.IntegerField(default=1)
    role = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        # db_table = "schema_public.authors"
        verbose_name = "Автор работы"
        verbose_name_plural = "Авторы работы"
        unique_together = [["id_object", "idx"]]
        constraints = [
            models.UniqueConstraint(fields=["id_object"], name="unq_author_id"),
        ]

    def __str__(self):
        return f"Author {self.id_object}"


class ObjectAuthors(models.Model):
    OBJECT_TYPE_CHOICES = [
        ("publication", "Publication"),
        ("presentation", "Presentation"),
    ]

    id = models.IntegerField(primary_key=True)
    authors = models.ForeignKey(
        Author, on_delete=models.CASCADE, related_name="object_authors"
    )
    object_type = models.CharField(max_length=20, choices=OBJECT_TYPE_CHOICES)

    class Meta:
        # db_table = "schema_public.object_authors"
        verbose_name = "Автор работы *СМЕЖНАЯ*"
        verbose_name_plural = "Авторы работы *СМЕЖНАЯ*"
        constraints = [
            models.CheckConstraint(
                check=models.Q(object_type__in=["publication", "presentation"]),
                name="cns_object_authors",
            ),
        ]


class Grant(models.Model):
    ROLE_CHOICES = [
        ("Исполнитель", "Исполнитель"),
        ("Руководитель", "Руководитель"),
    ]

    id = models.IntegerField(primary_key=True)
    organization_exec = models.CharField(max_length=100)
    organization_giver = models.CharField(max_length=100)
    index_grant = Uint2Field()
    grant_term = models.DateField()
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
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
        return f"Grant {self.id}"
