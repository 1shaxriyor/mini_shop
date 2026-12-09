"""Ruxsatlar bilan ishlash uchun dekoratorlar va DRF permission klasslari."""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from rest_framework.permissions import SAFE_METHODS, BasePermission


def admin_required(view_func):
    """
    Faqat `role=admin` foydalanuvchilarni o'tkazadigan dekorator.

    Login qilmagan foydalanuvchi login sahifasiga yo'naltiriladi, login qilgan
    lekin roli mos kelmagan foydalanuvchi 403 oladi.
    """

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not user.is_admin_role:
            raise PermissionDenied("Bu bo'limga faqat admin roli kira oladi.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def client_required(view_func):
    """Faqat mijozlar uchun (admin savat bilan ishlamaydi)."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if not user.is_client_role:
            raise PermissionDenied("Savat faqat mijozlar uchun.")
        return view_func(request, *args, **kwargs)

    return _wrapped


class IsAdminRoleOrReadOnly(BasePermission):
    """
    O'qish (GET/HEAD/OPTIONS) hammaga ochiq, yozish faqat admin rolida.

    DIQQAT: bu yerda `is_staff` ishlatilmaydi — TZ bo'yicha huquq faqat
    `role` maydoni bilan belgilanadi.
    """

    message = "Bu amal uchun admin roli talab qilinadi."

    def has_permission(self, request, view) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_admin_role)


class IsClientRole(BasePermission):
    """Savat API'lari uchun: faqat mijoz roli."""

    message = "Savat xizmatidan faqat mijoz roli foydalana oladi."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated and request.user.is_client_role)
