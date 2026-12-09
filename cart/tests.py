"""cart ilovasi testlari: savat logikasi, Telegram va API."""

from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from accounts.models import User
from products.models import Category, Product

from .models import Cart, CartItem
from .services import CartError, add_to_cart, buy_cart
from .telegram import TelegramError, build_order_message, format_som


class CartBaseTestCase(TestCase):
    """Umumiy tayyorgarlik: mijoz, admin, kategoriya va mahsulotlar."""

    def setUp(self):
        self.client_user = User.objects.create_user(
            username="mijoz", password="Parol12345", role=User.Role.CLIENT
        )
        self.admin = User.objects.create_user(
            username="admin", password="Parol12345", role=User.Role.ADMIN
        )
        self.category = Category.objects.create(name="Telefonlar")
        self.iphone = Product.objects.create(
            name="iPhone 13",
            price=Decimal("10000000"),
            category=self.category,
        )
        self.airpods = Product.objects.create(
            name="Airpods 3",
            price=Decimal("1200000"),
            category=self.category,
        )


class CartModelTests(CartBaseTestCase):
    """Model darajasidagi hisob-kitoblar."""

    def test_total_is_quantity_times_price(self):
        cart = Cart.objects.create(user=self.client_user)
        item = CartItem.objects.create(
            cart=cart, product=self.iphone, quantity=2, price=Decimal("10000000")
        )
        self.assertEqual(item.total, Decimal("20000000.00"))

    def test_save_recalculates_total_and_keeps_price_snapshot(self):
        cart = Cart.objects.create(user=self.client_user)
        item = CartItem.objects.create(
            cart=cart, product=self.iphone, quantity=1, price=Decimal("10000000")
        )

        # Mahsulot narxi o'zgardi, lekin savatdagi narx snapshot bo'lib qoladi.
        self.iphone.price = Decimal("11000000")
        self.iphone.save()

        item.quantity = 3
        item.save()
        item.refresh_from_db()

        self.assertEqual(item.price, Decimal("10000000"))
        self.assertEqual(item.total, Decimal("30000000.00"))

    def test_cart_totals_aggregate_all_items(self):
        cart = Cart.objects.create(user=self.client_user)
        CartItem.objects.create(
            cart=cart, product=self.iphone, quantity=2, price=self.iphone.price
        )
        CartItem.objects.create(
            cart=cart, product=self.airpods, quantity=1, price=self.airpods.price
        )

        self.assertEqual(cart.total_price, Decimal("21200000.00"))
        self.assertEqual(cart.total_quantity, 3)
        self.assertFalse(cart.is_empty)

    def test_empty_cart(self):
        cart = Cart.objects.create(user=self.client_user)
        self.assertTrue(cart.is_empty)
        self.assertEqual(cart.total_price, Decimal("0.00"))
        self.assertEqual(cart.total_quantity, 0)

    def test_get_active_reuses_single_cart(self):
        first = Cart.get_active(self.client_user)
        second = Cart.get_active(self.client_user)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(Cart.objects.filter(user=self.client_user).count(), 1)


class AddToCartTests(CartBaseTestCase):
    """Savatga qo'shish qoidalari."""

    def test_add_creates_active_cart_and_item(self):
        item = add_to_cart(self.client_user, self.iphone, 2)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.price, self.iphone.price)
        self.assertEqual(item.total, Decimal("20000000.00"))
        self.assertEqual(Cart.objects.filter(user=self.client_user, is_active=True).count(), 1)

    def test_adding_same_product_increments_quantity(self):
        add_to_cart(self.client_user, self.iphone, 1)
        item = add_to_cart(self.client_user, self.iphone, 2)

        self.assertEqual(item.quantity, 3)
        self.assertEqual(CartItem.objects.filter(cart=item.cart).count(), 1)

    def test_quantity_must_be_positive(self):
        with self.assertRaises(CartError):
            add_to_cart(self.client_user, self.iphone, 0)

        with self.assertRaises(CartError):
            add_to_cart(self.client_user, self.iphone, -3)

    def test_quantity_upper_bound(self):
        with self.assertRaises(CartError):
            add_to_cart(self.client_user, self.iphone, 1000)

    def test_quantity_must_be_integer(self):
        with self.assertRaises(CartError):
            add_to_cart(self.client_user, self.iphone, "ko'p")

    def test_cart_add_view_requires_login(self):
        response = self.client.post(
            reverse("cart:cart_add"), {"product_id": self.iphone.pk, "quantity": 1}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)
        self.assertFalse(CartItem.objects.exists())

    def test_cart_add_view_adds_product(self):
        self.client.force_login(self.client_user)
        response = self.client.post(
            reverse("cart:cart_add"),
            {"product_id": self.iphone.pk, "quantity": 2},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        item = CartItem.objects.get()
        self.assertEqual(item.quantity, 2)
        self.assertIn(
            "Savatga qo'shildi: iPhone 13 — 2 dona.",
            [str(message) for message in response.context["messages"]],
        )

    def test_cart_view_shows_items_and_total(self):
        self.client.force_login(self.client_user)
        add_to_cart(self.client_user, self.iphone, 2)

        response = self.client.get(reverse("cart:cart_detail"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "iPhone 13")
        self.assertContains(response, "20 000 000")

    def test_remove_item(self):
        item = add_to_cart(self.client_user, self.iphone, 1)
        self.client.force_login(self.client_user)

        response = self.client.post(reverse("cart:cart_remove", args=[item.pk]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CartItem.objects.exists())

    def test_update_item_quantity(self):
        item = add_to_cart(self.client_user, self.iphone, 1)
        self.client.force_login(self.client_user)

        self.client.post(
            reverse("cart:cart_update", args=[item.pk]), {"quantity": 5}
        )
        item.refresh_from_db()
        self.assertEqual(item.quantity, 5)
        self.assertEqual(item.total, Decimal("50000000.00"))

    def test_cannot_modify_another_users_item(self):
        other_user = User.objects.create_user(
            username="boshqa", password="Parol12345", role=User.Role.CLIENT
        )
        foreign_item = add_to_cart(other_user, self.iphone, 1)

        self.client.force_login(self.client_user)
        response = self.client.post(
            reverse("cart:cart_update", args=[foreign_item.pk]), {"quantity": 9}
        )
        self.assertEqual(response.status_code, 404)


class TelegramMessageTests(CartBaseTestCase):
    """Xabar matni formati (tarmoqsiz)."""

    def test_format_som(self):
        self.assertEqual(format_som(Decimal("21200000.00")), "21 200 000 so'm")
        self.assertEqual(format_som(Decimal("1200000")), "1 200 000 so'm")
        self.assertEqual(format_som(0), "0 so'm")

    def test_message_matches_required_format(self):
        cart = Cart.objects.create(user=self.client_user)
        CartItem.objects.create(
            cart=cart, product=self.iphone, quantity=2, price=self.iphone.price
        )
        CartItem.objects.create(
            cart=cart, product=self.airpods, quantity=1, price=self.airpods.price
        )

        message = build_order_message(cart)
        lines = message.splitlines()

        self.assertIn("Yangi buyurtma", lines[0])
        self.assertEqual(lines[1], "👤 User: mijoz")
        self.assertIn("1) iPhone 13 — 2 dona = 20 000 000 so'm", lines)
        self.assertIn("2) Airpods 3 — 1 dona = 1 200 000 so'm", lines)
        self.assertEqual(lines[-1], "💳 <b>Umumiy: 21 200 000 so'm</b>")

    def test_message_escapes_html_in_names(self):
        evil = Product.objects.create(
            name="<b>Buzg'unchi</b>",
            price=Decimal("1000"),
            category=self.category,
        )
        cart = Cart.objects.create(user=self.client_user)
        CartItem.objects.create(cart=cart, product=evil, quantity=1, price=evil.price)

        message = build_order_message(cart)
        self.assertIn("&lt;b&gt;Buzg", message)
        self.assertNotIn("<b>Buzg", message)

    def test_message_includes_phone_and_note(self):
        cart = Cart.objects.create(user=self.client_user)
        CartItem.objects.create(
            cart=cart, product=self.iphone, quantity=1, price=self.iphone.price
        )
        message = build_order_message(cart, phone="+998901234567", note="Toshkent")
        self.assertIn("+998901234567", message)
        self.assertIn("Toshkent", message)


class BuyFlowTests(CartBaseTestCase):
    """"Sotib olish" tugmasi: Telegram + savat holati."""

    def _add_items(self):
        add_to_cart(self.client_user, self.iphone, 2)
        add_to_cart(self.client_user, self.airpods, 1)

    @patch("cart.services.send_order", return_value="<xabar yuborildi>")
    def test_buy_closes_cart_and_creates_new_empty_cart(self, mocked_send):
        self._add_items()
        old_cart = Cart.get_active(self.client_user)

        closed, new_cart, message = buy_cart(self.client_user)

        self.assertEqual(closed.pk, old_cart.pk)
        self.assertFalse(closed.is_active)
        self.assertTrue(new_cart.is_active)
        self.assertNotEqual(new_cart.pk, closed.pk)
        self.assertEqual(new_cart.total_price, Decimal("0.00"))
        self.assertEqual(message, "<xabar yuborildi>")
        mocked_send.assert_called_once()

        # Eski savat tarix sifatida saqlanadi
        self.assertEqual(CartItem.objects.filter(cart=closed).count(), 2)
        self.assertEqual(closed.total_price, Decimal("21200000.00"))

    @patch("cart.services.send_order", return_value="ok")
    def test_buy_with_empty_cart_raises(self, mocked_send):
        with self.assertRaises(CartError):
            buy_cart(self.client_user)
        mocked_send.assert_not_called()

    @patch(
        "cart.services.send_order",
        side_effect=TelegramError("Telegramga ulanib bo'lmadi."),
    )
    def test_buy_keeps_cart_active_when_telegram_fails(self, _mocked):
        self._add_items()
        cart = Cart.get_active(self.client_user)

        with self.assertRaises(CartError):
            buy_cart(self.client_user)

        cart.refresh_from_db()
        self.assertTrue(cart.is_active)
        self.assertEqual(Cart.objects.filter(user=self.client_user).count(), 1)
        self.assertEqual(cart.items.count(), 2)

    @patch("cart.services.send_order", return_value="ok")
    def test_buy_view_end_to_end(self, _mocked):
        self._add_items()
        self.client.force_login(self.client_user)

        response = self.client.post(reverse("cart:cart_buy"), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Buyurtma qabul qilindi")

        self.assertEqual(
            Cart.objects.filter(user=self.client_user, is_active=True).count(), 1
        )
        self.assertEqual(
            Cart.objects.filter(user=self.client_user, is_active=False).count(), 1
        )

    @patch(
        "cart.services.send_order",
        side_effect=TelegramError("Sozlamalar to'ldirilmagan."),
    )
    def test_buy_view_shows_error_and_keeps_items(self, _mocked):
        self._add_items()
        self.client.force_login(self.client_user)

        response = self.client.post(reverse("cart:cart_buy"), follow=True)
        self.assertIn(
            "Sozlamalar to'ldirilmagan.",
            [str(message) for message in response.context["messages"]],
        )
        self.assertEqual(CartItem.objects.filter(cart__is_active=True).count(), 2)

    @patch("cart.services.send_order", return_value="ok")
    def test_buy_requires_post(self, _mocked):
        self._add_items()
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("cart:cart_buy"))
        self.assertEqual(response.status_code, 405)


class CartAPITests(CartBaseTestCase):
    """DRF savat endpoint'lari."""

    def setUp(self):
        super().setUp()
        self.token = Token.objects.create(user=self.client_user)
        self.admin_token = Token.objects.create(user=self.admin)
        self.api = APIClient()

    def test_cart_requires_token(self):
        response = self.api.get("/api/cart/")
        self.assertIn(response.status_code, (401, 403))

    def test_admin_cannot_use_cart_api(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.admin_token.key}")
        response = self.api.get("/api/cart/")
        self.assertEqual(response.status_code, 403)

    def test_get_cart_returns_empty_cart(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.api.get("/api/cart/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["items"], [])
        self.assertEqual(Decimal(response.data["total_price"]), Decimal("0.00"))

    def test_add_to_cart_via_api(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.api.post(
            "/api/cart/add/",
            {"product_id": self.iphone.pk, "quantity": 2},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["quantity"], 2)
        self.assertEqual(Decimal(response.data["items"][0]["total"]), Decimal("20000000"))

    def test_add_with_unknown_product_returns_400(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.api.post(
            "/api/cart/add/", {"product_id": 999999, "quantity": 1}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_add_with_invalid_quantity_returns_400(self):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.api.post(
            "/api/cart/add/", {"product_id": self.iphone.pk, "quantity": 0}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    @patch("cart.services.send_order", return_value="<xabar>")
    def test_buy_via_api(self, mocked_send):
        add_to_cart(self.client_user, self.iphone, 1)
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

        response = self.api.post("/api/cart/buy/", {}, format="json")

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["order_message"], "<xabar>")
        self.assertEqual(response.data["cart"]["items"], [])
        self.assertTrue(response.data["detail"].startswith("Buyurtma qabul qilindi"))
        mocked_send.assert_called_once()

    @patch("cart.services.send_order", return_value="ok")
    def test_buy_empty_cart_via_api_returns_400(self, _mocked):
        self.api.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.api.post("/api/cart/buy/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("bo'sh", response.data["detail"])
