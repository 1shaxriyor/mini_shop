"""Mahsulot va kategoriya formlari (admin panel uchun)."""

from django import forms

from .models import Category, Product


class BootstrapModelForm(forms.ModelForm):
    """ModelForm maydonlariga Bootstrap klasslarini qo'shadi."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault("class", "form-select")
            elif isinstance(widget, (forms.ClearableFileInput, forms.FileInput)):
                widget.attrs.setdefault("class", "form-control")
            else:
                widget.attrs.setdefault("class", "form-control")
            if field.required:
                widget.attrs.setdefault("required", "required")


class ProductForm(BootstrapModelForm):
    """Mahsulot qo'shish / tahrirlash formasi."""

    class Meta:
        model = Product
        fields = ("name", "price", "category", "image", "description")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Masalan: iPhone 13 128GB"}),
            "price": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Mahsulot haqida to'liq ma'lumot"}
            ),
        }
        labels = {
            "name": "Mahsulot nomi",
            "price": "Narx (so'm)",
            "category": "Kategoriya",
            "image": "Rasm",
            "description": "Tavsif",
        }
        help_texts = {
            "image": "Ixtiyoriy. 5 MB gacha rasm yuklash mumkin.",
        }


class CategoryForm(BootstrapModelForm):
    """Kategoriya qo'shish formasi."""

    class Meta:
        model = Category
        fields = ("name",)
        labels = {"name": "Kategoriya nomi"}
        widgets = {"name": forms.TextInput(attrs={"placeholder": "Masalan: Telefonlar"})}
