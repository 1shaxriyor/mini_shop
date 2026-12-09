"""Savat biznes-logikasi.

Bu qatlam HTML view'lar va DRF API uchun umumiy — bir xil qoidalar ikki joyda
takrorlanmasligi uchun barcha o'zgartirishlar shu yerda bajariladi.
"""

from django.conf import settings
from django.db import transaction

from products.models import Product

from .models import Cart, CartItem
from .telegram import TelegramError, send_order


class CartError(Exception):
    """Savat bilan ishlashdagi foydalanuvchiga ko'rsatiladigan xato."""


def _validate_quantity(quantity) -> int:
    """Miqdorni butun songa keltiradi va chegaralarni tekshiradi."""
    try:
        value = int(quantity)
    except (TypeError, ValueError):
        raise CartError("Miqdor butun son bo'lishi kerak.")
    if value < 1:
        raise CartError("Miqdor kamida 1 bo'lishi kerak.")
    max_quantity = getattr(settings, "CART_MAX_QUANTITY", 99)
    if value > max_quantity:
        raise CartError(f"Bir mahsulotdan ko'pi bilan {max_quantity} dona olish mumkin.")
    return value


@transaction.atomic
def add_to_cart(user, product: Product, quantity: int = 1) -> CartItem:
    """
    Mahsulotni savatga qo'shadi.

    Agar mahsulot savatda allaqachon bo'lsa — miqdor qo'shiladi.
    Narx snapshot sifatida saqlanadi: mahsulot narxi keyin o'zgarsa ham
    savatdagi narx o'zgarmaydi.
    """
    quantity = _validate_quantity(quantity)
    cart = Cart.get_active(user)

    item = CartItem.objects.filter(cart=cart, product=product).first()
    if item is not None:
        item.quantity = _validate_quantity(item.quantity + quantity)
        # `price` ataylab yangilanmaydi — bu savatga qo'shilgan paytdagi narx.
        item.save(update_fields=["quantity", "total"])
        return item

    return CartItem.objects.create(
        cart=cart,
        product=product,
        quantity=quantity,
        price=product.price,
    )


@transaction.atomic
def update_item_quantity(cart: Cart, item: CartItem, quantity: int) -> CartItem:
    """Savatdagi mahsulot miqdorini o'zgartiradi."""
    item.quantity = _validate_quantity(quantity)
    item.save(update_fields=["quantity", "total"])
    return item


@transaction.atomic
def remove_item(cart: Cart, item: CartItem) -> None:
    """Mahsulotni savatdan olib tashlaydi."""
    item.delete()


@transaction.atomic
def clear_cart(cart: Cart) -> None:
    """Savatni butunlay bo'shatadi (buyurtmasiz)."""
    cart.items.all().delete()


@transaction.atomic
def buy_cart(user, *, phone: str = "", note: str = "") -> tuple[Cart, Cart, str]:
    """
    Buyurtmani yakunlaydi.

    Ketma-ketlik muhim:
      1. Savat bo'sh emasligi tekshiriladi;
      2. Telegramga xabar yuboriladi;
      3. Faqat yuborish muvaffaqiyatli bo'lsa savat yopiladi (`is_active=False`);
      4. Yangi bo'sh savat yaratiladi.

    Agar Telegram xato qaytarsa, savat faol holicha qoladi — foydalanuvchi
    buyurtmani yo'qotmaydi va qayta urinishi mumkin.

    Qaytaradi: (yopilgan_savat, yangi_savat, yuborilgan_matn)
    """
    cart = Cart.get_active(user)
    if cart.is_empty:
        raise CartError("Savat bo'sh. Buyurtma berish uchun mahsulot qo'shing.")

    try:
        message = send_order(cart, phone=phone, note=note)
    except TelegramError as exc:
        raise CartError(str(exc)) from exc

    cart.is_active = False
    cart.save(update_fields=["is_active"])

    new_cart = Cart.objects.create(user=user)
    return cart, new_cart, message
