"""Shared models: users, countries and reference data, business rules, the
append-only audit trail and notifications (SRS Exhibit #13)."""
import hashlib
import json
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import PermissionDenied
from django.db import models
from django.utils import timezone


class StaffRole(models.TextChoices):
    """Platform roles from Exhibit #2."""

    SUPER_ADMIN = "super_admin", "Super Administrator"
    COUNTRY_MANAGER = "country_manager", "Country Manager"
    COMPLIANCE = "compliance", "Compliance Officer"
    FINANCE = "finance", "Platform Finance Officer"
    SUPPORT = "support", "Support Agent"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, username=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("account_type", User.STAFF)
        extra.setdefault("staff_roles", [StaffRole.SUPER_ADMIN])
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    """A login for exactly one of the three applications (FR-02).

    A buyer account can never reach the seller centre or the console, and a
    seller account can never reach the console.
    """

    BUYER = "buyer"
    SELLER = "seller"
    STAFF = "staff"
    ACCOUNT_TYPES = [(BUYER, "Buyer"), (SELLER, "Seller"), (STAFF, "Platform staff")]

    email = models.EmailField(unique=True)
    mobile = models.CharField(max_length=20, blank=True)
    account_type = models.CharField(max_length=10, choices=ACCOUNT_TYPES, default=BUYER)
    language = models.CharField(max_length=2, default="en")
    country = models.ForeignKey("core.Country", null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+", help_text="Last country the user chose.")
    staff_roles = models.JSONField(default=list, blank=True)
    staff_countries = models.ManyToManyField("core.Country", blank=True, related_name="staff")
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    is_locked = models.BooleanField(default=False)
    deletion_requested = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        ordering = ["first_name", "last_name"]

    def __str__(self):
        return self.get_full_name() or self.email

    @property
    def initials(self):
        return "".join(p[0] for p in str(self).split()[:2] if p).upper() or "U"

    def has_role(self, *roles):
        if StaffRole.SUPER_ADMIN in (self.staff_roles or []):
            return True
        return any(r in (self.staff_roles or []) for r in roles)

    @property
    def role_labels(self):
        labels = dict(StaffRole.choices)
        return [labels.get(r, r) for r in (self.staff_roles or [])]

    def countries_scope(self):
        """Countries a staff member may act in (FR-06)."""
        if StaffRole.SUPER_ADMIN in (self.staff_roles or []):
            return Country.objects.all()
        return self.staff_countries.all()


class Country(models.Model):
    """One country marketplace (FR-09 to FR-15, FR-113)."""

    code = models.CharField(max_length=2, unique=True)
    name = models.CharField(max_length=60)
    name_ar = models.CharField(max_length=60)
    flag = models.CharField(max_length=8, default="")
    currency = models.CharField(max_length=3)
    decimals = models.PositiveSmallIntegerField(default=2)
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    time_zone = models.CharField(max_length=40)
    dial_code = models.CharField(max_length=6, default="")
    lat = models.FloatField(default=0)
    lng = models.FloatField(default=0)
    zoom = models.PositiveSmallIntegerField(default=6)
    regulator = models.CharField(max_length=120, blank=True)
    tax_label = models.CharField(max_length=40, default="Tax registration")
    platform_bank = models.CharField(max_length=120, blank=True)
    platform_iban = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "countries"

    def __str__(self):
        return self.name

    def q(self, amount):
        """Round an amount to the currency's decimal places (FR-12)."""
        step = Decimal(1).scaleb(-self.decimals)
        return Decimal(amount or 0).quantize(step, rounding=ROUND_HALF_UP)

    def vat_in(self, gross):
        """VAT contained in a VAT-inclusive amount (FR-13)."""
        if not self.vat_rate:
            return self.q(0)
        return self.q(Decimal(gross) * self.vat_rate / (100 + self.vat_rate))


class Area(models.Model):
    """A delivery area of a country (city or district)."""

    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="areas")
    name = models.CharField(max_length=80)
    name_ar = models.CharField(max_length=80)
    lat = models.FloatField()
    lng = models.FloatField()

    class Meta:
        ordering = ["country", "name"]

    def __str__(self):
        return self.name


class Category(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    name_ar = models.CharField(max_length=60)
    icon = models.CharField(max_length=40, default="bi-capsule")
    tint = models.CharField(max_length=10, default="mint")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Species(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=40)
    name_ar = models.CharField(max_length=40)
    emoji = models.CharField(max_length=8, default="")
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "name"]
        verbose_name_plural = "species"

    def __str__(self):
        return self.name


class BusinessRule(models.Model):
    """The value of one Exhibit #4 rule in one country (FR-114)."""

    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="rules")
    key = models.CharField(max_length=60)
    value = models.DecimalField(max_digits=14, decimal_places=3)
    changed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    approved_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    changed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("country", "key")]
        ordering = ["country", "key"]

    def __str__(self):
        return f"{self.country.code} {self.key}={self.value}"


class AuditLog(models.Model):
    """Append-only, hash-chained record of every sensitive action (FR-120)."""

    at = models.DateTimeField(default=timezone.now, db_index=True)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="+")
    country = models.ForeignKey(Country, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="+")
    action = models.CharField(max_length=60, db_index=True)
    record_type = models.CharField(max_length=40, blank=True)
    record_id = models.CharField(max_length=40, blank=True)
    summary = models.CharField(max_length=255, blank=True)
    old_value = models.JSONField(null=True, blank=True)
    new_value = models.JSONField(null=True, blank=True)
    prev_hash = models.CharField(max_length=64, blank=True)
    hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["-at", "-id"]

    def compute_hash(self):
        payload = json.dumps([self.prev_hash, self.at.isoformat(), self.user_id, self.country_id,
                              self.action, self.record_type, str(self.record_id), self.summary,
                              self.old_value, self.new_value], sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionDenied("The audit trail is append-only.")
        last = AuditLog.objects.order_by("-id").values_list("hash", flat=True).first()
        self.prev_hash = last or ""
        self.hash = self.compute_hash()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied("The audit trail is append-only.")


class Notification(models.Model):
    """An in-app notification (FR-107); email goes out alongside it."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    text = models.CharField(max_length=255)
    url = models.CharField(max_length=255, blank=True)
    icon = models.CharField(max_length=40, default="bi-bell")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.text


class OneTimeCode(models.Model):
    """Second step at seller and staff login (FR-03), and password reset (FR-04)."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(default=timezone.now)
    used = models.BooleanField(default=False)
    attempts = models.PositiveSmallIntegerField(default=0)
