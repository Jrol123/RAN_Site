from django.db import models
from django.contrib.postgres.fields import DateRangeField
from core.fields import Uint1Field, Uint2Field
from core.models import ObjectAuthors

class ConferencePresentation(models.Model):
    STATUS_CHOICES = [
        ('Международная', 'Международная'),
        ('Всероссийская', 'Всероссийская'),
        ('Региональная', 'Региональная'),
    ]
    
    FORMAT_EVENT_CHOICES = [
        ('Очный', 'Очный'),
        ('Онлайн', 'Онлайн'),
    ]
    
    FORMAT_PARTICIPATION_CHOICES = [
        ('Очный', 'Очный'),
        ('Онлайн', 'Онлайн'),
        ('Стендовый', 'Стендовый'),
    ]
    
    PUBLICATION_TYPE_CHOICES = [
        ('oral', 'Oral'),
        ('conference', 'Conference'),
    ]
    
    id = models.IntegerField(primary_key=True)
    authors = models.ForeignKey(ObjectAuthors, on_delete=models.CASCADE, related_name='conference_presentations')
    conference_name = models.CharField(max_length=255)
    place = models.CharField(max_length=255)
    dates = DateRangeField()
    format_event = models.CharField(max_length=20, choices=FORMAT_EVENT_CHOICES)
    format_participation = models.CharField(max_length=20, choices=FORMAT_PARTICIPATION_CHOICES)
    publication_type = models.CharField(max_length=20, choices=PUBLICATION_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, blank=True, null=True)
    approx_count_participants = Uint2Field(blank=True, null=True)
    url = models.URLField(max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'schema_public.conference_presentations'
        constraints = [
            models.CheckConstraint(
                check=models.Q(status__in=['Международная', 'Всероссийская', 'Региональная']),
                name='cns_conference_presentations'
            ),
            models.CheckConstraint(
                check=models.Q(format_event__in=['Очный', 'Онлайн']),
                name='cns_conference_presentations_0'
            ),
            models.CheckConstraint(
                check=models.Q(format_participation__in=['Очный', 'Онлайн', 'Стендовый']),
                name='cns_conference_presentations_1'
            ),
            models.CheckConstraint(
                check=models.Q(publication_type__in=['oral', 'conference']),
                name='cns_conference_presentations_2'
            ),
        ]