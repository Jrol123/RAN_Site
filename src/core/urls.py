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
        "journal-details/<int:session_id>/",
        views.journal_details,
        name="journal-details",
    ),
    path(
        "chat/session/",
        views.create_session,
        name="create-session",
    ),
    path(
        "chat/session/<int:session_id>/messages/",
        views.get_session_messages,
        name="chat-messages"
    ),
    path(
        "chat/session/<int:session_id>/send/",
        views.send_message,
        name="send-message",
    ),
]
