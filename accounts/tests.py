"""accounts ilovasi testlari: rol, ro'yxatdan o'tish, kirish, ruxsatlar."""

from django.test import TestCase
from django.urls import reverse

from .models import User


class UserModelTests(TestCase):
    """Custom User modeli."""

    def test_default_role_is_client(self):
        user = User.objects.create_user(username="mijoz", password="Parol12345")
        self.assertEqual(user.role, User.Role.CLIENT)
        self.assertTrue(user.is_client_role)
        self.assertFalse(user.is_admin_role)

    def test_admin_role_helpers(self):
        user = User.objects.create_user(
            username="bosh", password="Parol12345", role=User.Role.ADMIN
        )
        self.assertTrue(user.is_admin_role)
        self.assertFalse(user.is_client_role)

    def test_str_shows_role(self):
        user = User.objects.create_user(
            username="ali", password="Parol12345", role=User.Role.ADMIN
        )
        self.assertIn("ali", str(user))
        self.assertIn("Admin", str(user))

    def test_display_name_falls_back_to_username(self):
        user = User.objects.create_user(username="nodata", password="Parol12345")
        self.assertEqual(user.display_name, "nodata")

        user.first_name = "Ali"
        user.last_name = "Valiyev"
        self.assertEqual(user.display_name, "Ali Valiyev")


class RegisterViewTests(TestCase):
    """Ro'yxatdan o'tish sahifasi."""

    def test_register_creates_client_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "yangi",
                "first_name": "Ali",
                "last_name": "Valiyev",
                "email": "ali@example.com",
                "password1": "SuperSecret123",
                "password2": "SuperSecret123",
            },
            follow=True,
        )

        user = User.objects.get(username="yangi")
        self.assertEqual(user.role, User.Role.CLIENT)
        self.assertEqual(user.email, "ali@example.com")
        self.assertEqual(response.status_code, 200)
        # Foydalanuvchi tizimga kirgan bo'lishi kerak
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        # Muvaffaqiyatli ro'yxatdan o'tgach bosh sahifaga yo'naltiriladi
        self.assertEqual(response.redirect_chain, [(reverse("products:home"), 302)])

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user(
            username="eski", password="Parol12345", email="ali@example.com"
        )
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "boshqa",
                "email": "ali@example.com",
                "password1": "SuperSecret123",
                "password2": "SuperSecret123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"], "email", "Bu email allaqachon ro'yxatdan o'tgan."
        )
        self.assertFalse(User.objects.filter(username="boshqa").exists())

    def test_register_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "xato",
                "password1": "SuperSecret123",
                "password2": "BoshqaParol123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="xato").exists())

    def test_authenticated_user_is_redirected_from_register(self):
        user = User.objects.create_user(username="kirgan", password="Parol12345")
        self.client.force_login(user)
        response = self.client.get(reverse("accounts:register"))
        self.assertRedirects(response, reverse("products:home"))


class LoginViewTests(TestCase):
    """Rolga qarab yo'naltirish."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin1", password="Parol12345", role=User.Role.ADMIN
        )
        self.client_user = User.objects.create_user(
            username="client1", password="Parol12345", role=User.Role.CLIENT
        )

    def test_admin_redirected_to_admin_panel(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "admin1", "password": "Parol12345"}
        )
        self.assertRedirects(response, reverse("products:admin_product_list"))

    def test_client_redirected_to_home(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "client1", "password": "Parol12345"}
        )
        self.assertRedirects(response, reverse("products:home"))

    def test_wrong_password_shows_error(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "client1", "password": "notogri"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_logout_requires_post(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 405)

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("products:home"))
        self.assertNotIn("_auth_user_id", self.client.session)


class RoleAccessTests(TestCase):
    """`admin_required` va `client_required` dekoratorlari."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin2", password="Parol12345", role=User.Role.ADMIN
        )
        self.client_user = User.objects.create_user(
            username="client2", password="Parol12345", role=User.Role.CLIENT
        )

    def test_admin_panel_anonymous_redirected_to_login(self):
        response = self.client.get(reverse("products:admin_product_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_admin_panel_forbidden_for_client_role(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("products:admin_product_list"))
        self.assertEqual(response.status_code, 403)

    def test_admin_panel_allowed_for_admin_role(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("products:admin_product_list"))
        self.assertEqual(response.status_code, 200)

    def test_cart_forbidden_for_admin_role(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("cart:cart_detail"))
        self.assertEqual(response.status_code, 403)

    def test_cart_allowed_for_client_role(self):
        self.client.force_login(self.client_user)
        response = self.client.get(reverse("cart:cart_detail"))
        self.assertEqual(response.status_code, 200)
