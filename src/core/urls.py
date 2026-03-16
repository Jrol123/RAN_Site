from django.urls import path
from . import views

urlpatterns = [
    path(
        "level-autocomplete/",
        views.LevelAutocomplete.as_view(),
        name="level-autocomplete",
    ),
    path(
        "journal-autocomplete/",
        views.JournalAutocomplete.as_view(),
        name="journal-autocomplete",
    ),
    path(
        "journal-details/",
        views.journal_details,
        name="journal-details",
    ),
]
