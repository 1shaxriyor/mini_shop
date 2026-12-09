"""Ro'yxatdan o'tish, kirish va chiqish sahifalari."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import FormView

from .forms import LoginForm, RegisterForm


class RegisterView(FormView):
    """Yangi mijoz yaratadi va darhol tizimga kiritadi."""

    template_name = "accounts/register.html"
    form_class = RegisterForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("products:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(
            self.request,
            f"Xush kelibsiz, {user.username}! Ro'yxatdan o'tish muvaffaqiyatli yakunlandi.",
        )
        return redirect("products:home")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Ro'yxatdan o'tish"
        return context


class RoleLoginView(LoginView):
    """Rolga qarab admin panel yoki bosh sahifaga yo'naltiradi."""

    template_name = "accounts/login.html"
    authentication_form = LoginForm

    def get_success_url(self):
        user = self.request.user
        if getattr(user, "is_admin_role", False):
            return reverse("products:admin_product_list")
        return reverse("products:home")

    def form_valid(self, form):
        messages.success(self.request, "Tizimga muvaffaqiyatli kirdingiz.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Kirish"
        return context


class RoleLogoutView(LogoutView):
    """Tizimdan chiqish (POST orqali — CSRF himoyasi bilan)."""

    next_page = "products:home"

    def post(self, request, *args, **kwargs):
        messages.info(request, "Tizimdan chiqdingiz.")
        return super().post(request, *args, **kwargs)
