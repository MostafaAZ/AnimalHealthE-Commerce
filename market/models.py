"""Buyers, shops, the country catalogue, listings, batch stock and deals."""
import uuid
from datetime import date, timedelta

from django.conf import settings
from django.db import models
from django.db.models import Avg
from django.utils import timezone

from core.models import Area, Category, Country, Species

User = settings.AUTH_USER_MODEL


class Review(models.TextChoices):
    PENDING = "pending", "Pending review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


# --------------------------------------------------------------------- buyers

class Buyer(models.Model):
    """A buyer account in one country (FR-11, FR-16 to FR-23)."""

    BUSINESS = "business"
    INDIVIDUAL = "individual"
    KINDS = [(BUSINESS, "Business"), (INDIVIDUAL, "Individual")]
    BUSINESS_TYPES = [("clinic", "Veterinary clinic"), ("pharmacy", "Veterinary pharmacy"),
                      ("distributor", "Distributor"), ("farm", "Farm company"),
                      ("feed_mill", "Feed mill"), ("other", "Other business")]
    STATUSES = [("unverified", "Not verified"), ("pending", "Verification pending"),
                ("verified", "Verified"), ("rejected", "Rejected"), ("suspended", "Suspended")]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="buyers")
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="buyers")
    kind = models.CharField(max_length=12, choices=KINDS, default=INDIVIDUAL)
    business_type = models.CharField(max_length=12, choices=BUSINESS_TYPES, blank=True)
    business_name = models.CharField(max_length=120, blank=True)
    cr_number = models.CharField("Commercial register no.", max_length=40, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default="unverified")
    rx_permission = models.BooleanField(default=False)
    business_only_permission = models.BooleanField(default=False)
    cold_chain_receiving = models.BooleanField(default=False)
    cod_allowed = models.BooleanField(default=True)
    refused_cod = models.PositiveSmallIntegerField(default=0)
    status_note = models.CharField(max_length=255, blank=True)
    consent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("user", "country")]
        ordering = ["-created_at"]

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        return self.business_name or str(self.user)

    @property
    def is_business(self):
        return self.kind == self.BUSINESS

    @property
    def is_verified(self):
        return self.status == "verified"

    def default_address(self):
        return self.addresses.order_by("-is_default", "id").first()


class BuyerDocument(models.Model):
    TYPES = [("cr", "Commercial register"), ("tax", "Tax registration"),
             ("licence", "Veterinary trade licence"), ("id", "Authorized person ID")]
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=10, choices=TYPES)
    number = models.CharField(max_length=60)
    file = models.FileField(upload_to="private/buyer-docs/")
    expiry = models.DateField(null=True, blank=True)
    review_status = models.CharField(max_length=10, choices=Review.choices,
                                     default=Review.PENDING)
    note = models.CharField(max_length=255, blank=True)
    reviewed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    uploaded_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["doc_type", "-uploaded_at"]


class Address(models.Model):
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=40, default="Main")
    area = models.ForeignKey(Area, on_delete=models.PROTECT)
    street = models.CharField(max_length=160)
    building = models.CharField(max_length=60, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.label}: {self.street}, {self.area}"

    @property
    def one_line(self):
        parts = [self.building, self.street, self.area.name]
        return ", ".join(p for p in parts if p)


class SavedItem(models.Model):
    """A saved product or supplier with deal alerts (FR-67)."""

    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name="saved")
    product = models.ForeignKey("market.CatalogueProduct", null=True, blank=True,
                                on_delete=models.CASCADE)
    shop = models.ForeignKey("market.Shop", null=True, blank=True, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now)


# ---------------------------------------------------------------------- shops

class SellerRole(models.TextChoices):
    OWNER = "owner", "Seller Owner"
    SALES = "sales", "Sales Staff"
    WAREHOUSE = "warehouse", "Warehouse Staff"
    FINANCE = "finance", "Finance Staff"
    PHARMACIST = "pharmacist", "Responsible Pharmacist"


class Shop(models.Model):
    """One seller in one country (FR-24 to FR-35)."""

    STATUSES = [("applied", "Application submitted"), ("more_info", "More information requested"),
                ("approved", "Approved"), ("rejected", "Rejected"), ("suspended", "Suspended")]
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="shops")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    legal_name = models.CharField(max_length=160)
    cr_number = models.CharField("Commercial register no.", max_length=40)
    tax_number = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default="applied")
    status_note = models.CharField(max_length=255, blank=True)
    tagline = models.CharField(max_length=160, blank=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default="#0E4D45")
    area = models.ForeignKey(Area, null=True, blank=True, on_delete=models.SET_NULL)
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    working_hours = models.CharField(max_length=120, default="Sun-Thu 9:00-18:00")
    cold_chain = models.BooleanField("Can deliver cold-chain products", default=False)
    accepts_bank = models.BooleanField("Accepts bank transfer", default=True)
    accepts_cod = models.BooleanField("Accepts cash on delivery", default=True)
    cod_max_value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    min_order_value = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    bank_name = models.CharField(max_length=120, blank=True)
    bank_account_name = models.CharField(max_length=120, blank=True)
    iban = models.CharField("IBAN", max_length=40, blank=True)
    warnings = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def initials(self):
        return "".join(w[0] for w in self.name.split()[:2]).upper()

    def active_subscription(self):
        today = timezone.localdate()
        grace = timedelta(days=_rule_int(self.country, "grace_days"))
        return self.subscriptions.filter(status="active", end__gte=today - grace) \
            .order_by("-end").first()

    @property
    def is_live(self):
        """Published: approved and with an active (or in-grace) subscription (FR-29, FR-30)."""
        return self.status == "approved" and self.active_subscription() is not None

    def plan(self):
        sub = self.active_subscription()
        return sub.plan if sub else None

    def rating(self):
        from orders.models import Review as OrderReview

        avg = OrderReview.objects.filter(order__shop=self, is_hidden=False) \
            .aggregate(a=Avg("shop_rating"))["a"]
        return round(avg, 1) if avg else None

    def review_count(self):
        return self.orders.filter(review__isnull=False, review__is_hidden=False).count()

    def members_with(self, *roles):
        return [m.user for m in self.members.select_related("user")
                if m.has_role(*roles)]

    def zone_for(self, area):
        if area is None:
            return None
        return self.zones.filter(area=area).first()


def _rule_int(country, key):
    from core.rules import rule_int

    return rule_int(country, key)


class ShopMember(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    roles = models.JSONField(default=list)

    class Meta:
        unique_together = [("shop", "user")]

    def has_role(self, *roles):
        return SellerRole.OWNER in self.roles or any(r in self.roles for r in roles)

    @property
    def role_labels(self):
        labels = dict(SellerRole.choices)
        return [labels.get(r, r) for r in self.roles]


class ShopDocument(models.Model):
    TYPES = [("cr", "Commercial register"), ("tax", "Tax registration"),
             ("licence", "Licence to store and sell veterinary products"),
             ("pharmacist", "Responsible pharmacist licence")]
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=12, choices=TYPES)
    number = models.CharField(max_length=60)
    file = models.FileField(upload_to="private/shop-docs/")
    expiry = models.DateField(null=True, blank=True)
    review_status = models.CharField(max_length=10, choices=Review.choices,
                                     default=Review.PENDING)
    note = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)


class DeliveryZone(models.Model):
    """Where a shop delivers, at what fee and how fast (FR-33, FR-65)."""

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="zones")
    area = models.ForeignKey(Area, on_delete=models.CASCADE)
    fee = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    hours = models.PositiveSmallIntegerField("Delivery time (hours)", default=24)

    class Meta:
        unique_together = [("shop", "area")]
        ordering = ["hours", "fee"]

    @property
    def delivery_label(self):
        if self.hours <= 6:
            return f"Same day ({self.hours} h)"
        if self.hours <= 24:
            return "Next day"
        return f"{(self.hours + 23) // 24} days"


class SubscriptionPlan(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="plans")
    name = models.CharField(max_length=40)
    fee = models.DecimalField(max_digits=12, decimal_places=3)
    period_months = models.PositiveSmallIntegerField(default=1)
    listing_limit = models.PositiveIntegerField(default=50)
    deal_limit = models.PositiveIntegerField(default=5)
    team_limit = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["country", "fee"]

    def __str__(self):
        return f"{self.name} ({self.country.code})"


class Subscription(models.Model):
    """A shop's paid plan, confirmed by Platform Finance (FR-27 to FR-31)."""

    STATUSES = [("pending", "Awaiting payment"), ("submitted", "Receipt submitted"),
                ("active", "Active"), ("rejected", "Receipt rejected"), ("expired", "Expired")]
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="subscriptions")
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT)
    reference = models.CharField(max_length=20, unique=True)
    start = models.DateField(null=True, blank=True)
    end = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="pending")
    receipt = models.FileField(upload_to="private/subscription-receipts/", blank=True)
    note = models.CharField(max_length=255, blank=True)
    confirmed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = "SUB-" + uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)


# ------------------------------------------------------------------ catalogue

class CatalogueProduct(models.Model):
    """A registered product in one country's master catalogue (FR-36 to FR-38)."""

    STORAGE = [("ambient", "Room temperature"), ("cool", "Store below 25 °C"),
               ("cold", "Cold chain 2-8 °C")]
    STATUSES = [("active", "Active"), ("pending", "Requested"), ("rejected", "Rejected"),
                ("withdrawn", "Registration withdrawn")]
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="products")
    name_en = models.CharField(max_length=160)
    name_ar = models.CharField(max_length=160, blank=True)
    brand = models.CharField(max_length=80, blank=True)
    active_ingredients = models.CharField(max_length=200)
    form = models.CharField(max_length=60)
    strength = models.CharField(max_length=60, blank=True)
    pack_size = models.CharField(max_length=60)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    species = models.ManyToManyField(Species, related_name="products")
    manufacturer = models.CharField(max_length=120)
    registration_no = models.CharField(max_length=60)
    registration_expiry = models.DateField(null=True, blank=True)
    rx_only = models.BooleanField("Prescription only", default=False)
    business_only = models.BooleanField("Business only", default=False)
    storage = models.CharField(max_length=8, choices=STORAGE, default="ambient")
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="active")
    requested_by = models.ForeignKey("market.Shop", null=True, blank=True,
                                     on_delete=models.SET_NULL, related_name="+")
    review_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["name_en"]

    def __str__(self):
        return self.name_en

    @property
    def cold_chain(self):
        return self.storage == "cold"

    @property
    def is_restricted(self):
        return self.rx_only or self.business_only


class Listing(models.Model):
    """A shop's offer of a catalogue product (FR-39, FR-40)."""

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="listings")
    product = models.ForeignKey(CatalogueProduct, on_delete=models.PROTECT,
                                related_name="listings")
    sku = models.CharField(max_length=40, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=3)
    min_qty = models.PositiveIntegerField(default=1)
    max_qty = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    hidden_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("shop", "product")]
        ordering = ["product__name_en"]

    def __str__(self):
        return f"{self.product} @ {self.shop}"


class Batch(models.Model):
    """Stock of one lot of one listing; never merged with another lot (FR-41 to FR-43)."""

    STATUSES = [("active", "Sellable"), ("near_expiry", "Near expiry"), ("expired", "Expired"),
                ("disposed", "Disposed")]
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="batches")
    lot_no = models.CharField(max_length=40)
    mfg_date = models.DateField("Manufacture date", null=True, blank=True)
    expiry_date = models.DateField()
    qty_on_hand = models.PositiveIntegerField(default=0)
    qty_reserved = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    location = models.CharField(max_length=40, blank=True)
    status = models.CharField(max_length=12, choices=STATUSES, default="active")
    flagged_at = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["expiry_date", "id"]
        unique_together = [("listing", "lot_no")]

    def __str__(self):
        return f"Lot {self.lot_no}"

    @property
    def days_left(self):
        return (self.expiry_date - date.today()).days

    @property
    def months_left(self):
        return max(0, round(self.days_left / 30.4, 1))

    @property
    def free_qty(self):
        return max(0, self.qty_on_hand - self.qty_reserved)


class Deal(models.Model):
    """A near-expiry batch offered at a lower price (FR-53 to FR-59)."""

    STATUSES = [("active", "Active"), ("ended", "Ended"), ("withdrawn", "Withdrawn")]
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="deals")
    qty_posted = models.PositiveIntegerField()
    qty_left = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=3)
    status = models.CharField(max_length=10, choices=STATUSES, default="active")
    end_reason = models.CharField(max_length=120, blank=True)
    posted_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+")
    posted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["batch__expiry_date", "-posted_at"]

    @property
    def listing(self):
        return self.batch.listing

    @property
    def discount_pct(self):
        regular = self.batch.listing.price
        if not regular:
            return 0
        return int(round((1 - self.price / regular) * 100))


class StockMovement(models.Model):
    """Every change to a batch quantity, with who and why (FR-45)."""

    KINDS = [("receive", "Received"), ("adjust", "Adjusted"), ("reserve", "Reserved"),
             ("release", "Released"), ("dispatch", "Dispatched"), ("expire", "Expired")]
    REASONS = [("count", "Count correction"), ("damage", "Damaged"), ("sample", "Free sample"),
               ("return", "Customer return"), ("other", "Other")]
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="movements")
    kind = models.CharField(max_length=10, choices=KINDS)
    qty = models.IntegerField()
    reason = models.CharField(max_length=10, choices=REASONS, blank=True)
    note = models.CharField(max_length=255, blank=True)
    reference = models.CharField(max_length=40, blank=True)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="+")
    at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-at"]


class Reminder(models.Model):
    """A data-based reminder for a shop (FR-52, FR-109)."""

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="reminders")
    kind = models.CharField(max_length=30)
    key = models.CharField(max_length=80)
    text = models.CharField(max_length=255)
    url = models.CharField(max_length=255, blank=True)
    is_done = models.BooleanField(default=False)
    snoozed_until = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("shop", "key")]
        ordering = ["-created_at"]
