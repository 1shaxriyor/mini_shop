"""accounts ilovasi URL'lari."""

from django.urls import path

from .views import RegisterView, RoleLoginView, RoleLogoutView

app_name = "accounts"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", RoleLoginView.as_view(), name="login"),
    path("logout/", RoleLogoutView.as_view(), name="logout"),
]
