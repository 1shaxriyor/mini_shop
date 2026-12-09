"""Shablonlar uchun yordamchi filtrlar."""

from decimal import Decimal, ROUND_HALF_UP

from django import template

register = template.Library()


@register.filter(name="som")
def som(value) -> str:
    """12000000 -> "12 000 000" (pul birligi shablonda qo'shiladi)."""
    try:
        amount = Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    except (TypeError, ValueError, ArithmeticError):
        return str(value)
    return f"{amount:,}".replace(",", " ")


@register.filter(name="som_full")
def som_full(value) -> str:
    """12000000 -> "12 000 000 so'm"."""
    return f"{som(value)} so'm"
