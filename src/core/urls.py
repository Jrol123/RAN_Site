from django.urls import path
from . import views

urlpatterns = [
    path(
        "content_type-autocomplete/",
        views.ContentTypeAutocomplete.as_view(),
        name="content_type-autocomplete",
    ),
    path(
        "attribute-autocomplete/",
        views.AttributeAutocomplete.as_view(),
        name="attribute-autocomplete",
    ),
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
