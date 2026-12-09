"""Savat sahifasi formlari."""

from django import forms


class CartAddForm(forms.Form):
    """Bosh sahifa va detal sahifasidan savatga qo'shish."""

    product_id = forms.IntegerField(min_value=1)
    quantity = forms.IntegerField(min_value=1, initial=1, required=False)
    next = forms.CharField(required=False, widget=forms.HiddenInput)


class QuantityForm(forms.Form):
    """Savatdagi mahsulot miqdorini o'zgartirish."""

    quantity = forms.IntegerField(min_value=1, initial=1)


class CheckoutForm(forms.Form):
    """
    Buyurtma uchun ixtiyoriy qo'shimcha ma'lumot.

    TZ bo'yicha majburiy emas — lekin Telegram xabariga foydali ma'lumot
    qo'shadi (telefon, manzil).
    """

    phone = forms.CharField(
        label="Telefon raqam",
        required=False,
        max_length=32,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+998 90 123 45 67"}),
    )
    note = forms.CharField(
        label="Izoh",
        required=False,
        max_length=500,
        widget=forms.Textarea(
            attrs={"class": "form-control", "rows": 2, "placeholder": "Manzil yoki izoh"}
        ),
    )
