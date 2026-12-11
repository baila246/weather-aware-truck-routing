
from django.urls import path
from .views import health_check, checkpoint_weather, analyze_routes_view

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path(
        "weather/checkpoint/",
        checkpoint_weather,
        name="checkpoint-weather"
    ),
    path(
        "routes/analyze/",
        analyze_routes_view,
        name="analyze-routes"
    ),
]
