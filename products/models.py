"""Kategoriya va mahsulot modellari."""

from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


def validate_image_size(image) -> None:
    """Yuklangan rasm hajmini cheklaydi (settings.MAX_IMAGE_UPLOAD_BYTES)."""
    limit = getattr(settings, "MAX_IMAGE_UPLOAD_BYTES", 5 * 1024 * 1024)
    if image and getattr(image, "size", 0) > limit:
        raise ValidationError(
            f"Rasm hajmi {limit // (1024 * 1024)} MB dan oshmasligi kerak."
        )


class Category(models.Model):
    """Mahsulot kategoriyasi."""

    name = models.CharField("Nomi", max_length=120, unique=True)
    created_at = models.DateTimeField("Qo'shilgan vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Sotuvdagi mahsulot."""

    name = models.CharField("Nomi", max_length=200)
    price = models.DecimalField(
        "Narx",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    image = models.ImageField(
        "Rasm",
        upload_to="products/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_image_size],
    )
    description = models.TextField("Tavsif", blank=True)
    category = models.ForeignKey(
        Category,
        verbose_name="Kategoriya",
        on_delete=models.PROTECT,
        related_name="products",
    )
    created_at = models.DateTimeField("Qo'shilgan vaqt", auto_now_add=True)

    class Meta:
        verbose_name = "Mahsulot"
        verbose_name_plural = "Mahsulotlar"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name

    @property
    def short_description(self) -> str:
        """Kartochkada ko'rsatiladigan qisqa tavsif."""
        text = (self.description or "").strip()
        if len(text) <= 90:
            return text
        return text[:87].rstrip() + "..."

    def similar_products(self, limit: int = 4):
        """Bir kategoriyadagi boshqa mahsulotlar."""
        return (
            Product.objects.filter(category=self.category)
            .exclude(pk=self.pk)
            .select_related("category")[:limit]
        )
