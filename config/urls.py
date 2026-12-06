from django.urls import path
from pm import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/health", views.health),
    path("api/machines", views.machines),
    path("api/machines/<int:pk>", views.machine_detail),
    path("api/machines/<int:pk>/readings", views.add_reading),
    path("api/machines/<int:pk>/analyze", views.analyze_view),
    path("api/machines/<int:pk>/forecast", views.forecast_view),
]
