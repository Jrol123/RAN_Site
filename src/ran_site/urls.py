"""
URL configuration for ran_site project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

from reports.views import statistics_view
from core.views import create_session, get_session_messages, journal_details, send_message

admin.site.site_header = "Внутренний сайт ИИАЭ ДВО РАН"
admin.site.site_title = "Внутренний сайт ИИАЭ ДВО РАН"
admin.site.index_title = "Добро пожаловать на сайт"

urlpatterns = [
    path('', RedirectView.as_view(url='/admin/', permanent=False)),
    path("admin/statistics/", statistics_view, name="statistics"),
    path("admin/core/journal-details/<int:journal_id>/", journal_details, name="journal-details"),
    path("admin/core/chat/session/", create_session, name="chat-session"),
    path("admin/core/chat/session/<int:session_id>/send/", send_message, name="send-message"),
    path('admin/core/chat/session/<int:session_id>/messages/', get_session_messages, name='chat-messages'),
    path("core/", include("core.urls")),
    path("reports/", include("reports.urls")),
    path("admin/", admin.site.urls),
]
