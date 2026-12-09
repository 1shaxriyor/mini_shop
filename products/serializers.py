"""DRF serializerlari — mahsulot va kategoriya."""

from rest_framework import serializers

from .models import Category, Product


class CategorySerializer(serializers.ModelSerializer):
    """Kategoriya + ichidagi mahsulotlar soni."""

    product_count = serializers.IntegerField(source="products.count", read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "product_count", "created_at")
        read_only_fields = ("id", "created_at")


class ProductSerializer(serializers.ModelSerializer):
    """Mahsulot serializeri (o'qish va yozish uchun bitta klass)."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "price",
            "image",
            "image_url",
            "description",
            "category",
            "category_name",
            "created_at",
        )
        read_only_fields = ("id", "created_at")
        extra_kwargs = {
            "image": {"required": False, "allow_null": True},
            "description": {"required": False, "allow_blank": True},
        }

    def get_image_url(self, obj) -> str | None:
        """Rasmning to'liq URL manzili."""
        if not obj.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url

    def validate_price(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("Narx 0 dan katta bo'lishi kerak.")
        return value

    def validate_name(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Nomi kamida 2 belgidan iborat bo'lishi kerak.")
        return value
