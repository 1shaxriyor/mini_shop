"""Admin rolidagi foydalanuvchi yaratish.

Django Admin ishlatilmagani uchun birinchi admin shu buyruq bilan yaratiladi:

    python manage.py create_admin --username admin --password StrongPass123
"""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User


class Command(BaseCommand):
    help = "Admin rolidagi foydalanuvchi yaratadi yoki mavjudini yangilaydi."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Foydalanuvchi nomi")
        parser.add_argument("--password", required=True, help="Parol")
        parser.add_argument("--email", default="", help="Email (ixtiyoriy)")
        parser.add_argument("--first-name", default="", help="Ism")
        parser.add_argument("--last-name", default="", help="Familiya")
        parser.add_argument(
            "--update",
            action="store_true",
            help="Foydalanuvchi mavjud bo'lsa, parol va rolni yangilash",
        )

    def handle(self, *args, **options):
        username = options["username"].strip()
        password = options["password"]
        email = options["email"].strip()

        if len(password) < 8:
            raise CommandError("Parol kamida 8 belgidan iborat bo'lishi kerak.")

        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("Parol talablarga javob bermaydi:\n- " + "\n- ".join(exc.messages))

        with transaction.atomic():
            user = User.objects.filter(username=username).first()
            created = user is None

            if created:
                user = User(username=username)

            if options["update"] or created:
                user.set_password(password)
                user.role = User.Role.ADMIN
                user.is_staff = True
                user.is_superuser = True
                user.email = email or user.email
                user.first_name = options["first_name"] or user.first_name
                user.last_name = options["last_name"] or user.last_name
                user.save()

        if created:
            self.stdout.write(self.style.SUCCESS(f"Admin yaratildi: {username}"))
        elif options["update"]:
            self.stdout.write(self.style.SUCCESS(f"Admin yangilandi: {username}"))
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"'{username}' allaqachon mavjud. Yangilash uchun --update qo'shing."
                )
            )
