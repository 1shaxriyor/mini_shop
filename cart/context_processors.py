"""Navbar uchun savat ko'rsatkichlari (context processor)."""

from .models import Cart


def cart_summary(request) -> dict:
    """
    Shablonlarga `nav_cart_count` va `nav_cart` qiymatlarini beradi.

    Admin roli uchun savat ishlatilmaydi — 0 qaytariladi va ortiqcha
    ma'lumotlar bazasi so'rovi bajarilmaydi.
    """
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated or not getattr(user, "is_client_role", False):
        return {"nav_cart_count": 0, "nav_cart": None}

    cart = Cart.get_active(user)
    return {"nav_cart_count": cart.total_quantity, "nav_cart": cart}
