import random

from django.contrib.auth.backends import ModelBackend
from django.utils import timezone

from .models import OneTimeCode, User

MAX_FAILED = 5


class EmailBackend(ModelBackend):
    """Sign in by email or mobile number, with lockout (FR-01, FR-04)."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        ident = (username or kwargs.get("email") or "").strip()
        if not ident or password is None:
            return None
        user = User.objects.filter(email__iexact=ident).first() or \
            (User.objects.filter(mobile=ident).first() if ident.lstrip("+").isdigit() else None)
        if user is None:
            User().set_password(password)  # equalize timing
            return None
        if user.is_locked:
            return None
        if user.check_password(password) and self.user_can_authenticate(user):
            if user.failed_login_attempts:
                user.failed_login_attempts = 0
                user.save(update_fields=["failed_login_attempts"])
            return user
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED:
            user.is_locked = True
        user.save(update_fields=["failed_login_attempts", "is_locked"])
        return None


def issue_code(user):
    code = f"{random.SystemRandom().randint(0, 999999):06d}"
    OneTimeCode.objects.filter(user=user, used=False).update(used=True)
    OneTimeCode.objects.create(user=user, code=code)
    return code


def check_code(user, code):
    cutoff = timezone.now() - timezone.timedelta(minutes=10)
    otc = OneTimeCode.objects.filter(user=user, used=False, created_at__gte=cutoff,
                                     code=(code or "").strip()).first()
    if otc is None:
        return False
    otc.used = True
    otc.save(update_fields=["used"])
    return True
