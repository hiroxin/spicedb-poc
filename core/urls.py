from django.urls import path
from core import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("grant/", views.grant_content, name="grant_content"),
    path("ungrant/", views.ungrant_content, name="ungrant_content"),
    path("show/", views.show_content, name="show_content"),
    path("hide/", views.hide_content, name="hide_content"),
    path("enable-feature/", views.enable_feature, name="enable_feature"),
    path("disable-feature/", views.disable_feature, name="disable_feature"),
]
