"""Telegram guruhiga buyurtma yuborish servisi.

Har bir funksiya mustaqil sinaladi, shuning uchun tarmoq chaqiruvi
(`send_telegram_message`) matn qurishdan (`build_order_message`) ajratilgan.
Testlarda faqat tarmoq qismi mock qilinadi.
"""

import logging
from decimal import Decimal, ROUND_HALF_UP

import requests
from django.conf import settings
from django.utils.html import escape

logger = logging.getLogger(__name__)

# Telegram bitta xabar uchun 4096 belgidan ko'pini qabul qilmaydi.
TELEGRAM_MESSAGE_LIMIT = 4000


class TelegramError(RuntimeError):
    """Telegramga yuborishda yuz bergan xato (foydalanuvchiga ko'rsatiladi)."""


def format_som(value) -> str:
    """12000000 -> "12 000 000 so'm" ko'rinishida formatlaydi."""
    try:
        amount = Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    except (TypeError, ValueError, ArithmeticError):
        return f"{value} so'm"
    return f"{amount:,}".replace(",", " ") + " so'm"


def telegram_is_configured() -> bool:
    """Bot tokeni va chat ID si to'ldirilganmi?"""
    if getattr(settings, "TELEGRAM_DRY_RUN", False):
        return True
    return bool(settings.TELEGRAM_BOT_TOKEN and settings.TELEGRAM_CHAT_ID)


def build_order_message(cart, *, phone: str = "", note: str = "") -> str:
    """
    Savatdan Telegram uchun matn quradi (TZ dagi format bo'yicha).

    Foydalanuvchi kiritgan matn `escape()` qilinadi, chunki xabar HTML
    rejimida yuboriladi — aks holda `<b>` kabi belgilar buyurtmani buzadi.
    """
    items = list(cart.items.select_related("product"))
    username = escape(cart.user.username)

    header = ["📦 <b>Yangi buyurtma!</b>", f"👤 User: {username}", "🛍 <b>Mahsulotlar:</b>"]

    rows: list[str] = []
    hidden = 0
    for index, item in enumerate(items, start=1):
        row = (
            f"{index}) {escape(item.product.name)} — {item.quantity} dona "
            f"= {format_som(item.total)}"
        )
        # Xabar limitidan oshib ketmasligi uchun qatorlar sonini nazorat qilamiz.
        candidate_len = len("\n".join(header + rows + [row]))
        if candidate_len > TELEGRAM_MESSAGE_LIMIT:
            hidden += 1
            continue
        rows.append(row)

    if hidden:
        rows.append(f"... yana {hidden} ta mahsulot (limiti sabab qisqartirildi)")

    footer = [f"💳 <b>Umumiy: {format_som(cart.total_price)}</b>"]
    if phone:
        footer.append(f"📞 Telefon: {escape(phone)}")
    if note:
        footer.append(f"📝 Izoh: {escape(note)}")

    return "\n".join(header + rows + footer)


def send_telegram_message(text: str) -> None:
    """
    Xabarni Telegram guruhiga yuboradi.

    Xato bo'lsa `TelegramError` ko'tariladi — bu savatni yopmaslik uchun muhim:
    buyurtma haqiqatan yuborilgandan keyingina savat yopiladi.
    """
    if getattr(settings, "TELEGRAM_DRY_RUN", False):
        logger.warning("TELEGRAM_DRY_RUN yoqilgan — xabar yuborilmadi:\n%s", text)
        return

    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        raise TelegramError(
            "Telegram sozlamalari to'ldirilmagan. `.env` faylida "
            "TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID ni ko'rsating."
        )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    try:
        response = requests.post(url, json=payload, timeout=settings.TELEGRAM_TIMEOUT)
    except requests.RequestException as exc:
        logger.error("Telegram so'rovida xato: %s", exc)
        raise TelegramError(
            "Telegramga ulanib bo'lmadi. Internet aloqasini tekshiring."
        ) from exc

    if response.status_code != 200:
        logger.error(
            "Telegram API javobi %s: %s", response.status_code, response.text[:300]
        )
        raise TelegramError(
            "Telegram API xato qaytardi. Token va guruh ID sini tekshiring."
        )

    data = response.json()
    if not data.get("ok"):
        logger.error("Telegram javobi muvaffaqiyatsiz: %s", data)
        raise TelegramError(f"Telegram xatosi: {data.get('description', 'noma’lum xato')}")


def send_order(cart, *, phone: str = "", note: str = "") -> str:
    """Buyurtmani yuboradi va yuborilgan matnni qaytaradi."""
    message = build_order_message(cart, phone=phone, note=note)
    send_telegram_message(message)
    return message
