"""Savat (Cart) va savat elementi (CartItem) modellari."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q, Sum

from products.models import Product


class Cart(models.Model):
    """
    Foydalanuvchi savati.

    Har bir faol (`is_active=True`) savat — bitta ochiq buyurtma. Buyurtma
    yuborilgach savat yopiladi (`is_active=False`) va o'sha foydalanuvchi uchun
    yangi bo'sh savat yaratiladi. Yopilgan savatlar tarix sifatida saqlanadi.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Foydalanuvchi",
        on_delete=models.CASCADE,
        related_name="carts",
    )
    is_active = models.BooleanField("Faol", default=True)
    created_at = models.DateTimeField("Yaratilgan vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Savat"
        verbose_name_plural = "Savatlar"
        ordering = ["-created_at"]
        constraints = [
            # Bir foydalanuvchida faqat bitta faol savat bo'lishi mumkin.
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(is_active=True),
                name="unique_active_cart_per_user",
            )
        ]

    def __str__(self) -> str:
        state = "faol" if self.is_active else "yopilgan"
        return f"#{self.pk} — {self.user} ({state})"

    # ------------------------------------------------------------------ #
    # Yordamchi metodlar
    # ------------------------------------------------------------------ #
    @classmethod
    def get_active(cls, user) -> "Cart":
        """Foydalanuvchining faol savatini qaytaradi, bo'lmasa yaratadi."""
        cart = cls.objects.filter(user=user, is_active=True).order_by("id").first()
        if cart is None:
            cart = cls.objects.create(user=user)
        return cart

    @property
    def total_price(self) -> Decimal:
        """Savatdagi barcha elementlarning jami summasi."""
        total = self.items.aggregate(total=Sum("total"))["total"]
        return total if total is not None else Decimal("0.00")

    @property
    def total_quantity(self) -> int:
        """Savatdagi mahsulotlarning umumiy soni (dona)."""
        quantity = self.items.aggregate(total=Sum("quantity"))["total"]
        return quantity or 0

    @property
    def is_empty(self) -> bool:
        return not self.items.exists()


class CartItem(models.Model):
    """
    Savatdagi bitta mahsulot qatori.

    `price` — savatga qo'shilgan paytdagi narx (snapshot), shuning uchun
    mahsulot narxi keyin o'zgarsa ham savatdagi summa o'zgarmaydi.
    `total` = `quantity` × `price` va `save()` ichida avtomatik hisoblanadi.
    """

    cart = models.ForeignKey(
        Cart,
        verbose_name="Savat",
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        verbose_name="Mahsulot",
        on_delete=models.PROTECT,
        related_name="cart_items",
    )
    quantity = models.PositiveIntegerField(
        "Miqdor",
        default=1,
        validators=[MinValueValidator(1)],
    )
    price = models.DecimalField("Narx (snapshot)", max_digits=12, decimal_places=2)
    total = models.DecimalField(
        "Jami",
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        editable=False,
    )

    class Meta:
        verbose_name = "Savat elementi"
        verbose_name_plural = "Savat elementlari"
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product"],
                name="unique_product_per_cart",
            )
        ]

    def __str__(self) -> str:
        return f"{self.product} × {self.quantity}"

    def save(self, *args, **kwargs):
        # Narx berilmagan bo'lsa, mahsulotning joriy narxi olinadi.
        if self.price is None:
            self.price = self.product.price
        self.total = Decimal(self.price) * Decimal(self.quantity)
        super().save(*args, **kwargs)
