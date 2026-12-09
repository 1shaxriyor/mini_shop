"""Foydalanuvchi modeli — rolga asoslangan (admin / client)."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Loyiha uchun kengaytirilgan foydalanuvchi.

    `role` maydoni butun tizimning ruxsatlarini belgilaydi:
      * admin  — mahsulot/kategoriya qo'shadi, tahrirlaydi, o'chiradi;
      * client — mahsulotlarni ko'radi, savatga qo'shadi, buyurtma beradi.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        CLIENT = "client", "Client"

    role = models.CharField(
        max_length=16,
        choices=Role.choices,
        default=Role.CLIENT,
        verbose_name="Rol",
    )

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"

    @property
    def is_admin_role(self) -> bool:
        """Foydalanuvchi admin rolidami?"""
        return self.role == self.Role.ADMIN

    @property
    def is_client_role(self) -> bool:
        """Foydalanuvchi mijoz rolidami?"""
        return self.role == self.Role.CLIENT

    @property
    def display_name(self) -> str:
        """Sarlavhalarda ko'rsatiladigan ism."""
        return self.get_full_name() or self.username

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"
