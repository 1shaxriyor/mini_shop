"""Savat uchun DRF API endpoint'lari.

Hammasi token autentifikatsiyasini talab qiladi va faqat `role=client`
foydalanuvchilarga ochiq.
"""

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsClientRole

from .models import Cart
from .serializers import CartAddSerializer, CartBuySerializer, CartSerializer
from .services import CartError, add_to_cart, buy_cart
from .telegram import format_som


class CartAPIView(APIView):
    """GET /api/cart/ — joriy faol savat."""

    permission_classes = (IsClientRole,)

    def get(self, request):
        cart = Cart.get_active(request.user)
        return Response(CartSerializer(cart, context={"request": request}).data)


class CartAddAPIView(APIView):
    """POST /api/cart/add/ — savatga mahsulot qo'shish."""

    permission_classes = (IsClientRole,)

    def post(self, request):
        serializer = CartAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product = serializer.validated_data["product"]
        quantity = serializer.validated_data.get("quantity", 1)

        try:
            item = add_to_cart(request.user, product, quantity)
        except CartError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        cart = item.cart
        return Response(
            CartSerializer(cart, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class CartBuyAPIView(APIView):
    """POST /api/cart/buy/ — buyurtmani Telegramga yuborish."""

    permission_classes = (IsClientRole,)

    def post(self, request):
        serializer = CartBuySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            closed_cart, new_cart, message = buy_cart(
                request.user,
                phone=serializer.validated_data.get("phone", ""),
                note=serializer.validated_data.get("note", ""),
            )
        except CartError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "detail": "Buyurtma qabul qilindi va Telegram guruhiga yuborildi.",
                "order_id": closed_cart.pk,
                "total": str(closed_cart.total_price),
                "total_display": format_som(closed_cart.total_price),
                "order_message": message,
                "cart": CartSerializer(new_cart, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )
