from django.urls import path
from .views import (
    NotificationListView, NotificationReadAllView, NotificationReadView,
    ReportSummaryView, health_check,
)

urlpatterns = [
    path('', health_check, name='health-check'),
    path('reports/summary/', ReportSummaryView.as_view(), name='report-summary'),
    path('notifications/', NotificationListView.as_view(), name='notification-list'),
    path('notifications/<int:pk>/read/', NotificationReadView.as_view(), name='notification-read'),
    path('notifications/read-all/', NotificationReadAllView.as_view(), name='notification-read-all'),
]
