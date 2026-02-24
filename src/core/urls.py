from django.urls import path
from . import views

urlpatterns = [
    path(
        'level-autocomplete/',
        views.LevelAutocomplete.as_view(),
        name='level-autocomplete',
    ),
]
