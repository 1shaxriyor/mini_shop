"""DRF serializerlari — savat."""

from rest_framework import serializers

from products.models import Product

from .models import Cart, CartItem


class CartItemSerializer(serializers.ModelSerializer):
    """Savatdagi bitta qator."""

    product_id = serializers.IntegerField(source="product.id", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_image = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = (
            "id",
            "product_id",
            "product_name",
            "product_image",
            "quantity",
            "price",
            "total",
        )
        read_only_fields = fields

    def get_product_image(self, obj) -> str | None:
        if not obj.product.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.product.image.url) if request else obj.product.image.url


class CartSerializer(serializers.ModelSerializer):
    """Savat: elementlar ro'yxati va jami summa."""

    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = Cart
        fields = ("id", "is_active", "created_at", "items", "total_quantity", "total_price")
        read_only_fields = fields


class CartAddSerializer(serializers.Serializer):
    """POST /api/cart/add/ uchun kirish ma'lumoti."""

    product_id = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        source="product",
        error_messages={"does_not_exist": "Bunday mahsulot topilmadi."},
    )
    quantity = serializers.IntegerField(min_value=1, default=1, required=False)


class CartBuySerializer(serializers.Serializer):
    """POST /api/cart/buy/ uchun kirish ma'lumoti."""

    phone = serializers.CharField(max_length=32, required=False, allow_blank=True, default="")
    note = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
