"""cart ilovasi URL'lari."""

from django.urls import path

from .views import cart_add, cart_buy, cart_detail, cart_remove, cart_update

app_name = "cart"

urlpatterns = [
    path("cart/", cart_detail, name="cart_detail"),
    path("cart/add/", cart_add, name="cart_add"),
    path("cart/buy/", cart_buy, name="cart_buy"),
    path("cart/item/<int:item_id>/update/", cart_update, name="cart_update"),
    path("cart/item/<int:item_id>/remove/", cart_remove, name="cart_remove"),
]
