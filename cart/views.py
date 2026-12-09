"""Savat sahifasi uchun view'lar."""

from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.permissions import client_required
from products.models import Product

from .forms import CartAddForm, CheckoutForm
from .models import Cart, CartItem
from .services import CartError, add_to_cart, buy_cart, remove_item, update_item_quantity
from .telegram import format_som, telegram_is_configured


def _safe_next(request, default: str | None = None) -> str:
    """`next` parametrini ochiq yo'naltirishdan (open redirect) himoyalab o'qiydi."""
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return default or reverse("products:home")


def _render_cart(request, *, checkout_form=None, status: int = 200):
    cart = Cart.get_active(request.user)
    return render(
        request,
        "cart/cart.html",
        {
            "cart": cart,
            "items": cart.items.select_related("product", "product__category"),
            "checkout_form": checkout_form or CheckoutForm(),
            "telegram_ready": telegram_is_configured(),
            "telegram_dry_run": getattr(settings, "TELEGRAM_DRY_RUN", False),
        },
        status=status,
    )


@client_required
def cart_detail(request):
    """Savat sahifasi."""
    return _render_cart(request)


@require_POST
@client_required
def cart_add(request):
    """Savatchaga mahsulot qo'shadi (HTML forma orqali)."""
    form = CartAddForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Mahsulot yoki miqdor noto'g'ri ko'rsatilgan.")
        return redirect(_safe_next(request))

    product = get_object_or_404(Product, pk=form.cleaned_data["product_id"])
    quantity = form.cleaned_data.get("quantity") or 1

    try:
        item = add_to_cart(request.user, product, quantity)
    except CartError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(
            request,
            f"Savatga qo'shildi: {product.name} — {item.quantity} dona.",
        )

    return redirect(_safe_next(request))


@require_POST
@client_required
def cart_update(request, item_id: int):
    """Savatdagi mahsulot miqdorini yangilaydi."""
    cart = Cart.get_active(request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)

    try:
        quantity = int(request.POST.get("quantity", item.quantity))
    except (TypeError, ValueError):
        messages.error(request, "Miqdor butun son bo'lishi kerak.")
        return redirect("cart:cart_detail")

    try:
        update_item_quantity(cart, item, quantity)
    except CartError as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, "Miqdor yangilandi.")

    return redirect("cart:cart_detail")


@require_POST
@client_required
def cart_remove(request, item_id: int):
    """Mahsulotni savatdan olib tashlaydi."""
    cart = Cart.get_active(request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    product_name = item.product.name

    remove_item(cart, item)
    messages.info(request, f'"{product_name}" savatdan olib tashlandi.')
    return redirect("cart:cart_detail")


@require_POST
@client_required
def cart_buy(request):
    """
    "Sotib olish" — buyurtma Telegram guruhiga yuboriladi.

    Muvaffaqiyatli bo'lsa savat yopiladi va yangi bo'sh savat ochiladi.
    """
    form = CheckoutForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Kiritilgan ma'lumotlarda xato bor.")
        return _render_cart(request, checkout_form=form, status=400)

    try:
        closed_cart, _new_cart, message = buy_cart(
            request.user,
            phone=form.cleaned_data.get("phone", ""),
            note=form.cleaned_data.get("note", ""),
        )
    except CartError as exc:
        messages.error(request, str(exc))
        return _render_cart(request)

    messages.success(
        request,
        "Buyurtma qabul qilindi va Telegram guruhiga yuborildi. "
        f"Jami: {format_som(closed_cart.total_price)}",
    )
    request.session["last_order_message"] = message
    return redirect("cart:cart_detail")
