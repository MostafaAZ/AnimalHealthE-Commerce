"""Platform console actions (UC-08 to UC-15, UC-45, UC-51 to UC-55). Every action is audited (FR-120)."""
import calendar
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.models import BusinessRule, StaffRole, User
from core.rules import DEFAULT_RULES
from core.services import audit, notify
from market.models import Buyer, CatalogueProduct, Listing, SellerRole, Shop, Subscription
from orders.models import Review
from orders.services import shop_staff


def staff_with(country, *roles):
    """Staff who hold one of the roles in the country, for notifications."""
    users = User.objects.filter(account_type=User.STAFF, is_active=True)
    return [u for u in users if u.has_role(*roles) and
            (StaffRole.SUPER_ADMIN in u.staff_roles or
             u.staff_countries.filter(pk=country.pk).exists())]


def add_months(d, months):
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


# ------------------------------------------------------------------- buyers

BUYER_PERMS = ("rx_permission", "business_only_permission", "cold_chain_receiving", "cod_allowed")


def review_buyer_document(doc, user, approve, note=""):
    if not approve and not note:
        raise ValidationError("Give a reason when you reject a document.")
    old = doc.review_status
    doc.review_status = "approved" if approve else "rejected"
    doc.note = note
    doc.reviewed_by = user
    doc.save(update_fields=["review_status", "note", "reviewed_by"])
    audit(user, "buyer_doc.review", doc.buyer, f"{doc.get_doc_type_display()}: {doc.review_status}",
          old={"status": old}, new={"status": doc.review_status, "note": note},
          country=doc.buyer.country)


def decide_buyer(buyer, user, decision, note="", perms=None):
    """Verify, reject, suspend or reinstate a buyer and set its permissions (FR-17 to FR-21)."""
    if decision not in ("verified", "rejected", "suspended", "pending"):
        raise ValidationError("Unknown decision.")
    if decision in ("rejected", "suspended") and not note:
        raise ValidationError("Give a reason the buyer will see.")
    if decision == "verified" and buyer.is_business and \
            buyer.documents.exclude(review_status="approved").exists():
        raise ValidationError("Approve or remove every business document before verifying.")
    perms = perms or {}
    old = {"status": buyer.status, **{p: getattr(buyer, p) for p in BUYER_PERMS}}
    buyer.status = decision
    buyer.status_note = note
    for p in BUYER_PERMS:
        if p in perms:
            setattr(buyer, p, bool(perms[p]))
    if decision != "verified":
        buyer.rx_permission = False
        buyer.business_only_permission = False
    buyer.save()
    new = {"status": buyer.status, **{p: getattr(buyer, p) for p in BUYER_PERMS}}
    audit(user, "buyer.decide", buyer, f"{buyer}: {decision}", old=old, new=new,
          country=buyer.country)
    text = {"verified": "Your business account is verified. You can now buy restricted products "
                        "your permissions allow.",
            "rejected": f"Your verification was not approved: {note}",
            "suspended": f"Your account is suspended: {note}",
            "pending": "Your verification is back under review."}[decision]
    notify(buyer.user, text, url="/account/verification/", icon="bi-patch-check")


# -------------------------------------------------------------------- shops

def review_shop_document(doc, user, approve, note=""):
    if not approve and not note:
        raise ValidationError("Give a reason when you reject a document.")
    doc.review_status = "approved" if approve else "rejected"
    doc.note = note
    doc.save(update_fields=["review_status", "note"])
    audit(user, "shop_doc.review", doc.shop, f"{doc.get_doc_type_display()}: {doc.review_status}",
          country=doc.shop.country)
    if not approve:
        notify(shop_staff(doc.shop, SellerRole.OWNER),
               f"{doc.shop}: your {doc.get_doc_type_display()} was rejected: {note}",
               url="/seller/shop/documents/")


SHOP_DECISIONS = {"approved": "approved", "more_info": "more_info", "rejected": "rejected",
                  "suspended": "suspended"}


def decide_shop(shop, user, decision, note=""):
    """Approve, ask for more, reject, suspend or reinstate a shop (FR-25, FR-26, FR-116)."""
    if decision not in SHOP_DECISIONS:
        raise ValidationError("Unknown decision.")
    if decision != "approved" and not note:
        raise ValidationError("Give a reason the seller will see.")
    if decision == "approved" and shop.documents.exclude(review_status="approved").exists():
        raise ValidationError("Approve every licence and document first.")
    old = shop.status
    shop.status = decision
    shop.status_note = note
    shop.save(update_fields=["status", "status_note"])
    audit(user, "shop.decide", shop, f"{shop}: {old} to {decision}", old={"status": old},
          new={"status": decision, "note": note}, country=shop.country)
    text = {"approved": "is approved. Choose a plan and pay the subscription to go live.",
            "more_info": f"needs more information: {note}",
            "rejected": f"was not approved: {note}",
            "suspended": f"is suspended and hidden from buyers: {note}"}[decision]
    if decision == "approved" and old == "suspended":
        text = "is reinstated and visible to buyers again."
    notify(shop_staff(shop, SellerRole.OWNER), f"{shop} {text}", url="/seller/",
           icon="bi-shop")


def hide_listing(listing, user, reason):
    if not reason:
        raise ValidationError("Give a reason the seller will see.")
    listing.is_active = False
    listing.hidden_reason = reason
    listing.save(update_fields=["is_active", "hidden_reason"])
    audit(user, "listing.hide", listing, f"{listing.product.name_en}: {reason}",
          country=listing.shop.country)
    notify(shop_staff(listing.shop, SellerRole.OWNER, SellerRole.SALES),
           f"Zoovita hid your listing {listing.product.name_en}: {reason}",
           url=f"/seller/listings/{listing.pk}/", icon="bi-eye-slash")


def restore_listing(listing, user):
    listing.is_active = True
    listing.hidden_reason = ""
    listing.save(update_fields=["is_active", "hidden_reason"])
    audit(user, "listing.restore", listing, listing.product.name_en, country=listing.shop.country)


# ---------------------------------------------------------------- catalogue

def decide_product(product, user, approve, note=""):
    """Approve or reject a product a seller asked to add (FR-38)."""
    if product.status != "pending":
        raise ValidationError("This request was already decided.")
    if not approve and not note:
        raise ValidationError("Give a reason the seller will see.")
    product.status = "active" if approve else "rejected"
    product.review_note = note
    product.save(update_fields=["status", "review_note"])
    audit(user, "product.decide", product, f"{product.name_en}: {product.status}",
          country=product.country)
    if product.requested_by:
        notify(shop_staff(product.requested_by, SellerRole.OWNER, SellerRole.SALES),
               f"{product.name_en} was {'added to the catalogue. You can list it now' if approve else 'not added: ' + note}.",
               url="/seller/listings/new/", icon="bi-journal-check")


def withdraw_product(product, user, note):
    """A registration was withdrawn: every listing of it is hidden (FR-37)."""
    if not note:
        raise ValidationError("Give the reason.")
    product.status = "withdrawn"
    product.review_note = note
    product.save(update_fields=["status", "review_note"])
    shops = Shop.objects.filter(listings__product=product).distinct()
    audit(user, "product.withdraw", product, f"{product.name_en}: {note}", country=product.country)
    for shop in shops:
        notify(shop_staff(shop, SellerRole.OWNER, SellerRole.SALES),
               f"{product.name_en} was withdrawn from the catalogue ({note}). Your listing "
               "is hidden.", url="/seller/listings/", icon="bi-exclamation-octagon")


# ------------------------------------------------------------ subscriptions

def confirm_subscription(sub, user):
    """Platform Finance confirms a subscription transfer (FR-28)."""
    with transaction.atomic():
        sub = Subscription.objects.select_for_update().get(pk=sub.pk)
        if sub.status != "submitted":
            raise ValidationError("Only a submitted receipt can be confirmed.")
        today = timezone.localdate()
        current = sub.shop.subscriptions.filter(status="active", end__gte=today) \
            .exclude(pk=sub.pk).order_by("-end").first()
        start = current.end + timedelta(days=1) if current else today
        sub.start = start
        sub.end = add_months(start, sub.plan.period_months) - timedelta(days=1)
        sub.status = "active"
        sub.confirmed_by = user
        sub.note = ""
        sub.save()
        audit(user, "subscription.confirm", sub.shop, f"{sub.reference} {sub.plan.name}",
              new={"start": str(sub.start), "end": str(sub.end)}, country=sub.shop.country)
    notify(shop_staff(sub.shop, SellerRole.OWNER, SellerRole.FINANCE),
           f"{sub.shop}: payment {sub.reference} confirmed. {sub.plan.name} plan active until "
           f"{sub.end:%d %b %Y}.", url="/seller/shop/subscription/", icon="bi-patch-check")
    return sub


def reject_subscription(sub, user, note):
    if sub.status != "submitted":
        raise ValidationError("Only a submitted receipt can be rejected.")
    if not note:
        raise ValidationError("Give a reason the seller will see.")
    sub.status = "rejected"
    sub.note = note
    sub.save(update_fields=["status", "note"])
    audit(user, "subscription.reject", sub.shop, f"{sub.reference}: {note}",
          country=sub.shop.country)
    notify(shop_staff(sub.shop, SellerRole.OWNER, SellerRole.FINANCE),
           f"{sub.shop}: receipt for {sub.reference} rejected: {note}",
           url="/seller/shop/subscription/", icon="bi-x-circle")


# ------------------------------------------------------------------ reviews

def set_review_hidden(review, user, hidden, reason=""):
    if hidden and not reason:
        raise ValidationError("Give the reason.")
    review.is_hidden = hidden
    review.save(update_fields=["is_hidden"])
    audit(user, "review.hide" if hidden else "review.show", review.order,
          f"{review.order.reference}: {reason}", country=review.order.country)


# -------------------------------------------------------------------- rules

def set_rule(country, key, value, user):
    """Change one business rule in one country (FR-114). Super admins approve at once;
    a Country Manager's change takes effect and is flagged for approval."""
    if key not in DEFAULT_RULES:
        raise ValidationError("Unknown rule.")
    try:
        value = Decimal(str(value))
    except Exception:
        raise ValidationError("Enter a number.")
    if value < 0:
        raise ValidationError("A rule cannot be negative.")
    if key == "max_deal_ratio" and value > 100:
        raise ValidationError("The deal price ratio is a percentage up to 100.")
    rule, _ = BusinessRule.objects.get_or_create(country=country, key=key,
                                                 defaults={"value": value})
    old = str(rule.value)
    rule.value = value
    rule.changed_by = user
    rule.changed_at = timezone.now()
    rule.approved_by = user if StaffRole.SUPER_ADMIN in user.staff_roles else None
    rule.save()
    audit(user, "rule.change", rule, f"{country.code} {key}: {old} to {value}",
          old={"value": old}, new={"value": str(value)}, country=country)
    return rule


def approve_rule(rule, user):
    if rule.changed_by_id == user.pk:
        raise ValidationError("Another administrator must approve your own change.")
    rule.approved_by = user
    rule.save(update_fields=["approved_by"])
    audit(user, "rule.approve", rule, f"{rule.country.code} {rule.key}={rule.value}",
          country=rule.country)
