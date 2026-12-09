"""Mahsulot sahifalari va admin panel (Django Admin o'rniga)."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import admin_required

from .forms import CategoryForm, ProductForm
from .models import Category, Product

PRODUCTS_PER_PAGE = 12


# --------------------------------------------------------------------------- #
# Mijoz uchun sahifalar
# --------------------------------------------------------------------------- #
def home(request):
    """Bosh sahifa: mahsulotlar listi + kategoriya filtri + qidiruv."""
    products = Product.objects.select_related("category")

    query = (request.GET.get("q") or "").strip()
    category_param = (request.GET.get("category") or "").strip()

    if query:
        products = products.filter(name__icontains=query)

    selected_category = None
    if category_param.isdigit():
        selected_category = Category.objects.filter(pk=int(category_param)).first()
        if selected_category is not None:
            products = products.filter(category=selected_category)

    paginator = Paginator(products, PRODUCTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "products/home.html",
        {
            "page_obj": page_obj,
            "products": page_obj.object_list,
            "categories": Category.objects.all(),
            "selected_category": selected_category,
            "query": query,
            "title": "Mahsulotlar",
        },
    )


def product_detail(request, pk: int):
    """Bitta mahsulot haqida to'liq ma'lumot."""
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    return render(
        request,
        "products/detail.html",
        {
            "product": product,
            "similar_products": product.similar_products(),
            "title": product.name,
        },
    )


# --------------------------------------------------------------------------- #
# Admin panel — faqat `role=admin`
# --------------------------------------------------------------------------- #
@admin_required
def admin_product_list(request):
    """Admin panel: mahsulotlar ro'yxati."""
    products = Product.objects.select_related("category")
    query = (request.GET.get("q") or "").strip()
    if query:
        products = products.filter(name__icontains=query)

    paginator = Paginator(products, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "products/admin_product_list.html",
        {
            "page_obj": page_obj,
            "products": page_obj.object_list,
            "query": query,
            "product_count": Product.objects.count(),
            "category_count": Category.objects.count(),
            "title": "Admin panel — mahsulotlar",
        },
    )


@admin_required
def admin_product_create(request):
    """Yangi mahsulot qo'shish."""
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        messages.success(request, f"Mahsulot qo'shildi: {product.name}")
        return redirect("products:admin_product_list")

    if request.method == "POST":
        messages.error(request, "Formada xatolar bor, iltimos tekshiring.")

    return render(
        request,
        "products/admin_product_form.html",
        {"form": form, "title": "Yangi mahsulot", "mode": "create"},
    )


@admin_required
def admin_product_edit(request, pk: int):
    """Mavjud mahsulotni tahrirlash."""
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Mahsulot yangilandi: {product.name}")
        return redirect("products:admin_product_list")

    if request.method == "POST":
        messages.error(request, "Formada xatolar bor, iltimos tekshiring.")

    return render(
        request,
        "products/admin_product_form.html",
        {"form": form, "product": product, "title": f"Tahrirlash — {product.name}", "mode": "edit"},
    )


@admin_required
@require_POST
def admin_product_delete(request, pk: int):
    """Mahsulotni o'chirish (faqat POST)."""
    product = get_object_or_404(Product, pk=pk)
    name = product.name

    if product.cart_items.exists():
        # Savatda/tarixda mavjud mahsulot CASCADE bilan o'chirilmaydi —
        # buyurtmalar tarixi buzilib ketmasligi uchun.
        messages.error(
            request,
            f'"{name}" o\'chirilmadi: bu mahsulot savat yoki buyurtmalar tarixida mavjud.',
        )
        return redirect("products:admin_product_list")

    product.delete()
    messages.success(request, f'Mahsulot o\'chirildi: "{name}"')
    return redirect("products:admin_product_list")


@admin_required
def admin_category_list(request):
    """Kategoriyalar ro'yxati va qo'shish formasi."""
    form = CategoryForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        category = form.save()
        messages.success(request, f"Kategoriya qo'shildi: {category.name}")
        return redirect("products:admin_category_list")

    if request.method == "POST":
        messages.error(request, "Kategoriya nomini to'g'ri kiriting.")

    categories = Category.objects.annotate(product_total=Count("products"))
    return render(
        request,
        "products/admin_category_list.html",
        {
            "form": form,
            "categories": categories,
            "title": "Admin panel — kategoriyalar",
        },
    )


@admin_required
@require_POST
def admin_category_delete(request, pk: int):
    """Kategoriyani o'chirish (ichida mahsulot bo'lsa — bloklanadi)."""
    category = get_object_or_404(Category, pk=pk)
    name = category.name

    try:
        category.delete()
    except ProtectedError:
        messages.error(
            request,
            f'"{name}" kategoriyasini o\'chirib bo\'lmaydi: ichida mahsulotlar bor. '
            "Avval mahsulotlarni boshqa kategoriyaga o'tkazing.",
        )
    else:
        messages.success(request, f'Kategoriya o\'chirildi: "{name}"')

    return redirect("products:admin_category_list")
