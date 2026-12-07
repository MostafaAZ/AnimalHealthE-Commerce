"""Stock, availability, deals, the daily expiry scan and verification."""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from core.rules import rule, rule_int
from core.services import audit, notify

from .models import (Batch, Buyer, CatalogueProduct, Deal, Listing, Reminder, Shop, StockMovement,
                     Subscription)


def today():
    return timezone.localdate()


# ------------------------------------------------------------------- buyers

def buyer_for(user, country):
    """The user's buyer account in a country; a new country starts unverified (FR-11)."""
    buyer = Buyer.objects.filter(user=user, country=country).first()
    if buyer is None and user.account_type == "buyer":
        model = Buyer.objects.filter(user=user).order_by("created_at").first()
        buyer = Buyer.objects.create(
            user=user, country=country, kind=model.kind if model else Buyer.INDIVIDUAL,
            business_type=model.business_type if model else "",
            business_name=model.business_name if model else "",
            consent_at=timezone.now())
    return buyer


def buyer_area(request):
    """The delivery area that decides which shops deliver, and at what fee (FR-65)."""
    from core.models import Area

    buyer = getattr(request, "buyer", None)
    area_id = request.session.get("area")
    if area_id:
        area = Area.objects.filter(pk=area_id, country=request.country).first()
        if area:
            return area
    if buyer is not None:
        addr = buyer.default_address()
        if addr:
            return addr.area
    return None


# ---------------------------------------------------------------- shops live

def live_shops(country):
    """Shops a buyer may see: approved, with an active or in-grace subscription (FR-29, FR-30)."""
    cutoff = today() - timedelta(days=rule_int(country, "grace_days"))
    active = Subscription.objects.filter(shop=OuterRef("pk"), status="active", end__gte=cutoff)
    return Shop.objects.filter(country=country, status="approved").filter(Exists(active))


def live_listings(country):
    """Listings on sale in a country (FR-10, FR-38, FR-50)."""
    return Listing.objects.filter(
        shop__in=live_shops(country), is_active=True, hidden_reason="",
        product__status="active", product__country=country,
    ).select_related("shop", "product", "product__category")


def sellable_cutoff(country):
    return today() + timedelta(days=rule_int(country, "min_sellable_days"))


def _deal_left(batch):
    return sum(d.qty_left for d in batch.deals.all() if d.status == "active")


def annotate(listings, country):
    """Set .available, .fefo_expiry, .best_deal and .low_stock on each listing (FR-40, FR-46, FR-49)."""
    listings = list(listings)
    if not listings:
        return listings
    cutoff = sellable_cutoff(country)
    low = rule_int(country, "low_stock")
    batches = Batch.objects.filter(listing__in=listings, status__in=["active", "near_expiry"],
                                   expiry_date__gte=cutoff).prefetch_related("deals")
    by_listing = {}
    for b in batches:
        by_listing.setdefault(b.listing_id, []).append(b)
    for listing in listings:
        available, expiry, deal = 0, None, None
        for b in sorted(by_listing.get(listing.pk, []), key=lambda x: (x.expiry_date, x.pk)):
            free = b.qty_on_hand - b.qty_reserved - _deal_left(b)
            if free > 0:
                available += free
                expiry = expiry or b.expiry_date
            for d in b.deals.all():
                if d.status == "active" and d.qty_left > 0 and (deal is None or d.price < deal.price):
                    d.available = min(d.qty_left, b.free_qty)
                    if d.available > 0:
                        d.batch = b
                        deal = d
        listing.available = available
        listing.fefo_expiry = expiry
        listing.best_deal = deal
        listing.low_stock = 0 < available <= low
    return listings


def listing_available(listing):
    return annotate([listing], listing.shop.country)[0].available


def deal_available(deal):
    if deal.status != "active":
        return 0
    batch = deal.batch
    if batch.expiry_date < sellable_cutoff(batch.listing.shop.country):
        return 0
    return max(0, min(deal.qty_left, batch.qty_on_hand - batch.qty_reserved))


def live_deals(country):
    """Every deal in the country, soonest expiry first (FR-57)."""
    deals = Deal.objects.filter(
        status="active", qty_left__gt=0, batch__listing__in=live_listings(country),
        batch__expiry_date__gte=sellable_cutoff(country),
    ).select_related("batch", "batch__listing", "batch__listing__shop",
                     "batch__listing__product", "batch__listing__product__category")
    out = []
    for d in deals:
        d.available = max(0, min(d.qty_left, d.batch.qty_on_hand - d.batch.qty_reserved))
        if d.available:
            out.append(d)
    return out


# ------------------------------------------------------------------- stock

def record_batch(listing, lot_no, expiry, qty, user, mfg=None, location="", unit_cost=None):
    """Receive a batch (FR-41, FR-42)."""
    country = listing.shop.country
    if mfg and expiry <= mfg:
        raise ValidationError("The expiry date must be after the manufacture date.")
    if expiry <= today():
        raise ValidationError("This batch has already expired.")
    if listing.batches.filter(lot_no=lot_no).exists():
        raise ValidationError("This lot number is already recorded for this listing.")
    batch = Batch.objects.create(listing=listing, lot_no=lot_no, expiry_date=expiry,
                                 mfg_date=mfg, qty_on_hand=qty, location=location,
                                 unit_cost=unit_cost)
    if (expiry - today()).days <= rule_int(country, "near_expiry_days"):
        batch.status = "near_expiry"
        batch.flagged_at = today()
        batch.save(update_fields=["status", "flagged_at"])
    StockMovement.objects.create(batch=batch, kind="receive", qty=qty, user=user)
    audit(user, "batch.receive", batch, f"Lot {lot_no}: {qty} units of {listing.product}",
          new={"qty": qty, "expiry": str(expiry)}, country=country)
    return batch


def adjust_batch(batch, new_qty, reason, note, user):
    """Adjust a batch quantity with a reason code (FR-45)."""
    with transaction.atomic():
        batch = Batch.objects.select_for_update().get(pk=batch.pk)
        if new_qty < batch.qty_reserved:
            raise ValidationError(f"{batch.qty_reserved} units are reserved for open orders.")
        old = batch.qty_on_hand
        batch.qty_on_hand = new_qty
        batch.save(update_fields=["qty_on_hand"])
        for deal in batch.deals.filter(status="active"):
            room = new_qty - batch.qty_reserved
            if deal.qty_left > room:
                deal.qty_left = max(0, room)
                deal.save(update_fields=["qty_left"])
        StockMovement.objects.create(batch=batch, kind="adjust", qty=new_qty - old,
                                     reason=reason, note=note, user=user)
    audit(user, "batch.adjust", batch, f"Lot {batch.lot_no}: {old} to {new_qty} ({reason})",
          old={"qty": old}, new={"qty": new_qty}, country=batch.listing.shop.country)


# ------------------------------------------------------------------- deals

def max_deal_price(batch):
    ratio = rule(batch.listing.shop.country, "max_deal_ratio") / Decimal(100)
    return batch.listing.shop.country.q(batch.listing.price * ratio)


def post_deal(batch, qty, price, user):
    """Post a flagged batch as a deal (FR-53, FR-31)."""
    shop = batch.listing.shop
    country = shop.country
    if batch.status != "near_expiry":
        raise ValidationError("Only near-expiry batches can be posted as deals.")
    if batch.expiry_date < sellable_cutoff(country):
        raise ValidationError("This batch is below the minimum sellable shelf life.")
    if price > max_deal_price(batch):
        raise ValidationError(f"The deal price may not be above {max_deal_price(batch)} "
                              f"({rule(country, 'max_deal_ratio'):.0f}% of the regular price).")
    if price <= 0:
        raise ValidationError("Enter a price above zero.")
    free = batch.qty_on_hand - batch.qty_reserved - _deal_left(batch)
    if qty < 1 or qty > free:
        raise ValidationError(f"You can offer up to {free} units of this batch.")
    plan = shop.plan()
    active = Deal.objects.filter(batch__listing__shop=shop, status="active").count()
    if plan and active >= plan.deal_limit:
        raise ValidationError(f"Your {plan.name} plan allows {plan.deal_limit} active deals.")
    deal = Deal.objects.create(batch=batch, qty_posted=qty, qty_left=qty, price=price,
                               posted_by=user)
    Reminder.objects.filter(shop=shop, key=f"near_expiry:{batch.pk}").update(is_done=True)
    audit(user, "deal.post", deal, f"{batch.listing.product} lot {batch.lot_no}: {qty} at {price}",
          new={"qty": qty, "price": str(price)}, country=country)
    _deal_alerts(deal)
    return deal


def update_deal(deal, qty, price, user):
    """Reprice or change the quantity of a deal (FR-56)."""
    batch = deal.batch
    if price > max_deal_price(batch) or price <= 0:
        raise ValidationError(f"The deal price must be between 0 and {max_deal_price(batch)}.")
    others = _deal_left(batch) - deal.qty_left
    room = batch.qty_on_hand - batch.qty_reserved - others
    if qty < 0 or qty > room:
        raise ValidationError(f"You can offer up to {room} units of this batch.")
    old = {"qty": deal.qty_left, "price": str(deal.price)}
    deal.qty_left, deal.price = qty, price
    deal.qty_posted = max(deal.qty_posted, qty)
    deal.save()
    audit(user, "deal.update", deal, f"Deal {deal.pk} changed", old=old,
          new={"qty": qty, "price": str(price)}, country=batch.listing.shop.country)


def end_deal(deal, reason, user=None, status="ended"):
    deal.status = status
    deal.end_reason = reason
    deal.save(update_fields=["status", "end_reason"])
    audit(user, f"deal.{status}", deal, reason, country=deal.batch.listing.shop.country)


def _deal_alerts(deal):
    """Tell buyers who saved the supplier or the product (FR-67)."""
    from .models import SavedItem

    listing = deal.batch.listing
    saved = SavedItem.objects.filter(
        Q(shop=listing.shop) | Q(product=listing.product),
        buyer__country=listing.shop.country).select_related("buyer__user")
    notify([s.buyer.user for s in saved],
           f"New deal: {listing.product} from {listing.shop}, {deal.discount_pct}% off",
           url=f"/p/{listing.product_id}/", icon="bi-lightning-charge", email=False)


# ---------------------------------------------------------- daily expiry scan

def expiry_scan(country):
    """Flag near-expiry batches, end deals, expire batches (FR-51, FR-52, FR-55, FR-59, FR-38)."""
    t = today()
    window = rule_int(country, "near_expiry_days")
    cutoff = sellable_cutoff(country)
    counts = {"flagged": 0, "expired": 0, "deals_ended": 0, "withdrawn": 0}
    batches = Batch.objects.filter(listing__shop__country=country,
                                   status__in=["active", "near_expiry"]) \
        .select_related("listing__shop", "listing__product")
    for b in batches:
        if b.expiry_date <= t:
            b.status = "expired"
            b.save(update_fields=["status"])
            StockMovement.objects.create(batch=b, kind="expire", qty=0,
                                         note="Marked expired by the daily scan")
            for d in b.deals.filter(status="active"):
                end_deal(d, "Batch expired")
                counts["deals_ended"] += 1
            _remind(b.listing.shop, f"expired:{b.pk}", "dispose",
                    f"Lot {b.lot_no} of {b.listing.product} expired: dispose of "
                    f"{b.qty_on_hand - b.qty_reserved} units under the country's rules.",
                    "/seller/stock/")
            counts["expired"] += 1
            continue
        if b.expiry_date < cutoff:
            for d in b.deals.filter(status="active"):
                end_deal(d, "Below the minimum sellable shelf life")
                counts["deals_ended"] += 1
        if b.status == "active" and (b.expiry_date - t).days <= window:
            b.status = "near_expiry"
            b.flagged_at = t
            b.save(update_fields=["status", "flagged_at"])
            counts["flagged"] += 1
        if b.status == "near_expiry" and b.expiry_date >= cutoff and b.free_qty > 0 \
                and not b.deals.filter(status="active").exists():
            value = ""
            if b.unit_cost:
                value = f", cost value {country.q(b.unit_cost * b.free_qty)} {country.currency}"
            _remind(b.listing.shop, f"near_expiry:{b.pk}", "near_expiry",
                    f"{b.listing.product} lot {b.lot_no}: {b.free_qty} units expire on "
                    f"{b.expiry_date:%d %b %Y}{value}. Post a deal?",
                    f"/seller/deals/new/{b.pk}/")
    for d in Deal.objects.filter(status="active", qty_left=0,
                                 batch__listing__shop__country=country):
        end_deal(d, "Sold out")
        counts["deals_ended"] += 1
    for p in CatalogueProduct.objects.filter(country=country, status="active",
                                             registration_expiry__lt=t):
        p.status = "withdrawn"
        p.review_note = "Registration expired"
        p.save(update_fields=["status", "review_note"])
        shops = Shop.objects.filter(listings__product=p).distinct()
        for shop in shops:
            notify([m.user for m in shop.members.all()],
                   f"{p} was withdrawn: its registration expired. Its listing is hidden.",
                   url="/seller/listings/")
        counts["withdrawn"] += 1
    return counts


def _remind(shop, key, kind, text, url):
    Reminder.objects.get_or_create(shop=shop, key=key,
                                   defaults={"kind": kind, "text": text, "url": url})


# --------------------------------------------------------------- the basket

ADVICE = {
    "poultry": ["vaccines", "antibiotics", "vitamins", "disinfectants"],
    "cattle": ["antiparasitics", "vitamins", "vaccines", "antibiotics"],
    "sheep": ["antiparasitics", "vaccines", "vitamins"],
    "camel": ["antiparasitics", "vitamins", "antibiotics"],
    "horse": ["antiparasitics", "supplements", "vitamins"],
    "dog": ["antiparasitics", "pet-care", "supplements"],
    "cat": ["antiparasitics", "pet-care", "supplements"],
    "fish": ["water-care", "disinfectants"],
}


def suggest_basket(country, species, count, purpose):
    """A rule-based starter basket from listings in the buyer's country (FR-68, FR-69).

    It is advice only, never replaces a veterinarian, and the eligibility
    check still applies at checkout.
    """
    cats = ADVICE.get(species.slug, ["supplements"])
    listings = annotate(live_listings(country).filter(product__species=species,
                                                      product__rx_only=False)
                        .order_by("price"), country)
    picked, seen = [], set()
    for slug in cats:
        for listing in listings:
            if listing.product.category.slug == slug and listing.available > 0 \
                    and listing.product_id not in seen:
                qty = max(listing.min_qty, 1)
                if count >= 500:
                    qty = max(qty, 5)
                elif count >= 50:
                    qty = max(qty, 2)
                picked.append((listing, min(qty, listing.available)))
                seen.add(listing.product_id)
                break
    return picked
