from django.contrib import admin
from django.urls import include, path

from apps.core.views import health_check

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path('api/', include('apps.core.urls')),
    path('api/', include('apps.users.urls')),
    path('api/', include('apps.tasks.urls')),
]
