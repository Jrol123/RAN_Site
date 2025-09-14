from django.db import models
from django.conf import settings
from django.contrib.postgres.fields import ArrayField, IntegerRangeField, DateRangeField
from core.fields import Uint1Field, Uint2Field, Uint4Field


class Department(models.Model):
    name = models.CharField(max_length=255, primary_key=True)
    
    class Meta:
        verbose_name = "Департамент"
        verbose_name_plural = "Департаменты"
        
    def __str__(self):
        return f"{self.name}"


class Author(models.Model):
    id = models.AutoField(primary_key=True)
    # pk = models.CompositePrimaryKey("id_object", "idx")
    id_object = models.IntegerField()
    idx = models.IntegerField(blank=True)
    employee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="author")
    department_at_moment = models.ForeignKey(Department, to_field='name', on_delete=models.CASCADE, related_name="author")
    affiliation = models.IntegerField(default=1)
    role = models.CharField(max_length=20, blank=True, null=True)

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
