"""Mahsulot va kategoriya uchun DRF API.

Ruxsatlar:
  * GET/HEAD/OPTIONS — hammaga ochiq (login shart emas);
  * POST/PUT/PATCH/DELETE — faqat `role=admin` va faqat token bilan.
"""

from rest_framework import viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny

from accounts.permissions import IsAdminRoleOrReadOnly

from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    /api/products/          GET (lista), POST (admin)
    /api/products/<id>/     GET, PUT, PATCH, DELETE (yozish — admin)
    """

    serializer_class = ProductSerializer
    permission_classes = (IsAdminRoleOrReadOnly,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def get_queryset(self):
        queryset = Product.objects.select_related("category")
        params = self.request.query_params

        category = (params.get("category") or "").strip()
        if category.isdigit():
            queryset = queryset.filter(category_id=int(category))

        search = (params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(name__icontains=search)

        return queryset


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    /api/categories/        GET
    /api/categories/<id>/   GET
    """

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = (AllowAny,)
    # Kategoriyalar soni kam — sahifalash shart emas, oddiy ro'yxat qaytaramiz.
    pagination_class = None
