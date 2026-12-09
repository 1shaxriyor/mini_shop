"""products ilovasi URL'lari."""

from django.urls import path

from . import views

app_name = "products"

urlpatterns = [
    # Mijoz sahifalari
    path("", views.home, name="home"),
    path("product/<int:pk>/", views.product_detail, name="product_detail"),
    # Admin panel (Django Admin emas — alohida UI)
    path("admin/products/", views.admin_product_list, name="admin_product_list"),
    path("admin/products/create/", views.admin_product_create, name="admin_product_create"),
    path("admin/products/<int:pk>/edit/", views.admin_product_edit, name="admin_product_edit"),
    path("admin/products/<int:pk>/delete/", views.admin_product_delete, name="admin_product_delete"),
    path("admin/categories/", views.admin_category_list, name="admin_category_list"),
    path(
        "admin/categories/<int:pk>/delete/",
        views.admin_category_delete,
        name="admin_category_delete",
    ),
]
