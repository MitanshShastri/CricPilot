from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("dataset/", include("dataset.urls")),
    path("stats/", include("playerstats.urls")),
    path("graphs/", include("graphs.urls")),
    path("prediction/", include("predictions.urls")),
]
