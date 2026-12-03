from random import SystemRandom
from django.core.cache import cache
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.conf import settings


def create_otp(user):
    code = str(SystemRandom().randint(100000, 999999))

    cache.set(f"otp:{user.id}",make_password(code),timeout=300)

    return code


def send_otp(user):
    code = create_otp(user)

    send_mail(
        subject="Instagram Email Verification",
        message=f"Your verification code: {code}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email]
    )