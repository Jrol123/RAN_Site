from django.db import models
from django.contrib.postgres.fields import DateRangeField
from core.fields import Uint2Field
from core.models import ObjectAuthors


class OrganizationalWork(models.Model):
    STATUS_CHOICES = [
        ("Международная", "Международная"),
        ("Всероссийская", "Всероссийская"),
        ("Региональная", "Региональная"),
    ]

    FORMAT_EVENT_CHOICES = [
        ("Очный", "Очный"),
        ("Онлайн", "Онлайн"),
        ("Смешанный", "Смешанный"),
    ]

    FORMAT_CATEGORY_CHOICES = [
        ("Научная", "Научная"),
        ("Учебная", "Учебная"),
        ("Научно-просветительская", "Научно-просветительская"),
    ]

    WORK_TYPE_CHOICES = [
        ("Конференция", "Конференция"),
        ("Семинар", "Семинар"),
        ("Лекция", "Лекция"),
        ("Лекторий", "Лекторий"),
        ("Выставка", "Выставка"),
        ("Курс лекций", "Курс лекций"),
        ("Цикл семинаров", "Цикл семинаров"),
    ]

    id = models.IntegerField(primary_key=True)
    authors = models.OneToOneField(
        ObjectAuthors, on_delete=models.CASCADE, related_name="organizational_work"
    )
    format = models.CharField(max_length=100, choices=FORMAT_EVENT_CHOICES)
    city = models.CharField(max_length=100)
    dates = DateRangeField()
    approx_count_participants = Uint2Field()
    status = models.CharField(max_length=100, choices=STATUS_CHOICES)
    category = models.CharField(max_length=100, choices=FORMAT_CATEGORY_CHOICES)
    work_type = models.CharField(max_length=100, choices=WORK_TYPE_CHOICES)
    
    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(format__in=["Очный", "Онлайн", "Смешанный"]),
                name="cns_format",
            ),
            models.CheckConstraint(
                check=models.Q(
                    status__in=["Международная", "Всероссийская", "Региональная"]
                ),
                name="cns_status",
            ),
            models.CheckConstraint(
                check=models.Q(
                    category__in=["Научная", "Учебная", "Научно_просветительская"]
                ),
                name="cns_category",
            ),
            models.CheckConstraint(
                check=(
                    ~models.Q(category="Научная")
                    | models.Q(work_type__in=["Конференция", "Семинар"])
                ),
                name="cns_work_type_scientific",
            ),
            models.CheckConstraint(
                check=(
                    ~models.Q(category="Учебная")
                    | models.Q(work_type__in=["Курс лекций", "Цикл семинаров"])
                ),
                name="cns_work_type_educational",
            ),
            models.CheckConstraint(
                check=(
                    ~models.Q(category="Научно-просветительская")
                    | models.Q(work_type__in=["Лекция", "Лекторий", "Выставка"])
                ),
                name="cns_work_type_sciedu",
            ),
        ]
