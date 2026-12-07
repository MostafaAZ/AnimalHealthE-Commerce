"""Cart, orders, reservations, prescriptions, payments, invoices and
after-sales (SRS Sections 6.8 to 6.11)."""
from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import Area, Country
from market.models import Batch, Buyer, Deal, Listing, Shop

User = settings.AUTH_USER_MODEL


class CartLine(models.Model):
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name="cart")
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE)
    deal = models.ForeignKey(Deal, null=True, blank=True, on_delete=models.CASCADE)
    qty = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = [("buyer", "listing", "deal")]
        ordering = ["listing__shop__name", "added_at"]

    @property
    def unit_price(self):
        return self.deal.price if self.deal_id else self.listing.price

    @property
    def line_total(self):
        return self.unit_price * self.qty


class Status(models.TextChoices):
    """Order statuses of FR-80."""

    PLACED = "placed", "Placed"
    RX_REVIEW = "rx_review", "Prescription review"
    ACCEPTED = "accepted", "Accepted"
    AWAITING_PAYMENT = "awaiting_payment", "Awaiting payment"
    PAID = "paid", "Paid"
    DISPATCHED = "dispatched", "Dispatched"
    DELIVERED = "delivered", "Delivered"
    COMPLETED = "completed", "Completed"
    DECLINED = "declined", "Declined"
    CANCELLED = "cancelled", "Cancelled"
    EXPIRED = "expired", "Expired"
    RETURN_REQUESTED = "return_requested", "Return requested"
    DISPUTED = "disputed", "Disputed"


OPEN_STATUSES = [Status.PLACED, Status.RX_REVIEW, Status.ACCEPTED, Status.AWAITING_PAYMENT,
                 Status.PAID, Status.DISPATCHED]
CLOSED_STATUSES = [Status.COMPLETED, Status.DECLINED, Status.CANCELLED, Status.EXPIRED]


class Order(models.Model):
    """One order from one buyer to one shop (FR-73)."""

    BANK = "bank"
    COD = "cod"
    METHODS = [(BANK, "Bank transfer"), (COD, "Cash on delivery")]

    reference = models.CharField(max_length=20, unique=True)
    checkout_ref = models.CharField(max_length=20, db_index=True)
    buyer = models.ForeignKey(Buyer, on_delete=models.PROTECT, related_name="orders")
    shop = models.ForeignKey(Shop, on_delete=models.PROTECT, related_name="orders")
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="orders")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLACED)
    payment_method = models.CharField(max_length=4, choices=METHODS)
    area = models.ForeignKey(Area, on_delete=models.PROTECT)
    address_text = models.CharField(max_length=255)
    contact_phone = models.CharField(max_length=20, blank=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    delivery_fee = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    vat = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    total = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    savings = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    delivery_hours = models.PositiveSmallIntegerField(default=24)
    buyer_note = models.CharField(max_length=255, blank=True)
    cold_chain_ack = models.BooleanField(default=False)
    expiry_ack = models.BooleanField(default=False)
    placed_at = models.DateTimeField(default=timezone.now)
    accept_by = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    pay_by = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    close_reason = models.CharField(max_length=255, blank=True)
    cancel_requested = models.BooleanField(default=False)
    courier = models.CharField(max_length=80, blank=True)
    tracking = models.CharField(max_length=80, blank=True)
    delivery_code = models.CharField(max_length=6, blank=True)
    cold_chain_packed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-placed_at"]

    def __str__(self):
        return self.reference

    @property
    def is_open(self):
        return self.status in OPEN_STATUSES

    @property
    def has_cold_chain(self):
        return any(line.cold_chain for line in self.lines.all())

    def active_lines(self):
        return [line for line in self.lines.all() if line.qty > 0]


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    listing = models.ForeignKey(Listing, on_delete=models.PROTECT)
    deal = models.ForeignKey(Deal, null=True, blank=True, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=160)
    qty = models.PositiveIntegerField()
    ordered_qty = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=3)
    regular_price = models.DecimalField(max_digits=12, decimal_places=3)
    rx_only = models.BooleanField(default=False)
    business_only = models.BooleanField(default=False)
    cold_chain = models.BooleanField(default=False)
    needs_prescription = models.BooleanField(default=False)
    lot_confirmed = models.BooleanField(default=False)

    @property
    def line_total(self):
        return self.unit_price * self.qty

    @property
    def cancelled_qty(self):
        return self.ordered_qty - self.qty


class Reservation(models.Model):
    """Allocation of an order line to a batch, by FEFO (FR-74, FR-93)."""

    STATUSES = [("held", "Held"), ("released", "Released"), ("dispatched", "Dispatched")]
    line = models.ForeignKey(OrderLine, on_delete=models.CASCADE, related_name="reservations")
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="reservations")
    qty = models.PositiveIntegerField()
    status = models.CharField(max_length=10, choices=STATUSES, default="held")

    class Meta:
        ordering = ["batch__expiry_date"]


class OrderEvent(models.Model):
    """One step of the order timeline (FR-96)."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    status = models.CharField(max_length=20, choices=Status.choices, blank=True)
    text = models.CharField(max_length=255)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="+")
    at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["at", "id"]


class Prescription(models.Model):
    """A veterinary prescription supporting an order (FR-76, FR-77)."""

    DECISIONS = [("pending", "Pending review"), ("approved", "Approved"),
                 ("rejected", "Rejected")]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="prescriptions")
    file = models.FileField(upload_to="private/prescriptions/")
    vet_name = models.CharField(max_length=120)
    vet_licence = models.CharField(max_length=60)
    issue_date = models.DateField()
    animal = models.CharField("Animal or herd", max_length=160)
    decision = models.CharField(max_length=10, choices=DECISIONS, default="pending")
    note = models.CharField(max_length=255, blank=True)
    reviewed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name="+")
    uploaded_at = models.DateTimeField(default=timezone.now)


class Payment(models.Model):
    """A bank transfer or a cash collection; money goes buyer to shop (FR-83 to FR-91)."""

    STATUSES = [("awaiting", "Awaiting transfer"), ("submitted", "Receipt submitted"),
                ("confirmed", "Confirmed"), ("rejected", "Receipt rejected"),
                ("pending_cod", "Due on delivery"), ("collected", "Cash collected")]
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    method = models.CharField(max_length=4, choices=Order.METHODS)
    amount = models.DecimalField(max_digits=14, decimal_places=3)
    status = models.CharField(max_length=12, choices=STATUSES)
    receipt = models.FileField(upload_to="private/receipts/", blank=True)
    transfer_ref = models.CharField(max_length=60, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reject_reason = models.CharField(max_length=255, blank=True)
    collected_amount = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    confirmed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                     related_name="+")
    confirmed_at = models.DateTimeField(null=True, blank=True)

    @property
    def difference(self):
        if self.collected_amount is None:
            return 0
        return self.collected_amount - self.amount


class Invoice(models.Model):
    """The shop's invoice to the buyer (FR-89)."""

    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="invoice")
    number = models.CharField(max_length=30, unique=True)
    vat = models.DecimalField(max_digits=12, decimal_places=3)
    total = models.DecimalField(max_digits=14, decimal_places=3)
    credited = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    issued_at = models.DateTimeField(default=timezone.now)


class CreditNote(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="credit_notes")
    number = models.CharField(max_length=30, unique=True)
    amount = models.DecimalField(max_digits=14, decimal_places=3)
    reason = models.CharField(max_length=255)
    refund_ref = models.CharField(max_length=60, blank=True)
    issued_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="+")
    issued_at = models.DateTimeField(default=timezone.now)


class ReturnRequest(models.Model):
    REASONS = [("wrong_item", "Wrong item"), ("damaged", "Damaged"), ("defective", "Defective"),
               ("expired", "Expired on arrival"), ("not_needed", "No longer needed"),
               ("other", "Other")]
    STATUSES = [("requested", "Requested"), ("approved", "Approved"), ("rejected", "Rejected")]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="returns")
    reason = models.CharField(max_length=12, choices=REASONS)
    details = models.TextField(blank=True)
    photo = models.FileField(upload_to="private/returns/", blank=True)
    status = models.CharField(max_length=10, choices=STATUSES, default="requested")
    resolution = models.CharField(max_length=12, blank=True)
    decision_note = models.CharField(max_length=255, blank=True)
    decided_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="+")
    created_at = models.DateTimeField(default=timezone.now)
    decided_at = models.DateTimeField(null=True, blank=True)


class Dispute(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="disputes")
    opened_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="+")
    reason = models.TextField()
    status = models.CharField(max_length=8, default="open")
    agent = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                              related_name="+")
    outcome = models.CharField(max_length=20, blank=True)
    outcome_note = models.TextField(blank=True)
    warned_shop = models.BooleanField(default=False)
    opened_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)


class Review(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="review")
    shop_rating = models.PositiveSmallIntegerField()
    product_rating = models.PositiveSmallIntegerField()
    text = models.TextField(blank=True)
    shop_reply = models.TextField(blank=True)
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)


class Message(models.Model):
    """A buyer-shop message (FR-106)."""

    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="messages")
    buyer = models.ForeignKey(Buyer, on_delete=models.CASCADE, related_name="messages")
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL)
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    from_shop = models.BooleanField(default=False)
    body = models.TextField()
    attachment = models.FileField(upload_to="private/messages/", blank=True)
    is_read = models.BooleanField(default=False)
    at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["at"]
