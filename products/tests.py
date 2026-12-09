"""products ilovasi testlari: sahifalar, admin panel va API."""

from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from accounts.models import User
from cart.models import Cart, CartItem

from .models import Category, Product


def make_category(name: str = "Telefonlar") -> Category:
    return Category.objects.create(name=name)


def make_product(category: Category, name: str = "iPhone 13", price: str = "10000000") -> Product:
    return Product.objects.create(
        name=name,
        price=Decimal(price),
        category=category,
        description="Test mahsuloti tavsifi",
    )


class ProductPageTests(TestCase):
    """Mijoz uchun sahifalar."""

    def setUp(self):
        self.phones = make_category("Telefonlar")
        self.laptops = make_category("Noutbuklar")
        self.iphone = make_product(self.phones, "iPhone 13", "10000000")
        self.macbook = make_product(self.laptops, "MacBook Air", "14500000")

    def test_home_lists_all_products(self):
        response = self.client.get(reverse("products:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "iPhone 13")
        self.assertContains(response, "MacBook Air")
        self.assertEqual(response.context["page_obj"].paginator.count, 2)

    def test_home_filters_by_category(self):
        response = self.client.get(
            reverse("products:home"), {"category": self.phones.pk}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "iPhone 13")
        self.assertNotContains(response, "MacBook Air")

    def test_home_search_by_name(self):
        response = self.client.get(reverse("products:home"), {"q": "macbook"})
        self.assertContains(response, "MacBook Air")
        self.assertNotContains(response, "iPhone 13")

    def test_home_search_is_case_insensitive_and_shows_empty_state(self):
        response = self.client.get(reverse("products:home"), {"q": "topilmadi"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mahsulot topilmadi")

    def test_product_detail_page(self):
        response = self.client.get(
            reverse("products:product_detail", args=[self.iphone.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "iPhone 13")
        self.assertContains(response, "10 000 000")
        self.assertContains(response, "Test mahsuloti tavsifi")

    def test_product_detail_shows_similar_products(self):
        response = self.client.get(
            reverse("products:product_detail", args=[self.iphone.pk])
        )
        self.assertIn("similar_products", response.context)

    def test_product_detail_404_for_missing(self):
        response = self.client.get(
            reverse("products:product_detail", args=[999999])
        )
        self.assertEqual(response.status_code, 404)

    def test_home_shows_login_link_for_anonymous(self):
        response = self.client.get(reverse("products:home"))
        self.assertContains(response, "Kirish")


class AdminPanelTests(TestCase):
    """Django Admin o'rniga yozilgan maxsus panel."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", password="Parol12345", role=User.Role.ADMIN
        )
        self.client_user = User.objects.create_user(
            username="mijoz", password="Parol12345", role=User.Role.CLIENT
        )
        self.category = make_category()

    def test_admin_can_open_panel(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("products:admin_product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Admin panel")

    def test_client_cannot_open_panel(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("products:admin_product_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_creates_product(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("products:admin_product_create"),
            {
                "name": "Samsung S23",
                "price": "8500000",
                "category": self.category.pk,
                "description": "Yangi telefon",
            },
        )
        self.assertRedirects(response, reverse("products:admin_product_list"))
        product = Product.objects.get(name="Samsung S23")
        self.assertEqual(product.price, Decimal("8500000"))
        self.assertEqual(product.category, self.category)

    def test_admin_create_rejects_invalid_price(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("products:admin_product_create"),
            {
                "name": "Buzuq",
                "price": "-5",
                "category": self.category.pk,
                "description": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(name="Buzuq").exists())

    def test_admin_edits_product(self):
        product = make_product(self.category)
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("products:admin_product_edit", args=[product.pk]),
            {
                "name": "iPhone 13 Pro",
                "price": "11000000",
                "category": self.category.pk,
                "description": "Yangilangan",
            },
        )
        self.assertRedirects(response, reverse("products:admin_product_list"))
        product.refresh_from_db()
        self.assertEqual(product.name, "iPhone 13 Pro")
        self.assertEqual(product.price, Decimal("11000000"))

    def test_admin_deletes_product(self):
        product = make_product(self.category)
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("products:admin_product_delete", args=[product.pk])
        )
        self.assertRedirects(response, reverse("products:admin_product_list"))
        self.assertFalse(Product.objects.filter(pk=product.pk).exists())

    def test_delete_requires_post(self):
        product = make_product(self.category)
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("products:admin_product_delete", args=[product.pk])
        )
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())

    def test_product_in_cart_cannot_be_deleted(self):
        product = make_product(self.category)
        cart = Cart.objects.create(user=self.client_user)
        CartItem.objects.create(
            cart=cart, product=product, quantity=1, price=product.price
        )

        self.client.force_login(self.admin)
        self.client.post(reverse("products:admin_product_delete", args=[product.pk]))
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())

    def test_admin_adds_category(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("products:admin_category_list"), {"name": "Audio"}
        )
        self.assertRedirects(response, reverse("products:admin_category_list"))
        self.assertTrue(Category.objects.filter(name="Audio").exists())

    def test_category_delete_blocked_when_products_exist(self):
        make_product(self.category)
        self.client.force_login(self.admin)
        self.client.post(
            reverse("products:admin_category_delete", args=[self.category.pk])
        )
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())

    def test_empty_category_can_be_deleted(self):
        empty = make_category("Bo'sh")
        self.client.force_login(self.admin)
        self.client.post(reverse("products:admin_category_delete", args=[empty.pk]))
        self.assertFalse(Category.objects.filter(pk=empty.pk).exists())


class ProductAPITests(TestCase):
    """DRF endpoint'lari va ruxsatlar."""

    def setUp(self):
        self.category = make_category()
        self.product = make_product(self.category)
        self.admin = User.objects.create_user(
            username="api_admin", password="Parol12345", role=User.Role.ADMIN
        )
        self.client_user = User.objects.create_user(
            username="api_client", password="Parol12345", role=User.Role.CLIENT
        )
        self.admin_token = Token.objects.create(user=self.admin)
        self.client_token = Token.objects.create(user=self.client_user)
        self.api = APIClient()

    def _auth(self, token) -> None:
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_list_is_public(self):
        response = self.api.get("/api/products/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "iPhone 13")

    def test_detail_is_public(self):
        response = self.api.get(f"/api/products/{self.product.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["category_name"], self.category.name)

    def test_search_and_category_filter(self):
        other = make_category("Audio")
        make_product(other, "AirPods 3", "1200000")

        response = self.api.get("/api/products/", {"search": "airpods"})
        self.assertEqual(response.data["count"], 1)

        response = self.api.get("/api/products/", {"category": self.category.pk})
        self.assertEqual(response.data["count"], 1)

    def test_create_requires_token(self):
        response = self.api.post(
            "/api/products/",
            {"name": "Yangi", "price": "1000", "category": self.category.pk},
            format="json",
        )
        self.assertIn(response.status_code, (401, 403))
        self.assertFalse(Product.objects.filter(name="Yangi").exists())

    def test_client_cannot_create_product(self):
        self._auth(self.client_token)
        response = self.api.post(
            "/api/products/",
            {"name": "Yangi", "price": "1000", "category": self.category.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_creates_product(self):
        self._auth(self.admin_token)
        response = self.api.post(
            "/api/products/",
            {
                "name": "Yangi telefon",
                "price": "5000000",
                "category": self.category.pk,
                "description": "API orqali",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(Product.objects.filter(name="Yangi telefon").exists())

    def test_admin_patches_product(self):
        self._auth(self.admin_token)
        response = self.api.patch(
            f"/api/products/{self.product.pk}/",
            {"price": "9900000"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.product.refresh_from_db()
        self.assertEqual(self.product.price, Decimal("9900000"))

    def test_admin_deletes_product(self):
        self._auth(self.admin_token)
        response = self.api.delete(f"/api/products/{self.product.pk}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())

    def test_categories_list_is_public(self):
        response = self.api.get("/api/categories/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[0]["name"], self.category.name)
        self.assertEqual(response.data[0]["product_count"], 1)
