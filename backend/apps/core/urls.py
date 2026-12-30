from django.urls import path
from .views import ReportSummaryView, health_check

urlpatterns = [
    path('', health_check, name='health-check'),
    path('reports/summary/', ReportSummaryView.as_view(), name='report-summary'),
]
