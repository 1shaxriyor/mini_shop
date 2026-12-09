"""Demo ma'lumotlar: kategoriyalar va mahsulotlar.

Loyihani tez ko'rish uchun:

    python manage.py seed_demo

Buyruq idempotent — qayta ishga tushirilsa dublikat yaratmaydi.
"""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from products.models import Category, Product

CATEGORIES = ["Telefonlar", "Noutbuklar", "Aksessuarlar", "Audio"]

PRODUCTS = [
    {
        "name": "iPhone 13 128GB",
        "price": Decimal("10000000"),
        "category": "Telefonlar",
        "description": "A15 Bionic protsessor, 6.1 dyuymli Super Retina XDR displey, "
        "128 GB xotira, ikki kamerali tizim. Rasmiy kafolat bilan.",
    },
    {
        "name": "Samsung Galaxy S23",
        "price": Decimal("8500000"),
        "category": "Telefonlar",
        "description": "Snapdragon 8 Gen 2, 8 GB RAM, 256 GB xotira, "
        "Dynamic AMOLED 2X displey va 50 MP kamera.",
    },
    {
        "name": "MacBook Air M2",
        "price": Decimal("14500000"),
        "category": "Noutbuklar",
        "description": "Apple M2 chip, 8 GB unified memory, 256 GB SSD, "
        "13.6 dyuymli Liquid Retina displey. Yengil va jimsiz ishlaydi.",
    },
    {
        "name": "Lenovo IdeaPad 5",
        "price": Decimal("6200000"),
        "category": "Noutbuklar",
        "description": "AMD Ryzen 5, 16 GB RAM, 512 GB SSD, 15.6 dyuymli Full HD IPS ekran. "
        "Ofis va o'qish uchun ideal.",
    },
    {
        "name": "AirPods 3",
        "price": Decimal("1200000"),
        "category": "Audio",
        "description": "Spatial Audio, ter va suvga chidamli, "
        "MagSafe quvvatlash korpusi bilan.",
    },
    {
        "name": "Sony WH-1000XM5",
        "price": Decimal("3800000"),
        "category": "Audio",
        "description": "Sanoatdagi eng yaxshi shovqin so'ndirish tizimlaridan biri, "
        "30 soatgacha batareya quvvati.",
    },
    {
        "name": "USB-C 65W tez zaryadlovchi",
        "price": Decimal("350000"),
        "category": "Aksessuarlar",
        "description": "GaN texnologiyasi, bir vaqtda uch qurilmani quvvatlaydi, "
        "noutbuk va telefon uchun mos.",
    },
    {
        "name": "Simsiz sichqoncha MX Master",
        "price": Decimal("950000"),
        "category": "Aksessuarlar",
        "description": "Ergonomik dizayn, 4000 DPI sensor, bir vaqtda uch qurilmaga ulanish.",
    },
]


class Command(BaseCommand):
    help = "Demo kategoriyalar va mahsulotlarni yaratadi (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Avval mavjud demo mahsulotlarni o'chirib, qaytadan yaratish",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            names = [item["name"] for item in PRODUCTS]
            deleted_count, _ = Product.objects.filter(name__in=names).delete()
            self.stdout.write(self.style.WARNING(f"--reset: {deleted_count} yozuv o'chirildi."))

        categories = {}
        created_categories = 0
        for name in CATEGORIES:
            category, created = Category.objects.get_or_create(name=name)
            categories[name] = category
            created_categories += int(created)

        created_products = 0
        for item in PRODUCTS:
            _, created = Product.objects.get_or_create(
                name=item["name"],
                defaults={
                    "price": item["price"],
                    "category": categories[item["category"]],
                    "description": item["description"],
                },
            )
            created_products += int(created)

        self.stdout.write(
            self.style.SUCCESS(
                f"Tayyor: {created_categories} yangi kategoriya, "
                f"{created_products} yangi mahsulot qo'shildi "
                f"(jami {Category.objects.count()} kategoriya, "
                f"{Product.objects.count()} mahsulot)."
            )
        )
