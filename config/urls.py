"""Loyihaning asosiy URL konfiguratsiyasi."""

from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from cart.api import CartAddAPIView, CartAPIView, CartBuyAPIView
from products.api import CategoryViewSet, ProductViewSet

router = DefaultRouter()
router.register("products", ProductViewSet, basename="product")
router.register("categories", CategoryViewSet, basename="category")

urlpatterns = [
    # HTML sahifalar (products ichida admin panel ham bor)
    path("", include("products.urls")),
    path("", include("cart.urls")),
    path("", include("accounts.urls")),
    # DRF API
    path("api/auth/token/", obtain_auth_token, name="api-token"),
    path("api/cart/", CartAPIView.as_view(), name="api-cart"),
    path("api/cart/add/", CartAddAPIView.as_view(), name="api-cart-add"),
    path("api/cart/buy/", CartBuyAPIView.as_view(), name="api-cart-buy"),
    path("api/", include(router.urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
