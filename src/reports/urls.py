from django.urls import path
from .views import GetUsersForEditingAutocomplete

urlpatterns = [
    path(
        "get_users_for_editing-autocomplete/",
        GetUsersForEditingAutocomplete.as_view(),
        name="get_users_for_editing-autocomplete",
    ),
]
