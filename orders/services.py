"""Cart, checkout, the order state machine, payments, fulfilment and
after-sales. Every state change goes through here, inside a transaction,
with a timeline event, notifications and an audit entry."""
import random
import uuid
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Max
from django.utils import timezone

from core.rules import rule, rule_int
from core.services import audit, notify
from market.models import Batch, Deal, SellerRole, StockMovement
from market.services import annotate, deal_available, sellable_cutoff

from .models import (CartLine, CreditNote, Dispute, Invoice, Order, OrderEvent, OrderLine,
                     Payment, Prescription, Reservation, ReturnRequest, Review, Status)

STEP_TEXT = {
    Status.PLACED: "Order placed",
    Status.RX_REVIEW: "Waiting for the pharmacist to review the prescription",
    Status.ACCEPTED: "Accepted by the seller",
    Status.AWAITING_PAYMENT: "Accepted: waiting for your bank transfer",
    Status.PAID: "Payment confirmed",
    Status.DISPATCHED: "Dispatched",
    Status.DELIVERED: "Delivered",
    Status.COMPLETED: "Completed",
    Status.DECLINED: "Declined by the seller",
    Status.CANCELLED: "Cancelled",
    Status.EXPIRED: "Expired",
    Status.RETURN_REQUESTED: "Return requested",
    Status.DISPUTED: "Dispute opened",
}

ALLOWED = {
    Status.PLACED: {Status.ACCEPTED, Status.AWAITING_PAYMENT, Status.DECLINED,
                    Status.CANCELLED, Status.EXPIRED},
    Status.RX_REVIEW: {Status.PLACED, Status.CANCELLED, Status.EXPIRED, Status.DECLINED},
    Status.ACCEPTED: {Status.DISPATCHED, Status.CANCELLED},
    Status.AWAITING_PAYMENT: {Status.PAID, Status.EXPIRED, Status.CANCELLED},
    Status.PAID: {Status.DISPATCHED, Status.CANCELLED},
    Status.DISPATCHED: {Status.DELIVERED, Status.CANCELLED},
    Status.DELIVERED: {Status.COMPLETED, Status.RETURN_REQUESTED, Status.DISPUTED},
    Status.RETURN_REQUESTED: {Status.COMPLETED, Status.DISPUTED},
    Status.DISPUTED: {Status.COMPLETED},
}


def now():
    return timezone.now()


# --------------------------------------------------------------- helpers

def shop_staff(shop, *roles):
    return shop.members_with(*roles) if roles else [m.user for m in shop.members.all()]


def _event(order, status, text, user=None):
    OrderEvent.objects.create(order=order, status=status or "", text=text,
                              user=user if getattr(user, "is_authenticated", False) else None)


def _move(order, status, user=None, text=None, notify_roles=(), quiet=False):
    """Move an order to a new status (FR-80, FR-81)."""
    if status not in ALLOWED.get(order.status, set()):
        raise ValidationError(f"An order that is {order.get_status_display().lower()} "
                              f"cannot become {Status(status).label.lower()}.")
    old = order.status
    order.status = status
    order.save()
    _event(order, status, text or STEP_TEXT[status], user)
    audit(user, "order.status", order, f"{order.reference}: {old} to {status}",
          old={"status": old}, new={"status": status}, country=order.country)
    if not quiet:
        notify(order.buyer.user, f"{order.reference}: {text or STEP_TEXT[status]}",
               url=f"/orders/{order.reference}/", icon="bi-box-seam")
        notify(shop_staff(order.shop, *notify_roles) if notify_roles else shop_staff(order.shop),
               f"{order.reference}: {text or STEP_TEXT[status]}",
               url=f"/seller/orders/{order.reference}/", icon="bi-box-seam", email=False)


def _locked(order):
    return Order.objects.select_for_update().get(pk=order.pk)


# -------------------------------------------------------------- eligibility

def eligibility(buyer, product):
    """Whether a buyer may buy a product (FR-20, FR-66, FR-75).

    Returns ("ok" | "rx" | "blocked", explanation). "rx" means the line can
    be bought with a veterinary prescription that the shop's pharmacist approves.
    """
    if buyer is None:
        if product.is_restricted:
            return "blocked", "Sign in to buy restricted products."
        return "ok", ""
    if buyer.status == "suspended":
        return "blocked", "Your account is suspended."
    verified_business = buyer.is_business and buyer.is_verified
    if product.business_only and not (verified_business and buyer.business_only_permission):
        return "blocked", "For verified businesses with a trade licence only."
    if product.rx_only and not (verified_business and buyer.rx_permission):
        return "rx", "Prescription required: upload it at checkout."
    return "ok", ""


# --------------------------------------------------------------------- cart

def add_to_cart(buyer, listing, qty=1, deal=None):
    if listing.shop.country_id != buyer.country_id:
        raise ValidationError("This product is not sold in your country.")
    status, why = eligibility(buyer, listing.product)
    if status == "blocked":
        raise ValidationError(why)
    line, created = CartLine.objects.get_or_create(buyer=buyer, listing=listing, deal=deal,
                                                   defaults={"qty": 0})
    available = deal_available(deal) if deal else annotate([listing], buyer.country)[0].available
    new_qty = line.qty + qty
    if not created or qty < listing.min_qty:
        new_qty = max(new_qty, listing.min_qty)
    if new_qty > available:
        if line.qty == 0:
            line.delete()
        raise ValidationError(f"Only {available} available.")
    if listing.max_qty and new_qty > listing.max_qty:
        new_qty = listing.max_qty
    line.qty = new_qty
    line.save()
    return line


def set_cart_qty(line, qty):
    if qty <= 0:
        line.delete()
        return
    line.qty = qty
    line.save(update_fields=["qty"])


def cart_groups(buyer, area):
    """Cart lines grouped by shop, with every check of FR-70 to FR-72 and FR-75."""
    country = buyer.country
    lines = list(CartLine.objects.filter(buyer=buyer).select_related(
        "listing__shop", "listing__product", "deal__batch"))
    listings = annotate({l.listing for l in lines}, country)
    by_id = {l.pk: l for l in listings}
    groups = {}
    for line in lines:
        listing = by_id[line.listing_id]
        line.listing = listing
        g = groups.setdefault(listing.shop_id, {"shop": listing.shop, "lines": [],
                                                "subtotal": Decimal(0), "savings": Decimal(0)})
        line.available = deal_available(line.deal) if line.deal_id else listing.available
        line.eligibility, line.why = eligibility(buyer, listing.product)
        line.problem = ""
        if line.available <= 0:
            line.problem = "Out of stock"
        elif line.qty > line.available:
            line.problem = f"Only {line.available} available"
        elif line.eligibility == "blocked":
            line.problem = line.why
        g["lines"].append(line)
        g["subtotal"] += line.line_total
        if line.deal_id:
            g["savings"] += (listing.price - line.deal.price) * line.qty
    out = []
    for g in groups.values():
        shop = g["shop"]
        zone = shop.zone_for(area)
        g["zone"] = zone
        g["fee"] = zone.fee if zone else Decimal(0)
        g["total"] = country.q(g["subtotal"] + g["fee"])
        g["vat"] = country.vat_in(g["total"])
        g["shortfall"] = max(Decimal(0), shop.min_order_value - g["subtotal"])
        g["needs_rx"] = any(l.eligibility == "rx" for l in g["lines"])
        g["cold_chain"] = any(l.listing.product.cold_chain for l in g["lines"])
        g["has_deal"] = any(l.deal_id for l in g["lines"])
        cod_max = shop.cod_max_value or rule(country, "cod_max_value")
        g["methods"] = []
        if shop.accepts_bank:
            g["methods"].append(Order.BANK)
        if shop.accepts_cod and buyer.cod_allowed and g["total"] <= cod_max:
            g["methods"].append(Order.COD)
        g["cod_note"] = ""
        if shop.accepts_cod and Order.COD not in g["methods"]:
            g["cod_note"] = ("Cash on delivery is not available on your account."
                             if not buyer.cod_allowed else
                             f"Cash on delivery is limited to orders up to {country.q(cod_max)} "
                             f"{country.currency}.")
        g["problems"] = [l.problem for l in g["lines"] if l.problem]
        if area is None:
            g["problems"].append("Add a delivery address to see delivery options.")
        elif zone is None:
            g["problems"].append(f"{shop} does not deliver to {area.name}.")
        if g["shortfall"] > 0:
            g["problems"].append(f"Add {country.q(g['shortfall'])} {country.currency} more to reach "
                                 f"this shop's minimum order.")
        out.append(g)
    return out


# ----------------------------------------------------------------- checkout

def _reserve_line(line, user):
    """Reserve a line by FEFO, inside the caller's transaction (FR-74).

    Batches are locked with select_for_update, so two buyers can never be
    given the same unit.
    """
    country = line.order.country
    need = line.qty
    if line.deal_id:
        deal = Deal.objects.select_for_update().get(pk=line.deal_id)
        batch = Batch.objects.select_for_update().get(pk=deal.batch_id)
        if deal.status != "active" or batch.expiry_date < sellable_cutoff(country):
            raise ValidationError(f"The deal on {line.product_name} has ended.")
        free = min(deal.qty_left, batch.qty_on_hand - batch.qty_reserved)
        if need > free:
            raise ValidationError(f"Only {free} of {line.product_name} left on this deal.")
        deal.qty_left -= need
        deal.save(update_fields=["qty_left"])
        plan = [(batch, need)]
    else:
        batches = list(Batch.objects.select_for_update().filter(
            listing_id=line.listing_id, status__in=["active", "near_expiry"],
            expiry_date__gte=sellable_cutoff(country)).order_by("expiry_date", "id"))
        deals = {}
        for d in Deal.objects.filter(batch__in=batches, status="active"):
            deals[d.batch_id] = deals.get(d.batch_id, 0) + d.qty_left
        plan = []
        for b in batches:
            free = b.qty_on_hand - b.qty_reserved - deals.get(b.pk, 0)
            if free <= 0:
                continue
            take = min(free, need)
            plan.append((b, take))
            need -= take
            if need == 0:
                break
        if need > 0:
            raise ValidationError(f"Only {line.qty - need} of {line.product_name} are available.")
    for batch, qty in plan:
        Batch.objects.filter(pk=batch.pk).update(qty_reserved=F("qty_reserved") + qty)
        Reservation.objects.create(line=line, batch=batch, qty=qty)
        StockMovement.objects.create(batch=batch, kind="reserve", qty=-qty,
                                     reference=line.order.reference, user=user)


def _release_line(line, qty=None, user=None):
    """Release held stock of a line (all of it, or qty units, latest expiry first)."""
    remaining = qty
    for res in line.reservations.filter(status="held").order_by("-batch__expiry_date"):
        take = res.qty if remaining is None else min(res.qty, remaining)
        if take <= 0:
            break
        Batch.objects.filter(pk=res.batch_id).update(qty_reserved=F("qty_reserved") - take)
        StockMovement.objects.create(batch_id=res.batch_id, kind="release", qty=take,
                                     reference=line.order.reference, user=user)
        if line.deal_id:
            Deal.objects.filter(pk=line.deal_id, status="active") \
                .update(qty_left=F("qty_left") + take)
        if take == res.qty:
            res.status = "released"
            res.save(update_fields=["status"])
        else:
            res.qty -= take
            res.save(update_fields=["qty"])
        if remaining is not None:
            remaining -= take


def _release(order, user=None):
    for line in order.lines.all():
        _release_line(line, user=user)


def _reference(country):
    while True:
        ref = f"ZV-{country.code}-{random.randint(100000, 999999)}"
        if not Order.objects.filter(reference=ref).exists():
            return ref


def place_orders(buyer, address, choices, user, expiry_ack=False, cold_chain_ack=False,
                 prescription=None):
    """Turn the cart into one order per shop, reserving stock atomically (FR-73 to FR-77).

    ``choices`` maps shop id to payment method. ``prescription`` holds the
    uploaded file and details when any line needs one.
    """
    country = buyer.country
    groups = cart_groups(buyer, address.area)
    if not groups:
        raise ValidationError("Your cart is empty.")
    for g in groups:
        if g["problems"]:
            raise ValidationError(f"{g['shop']}: {g['problems'][0]}")
        method = choices.get(g["shop"].pk)
        if method not in g["methods"]:
            raise ValidationError(f"Choose how to pay {g['shop']}.")
        if g["has_deal"] and not expiry_ack:
            raise ValidationError("Confirm that you accept the expiry dates of the deal lines.")
        if g["cold_chain"] and not cold_chain_ack:
            raise ValidationError("Confirm that you can receive cold-chain products.")
        if g["needs_rx"] and not prescription:
            raise ValidationError("Upload the veterinary prescription for the prescription-only "
                                  "products.")
    checkout_ref = uuid.uuid4().hex[:10].upper()
    orders = []
    with transaction.atomic():
        for g in groups:
            shop = g["shop"]
            accept_by = now() + timedelta(hours=rule_int(country, "accept_hours"))
            order = Order.objects.create(
                reference=_reference(country), checkout_ref=checkout_ref, buyer=buyer, shop=shop,
                country=country, payment_method=choices[shop.pk], area=address.area,
                address_text=address.one_line, contact_phone=address.phone or user.mobile,
                subtotal=country.q(g["subtotal"]), delivery_fee=country.q(g["fee"]),
                total=g["total"], vat=g["vat"], savings=country.q(g["savings"]),
                delivery_hours=g["zone"].hours, expiry_ack=expiry_ack,
                cold_chain_ack=cold_chain_ack, accept_by=accept_by,
                status=Status.RX_REVIEW if g["needs_rx"] else Status.PLACED,
                delivery_code=f"{random.randint(0, 9999):04d}")
            for cl in g["lines"]:
                p = cl.listing.product
                line = OrderLine.objects.create(
                    order=order, listing=cl.listing, deal=cl.deal, product_name=p.name_en,
                    qty=cl.qty, ordered_qty=cl.qty, unit_price=cl.unit_price,
                    regular_price=cl.listing.price, rx_only=p.rx_only,
                    business_only=p.business_only, cold_chain=p.cold_chain,
                    needs_prescription=cl.eligibility == "rx")
                _reserve_line(line, user)
            if g["needs_rx"]:
                Prescription.objects.create(order=order, **prescription)
            Payment.objects.create(order=order, method=order.payment_method, amount=order.total,
                                   status="awaiting" if order.payment_method == Order.BANK
                                   else "pending_cod")
            _event(order, Status.PLACED, "Order placed", user)
            if g["needs_rx"]:
                _event(order, Status.RX_REVIEW, STEP_TEXT[Status.RX_REVIEW])
            audit(user, "order.place", order, f"{order.reference} to {shop}: {order.total}",
                  new={"total": str(order.total), "method": order.payment_method},
                  country=country)
            orders.append(order)
        CartLine.objects.filter(buyer=buyer).delete()
    for order in orders:
        roles = (SellerRole.PHARMACIST,) if order.status == Status.RX_REVIEW else \
            (SellerRole.SALES,)
        notify(shop_staff(order.shop, *roles), f"New order {order.reference}: "
               f"{order.total} {country.currency}", url=f"/seller/orders/{order.reference}/",
               icon="bi-bag-check")
    notify(user, f"{len(orders)} order(s) placed", url="/orders/", icon="bi-bag-check",
           email=True)
    return orders


# ---------------------------------------------------------- seller actions

def review_prescription(order, approve, note, user):
    """The Responsible Pharmacist approves or rejects (FR-77)."""
    with transaction.atomic():
        order = _locked(order)
        if order.status != Status.RX_REVIEW:
            raise ValidationError("This order is not waiting for a prescription review.")
        rx = order.prescriptions.order_by("-uploaded_at").first()
        rx.decision = "approved" if approve else "rejected"
        rx.note = note
        rx.reviewed_by = user
        rx.save()
        if approve:
            _move(order, Status.PLACED, user, "Prescription approved by the pharmacist")
            return order
        for line in order.lines.filter(needs_prescription=True):
            _release_line(line, user=user)
            line.qty = 0
            line.save(update_fields=["qty"])
        if not order.active_lines():
            order.close_reason = f"Prescription rejected: {note}"
            _move(order, Status.CANCELLED, user, f"Prescription rejected: {note}")
            return order
        _recalculate(order)
        _move(order, Status.PLACED, user,
              f"Prescription rejected ({note}); prescription-only lines removed")
    return order


def _recalculate(order):
    country = order.country
    lines = order.active_lines()
    order.subtotal = country.q(sum(l.line_total for l in lines))
    order.savings = country.q(sum((l.regular_price - l.unit_price) * l.qty for l in lines))
    order.total = country.q(order.subtotal + order.delivery_fee)
    order.vat = country.vat_in(order.total)
    order.save()
    Payment.objects.filter(order=order).update(amount=order.total)


def accept(order, user, quantities=None):
    """Accept, fully or partly (FR-78, FR-79)."""
    with transaction.atomic():
        order = _locked(order)
        if order.status != Status.PLACED:
            raise ValidationError("Only placed orders can be accepted.")
        if order.accept_by and order.accept_by < now():
            raise ValidationError("The acceptance window has passed.")
        changed = []
        for line in order.lines.all():
            if quantities and line.pk in quantities:
                new = max(0, min(int(quantities[line.pk]), line.qty))
                if new < line.qty:
                    _release_line(line, line.qty - new, user)
                    changed.append(f"{line.product_name} {line.qty} to {new}")
                    line.qty = new
                    line.save(update_fields=["qty"])
        if not order.active_lines():
            raise ValidationError("Keep at least one line, or decline the order.")
        if changed:
            _recalculate(order)
        order.accepted_at = now()
        if order.payment_method == Order.BANK:
            order.pay_by = now() + timedelta(hours=rule_int(order.country, "pay_hours"))
            order.save()
            _event(order, Status.ACCEPTED, "Accepted by the seller", user)
            _move(order, Status.AWAITING_PAYMENT, user)
        else:
            order.save()
            _move(order, Status.ACCEPTED, user, "Accepted: ready for dispatch, pay cash on delivery")
        if changed:
            _event(order, "", "Quantities reduced: " + "; ".join(changed), user)
            notify(order.buyer.user, f"{order.reference}: the seller reduced "
                   + "; ".join(changed), url=f"/orders/{order.reference}/")
    return order


def decline(order, user, reason):
    with transaction.atomic():
        order = _locked(order)
        if not reason:
            raise ValidationError("Give a reason for declining.")
        _release(order, user)
        order.close_reason = reason
        _move(order, Status.DECLINED, user, f"Declined: {reason}")
    return order


def submit_receipt(order, file, transfer_ref, user):
    """The buyer uploads the bank transfer receipt (FR-84, FR-86)."""
    with transaction.atomic():
        order = _locked(order)
        pay = order.payment
        if order.status != Status.AWAITING_PAYMENT or pay.status not in ("awaiting", "rejected"):
            raise ValidationError("This order is not waiting for a transfer receipt.")
        if pay.attempts >= 2:
            raise ValidationError("You can upload a corrected receipt only once.")
        pay.receipt = file
        pay.transfer_ref = transfer_ref
        pay.status = "submitted"
        pay.attempts += 1
        pay.submitted_at = now()
        pay.save()
        _event(order, "", "Transfer receipt uploaded", user)
        audit(user, "payment.receipt", pay, f"{order.reference}: receipt uploaded",
              country=order.country)
    notify(shop_staff(order.shop, SellerRole.FINANCE),
           f"{order.reference}: transfer receipt to confirm",
           url=f"/seller/orders/{order.reference}/", icon="bi-bank")
    return order


def confirm_payment(order, user):
    with transaction.atomic():
        order = _locked(order)
        pay = order.payment
        if pay.status != "submitted":
            raise ValidationError("There is no receipt to confirm.")
        pay.status = "confirmed"
        pay.confirmed_by = user
        pay.confirmed_at = now()
        pay.save()
        order.paid_at = now()
        order.save()
        _move(order, Status.PAID, user)
        issue_invoice(order)
    return order


def reject_payment(order, user, reason):
    with transaction.atomic():
        order = _locked(order)
        pay = order.payment
        if pay.status != "submitted":
            raise ValidationError("There is no receipt to reject.")
        if not reason:
            raise ValidationError("Give a reason.")
        pay.status = "rejected"
        pay.reject_reason = reason
        pay.save()
        _event(order, "", f"Receipt rejected: {reason}", user)
        audit(user, "payment.reject", pay, f"{order.reference}: {reason}", country=order.country)
    notify(order.buyer.user, f"{order.reference}: your receipt was rejected ({reason}). "
           "You can upload a corrected receipt once.", url=f"/orders/{order.reference}/")
    return order


def issue_invoice(order):
    """Invoice in the shop's name, with VAT where it applies (FR-89)."""
    if hasattr(order, "invoice"):
        return order.invoice
    shop = order.shop
    last = Invoice.objects.filter(order__shop=shop).count()
    return Invoice.objects.create(order=order, number=f"INV-{shop.pk:03d}-{last + 1:05d}",
                                  vat=order.vat, total=order.total)


def dispatch(order, user, courier, tracking="", cold_chain_packed=False, lots_confirmed=False):
    """Dispatch: confirm lots, cold-chain packing, deduct stock (FR-92 to FR-95)."""
    with transaction.atomic():
        order = _locked(order)
        if order.status not in (Status.PAID, Status.ACCEPTED):
            raise ValidationError("Only paid bank transfer orders and accepted cash orders can "
                                  "be dispatched.")
        if not lots_confirmed:
            raise ValidationError("Confirm the lot numbers on the pick list.")
        if order.has_cold_chain and not cold_chain_packed:
            raise ValidationError("Confirm the cold-chain packing.")
        if not courier:
            raise ValidationError("Enter the driver or courier.")
        for line in order.lines.all():
            for res in line.reservations.filter(status="held"):
                Batch.objects.filter(pk=res.batch_id).update(
                    qty_reserved=F("qty_reserved") - res.qty,
                    qty_on_hand=F("qty_on_hand") - res.qty)
                StockMovement.objects.create(batch_id=res.batch_id, kind="dispatch",
                                             qty=-res.qty, reference=order.reference, user=user)
                res.status = "dispatched"
                res.save(update_fields=["status"])
            line.lot_confirmed = True
            line.save(update_fields=["lot_confirmed"])
        order.courier, order.tracking = courier, tracking
        order.cold_chain_packed = cold_chain_packed
        order.dispatched_at = now()
        order.save()
        _move(order, Status.DISPATCHED, user,
              f"Dispatched with {courier}" + (f" (tracking {tracking})" if tracking else ""))
    return order


def mark_delivered(order, user, by_buyer=False, code=""):
    """Delivery confirmed by the buyer, or by the seller with the buyer's code (FR-97)."""
    with transaction.atomic():
        order = _locked(order)
        if order.status != Status.DISPATCHED:
            raise ValidationError("Only dispatched orders can be delivered.")
        if not by_buyer and code.strip() != order.delivery_code:
            raise ValidationError("The delivery code does not match. Ask the buyer for the "
                                  "4-digit code on their order.")
        order.delivered_at = now()
        order.save()
        _move(order, Status.DELIVERED, user,
              "Delivery confirmed by the buyer" if by_buyer else "Delivered (code confirmed)")
    return order


def record_cash(order, amount, user):
    """Record cash collected on delivery, flagging any difference (FR-87)."""
    with transaction.atomic():
        order = _locked(order)
        pay = order.payment
        if order.payment_method != Order.COD or pay.status != "pending_cod":
            raise ValidationError("No cash is due on this order.")
        if order.status not in (Status.DISPATCHED, Status.DELIVERED):
            raise ValidationError("Record cash once the order is with the courier.")
        pay.collected_amount = amount
        pay.status = "collected"
        pay.confirmed_by = user
        pay.confirmed_at = now()
        pay.save()
        order.paid_at = now()
        order.save()
        diff = pay.difference
        text = f"Cash collected: {amount} {order.country.currency}"
        if diff:
            text += f" (difference {diff:+} against the order total)"
        _event(order, "", text, user)
        audit(user, "payment.cash", pay, f"{order.reference}: {text}", country=order.country)
        if order.status == Status.DISPATCHED:
            order.delivered_at = now()
            order.save()
            _move(order, Status.DELIVERED, user, "Delivered, cash collected")
        issue_invoice(order)
    return order


def cod_refused(order, user, note=""):
    """The buyer refused a cash-on-delivery order; stock goes back (FR-88)."""
    with transaction.atomic():
        order = _locked(order)
        if order.payment_method != Order.COD or order.status != Status.DISPATCHED:
            raise ValidationError("Only dispatched cash orders can be marked refused.")
        for line in order.lines.all():
            for res in line.reservations.filter(status="dispatched"):
                Batch.objects.filter(pk=res.batch_id).update(qty_on_hand=F("qty_on_hand") + res.qty)
                StockMovement.objects.create(batch_id=res.batch_id, kind="adjust", qty=res.qty,
                                             reason="return", note="Refused on delivery",
                                             reference=order.reference, user=user)
        buyer = order.buyer
        buyer.refused_cod += 1
        if buyer.refused_cod > rule_int(order.country, "cod_refusal_limit"):
            buyer.cod_allowed = False
        buyer.save(update_fields=["refused_cod", "cod_allowed"])
        order.close_reason = "Refused on delivery" + (f": {note}" if note else "")
        _move(order, Status.CANCELLED, user, order.close_reason)
    return order


def cancel(order, user, reason, by="buyer"):
    """Cancel before dispatch (FR-99, FR-100)."""
    with transaction.atomic():
        order = _locked(order)
        if by == "buyer" and order.status not in (Status.PLACED, Status.RX_REVIEW):
            raise ValidationError("After acceptance, ask the seller to cancel.")
        if order.status in (Status.DISPATCHED,) or order.status not in OPEN:
            raise ValidationError("This order can no longer be cancelled.")
        if by == "seller" and not reason:
            raise ValidationError("Give a reason.")
        _release(order, user)
        order.close_reason = reason or "Cancelled by the buyer"
        order.cancel_requested = False
        _move(order, Status.CANCELLED, user, f"Cancelled by the {by}: {order.close_reason}")
        if hasattr(order, "invoice"):
            issue_credit_note(order.invoice, order.invoice.total, "Order cancelled after payment",
                              user)
    return order


OPEN = {Status.PLACED, Status.RX_REVIEW, Status.ACCEPTED, Status.AWAITING_PAYMENT, Status.PAID}


def request_cancel(order, user, reason):
    order.refresh_from_db()
    if order.status not in (Status.ACCEPTED, Status.AWAITING_PAYMENT, Status.PAID):
        raise ValidationError("This order cannot be cancelled now.")
    order.cancel_requested = True
    order.save(update_fields=["cancel_requested"])
    _event(order, "", f"Buyer asked to cancel: {reason}", user)
    notify(shop_staff(order.shop, SellerRole.SALES), f"{order.reference}: buyer asks to cancel",
           url=f"/seller/orders/{order.reference}/")


def issue_credit_note(invoice, amount, reason, user, refund_ref=""):
    """Credit note against the original invoice (FR-90)."""
    n = CreditNote.objects.filter(invoice__order__shop=invoice.order.shop).count() + 1
    cn = CreditNote.objects.create(invoice=invoice, number=f"CN-{invoice.order.shop_id:03d}-{n:05d}",
                                   amount=amount, reason=reason, refund_ref=refund_ref,
                                   issued_by=user)
    invoice.credited += amount
    invoice.save(update_fields=["credited"])
    audit(user, "invoice.credit", cn, f"{cn.number} on {invoice.number}: {amount}",
          country=invoice.order.country)
    return cn


# ------------------------------------------------------------- after-sales

RX_RETURN_REASONS = {"wrong_item", "damaged", "defective", "expired"}


def request_return(order, user, reason, details, photo=None):
    """Return within the window; Rx and cold-chain only for faults (FR-101)."""
    with transaction.atomic():
        order = _locked(order)
        if order.status != Status.DELIVERED:
            raise ValidationError("Returns can be requested for delivered orders.")
        days = rule_int(order.country, "return_days")
        if order.delivered_at and order.delivered_at < now() - timedelta(days=days):
            raise ValidationError(f"The {days}-day return window has passed.")
        restricted = any(l.rx_only or l.cold_chain for l in order.active_lines())
        if restricted and reason not in RX_RETURN_REASONS:
            raise ValidationError("Prescription-only and cold-chain products can only be returned "
                                  "if wrong, damaged, defective or expired on arrival.")
        ret = ReturnRequest.objects.create(order=order, reason=reason, details=details,
                                           photo=photo or "")
        _move(order, Status.RETURN_REQUESTED, user,
              f"Return requested: {ret.get_reason_display()}", notify_roles=(SellerRole.SALES,))
    return ret


def decide_return(ret, approve, resolution, note, user, refund_ref=""):
    with transaction.atomic():
        order = _locked(ret.order)
        if ret.status != "requested":
            raise ValidationError("This return was already decided.")
        if not approve and not note:
            raise ValidationError("Give a reason for rejecting the return.")
        ret.status = "approved" if approve else "rejected"
        ret.resolution = resolution if approve else ""
        ret.decision_note = note
        ret.decided_by = user
        ret.decided_at = now()
        ret.save()
        if approve:
            if resolution == "refund":
                inv = issue_invoice(order)
                issue_credit_note(inv, order.total - inv.credited, f"Return: {ret.get_reason_display()}",
                                  user, refund_ref)
            order.completed_at = now()
            _move(order, Status.COMPLETED, user,
                  f"Return approved ({'refund' if resolution == 'refund' else 'replacement'})")
        else:
            _event(order, "", f"Return rejected: {note}. You can open a dispute.", user)
            notify(order.buyer.user, f"{order.reference}: return rejected ({note}). You can open "
                   "a dispute.", url=f"/orders/{order.reference}/")
    return ret


def open_dispute(order, user, reason):
    """Open a dispute for the Support Agent to mediate (FR-103)."""
    with transaction.atomic():
        order = _locked(order)
        ret = order.returns.order_by("-created_at").first()
        hours = rule_int(order.country, "return_response_hours")
        allowed = order.status == Status.DELIVERED or (
            order.status == Status.RETURN_REQUESTED and ret and
            (ret.status == "rejected" or ret.created_at < now() - timedelta(hours=hours)))
        if not allowed:
            raise ValidationError("A dispute can be opened after a rejected return, an unanswered "
                                  "return, or for a delivery problem.")
        d = Dispute.objects.create(order=order, opened_by=user, reason=reason)
        _move(order, Status.DISPUTED, user, "Dispute opened: Zoovita support will mediate")
    return d


def close_dispute(dispute, user, outcome, note, warn_shop=False):
    with transaction.atomic():
        order = _locked(dispute.order)
        dispute.status = "closed"
        dispute.agent = user
        dispute.outcome = outcome
        dispute.outcome_note = note
        dispute.warned_shop = warn_shop
        dispute.closed_at = now()
        dispute.save()
        if warn_shop:
            shop = order.shop
            shop.warnings += 1
            shop.save(update_fields=["warnings"])
        if outcome == "refund":
            inv = issue_invoice(order)
            if inv.total > inv.credited:
                issue_credit_note(inv, inv.total - inv.credited, "Dispute outcome: refund", user)
        order.completed_at = now()
        _move(order, Status.COMPLETED, user, f"Dispute closed: {note}")
        audit(user, "dispute.close", dispute, f"{order.reference}: {outcome}", country=order.country)
    return dispute


def leave_review(order, user, shop_rating, product_rating, text):
    order.refresh_from_db()
    if not (1 <= shop_rating <= 5 and 1 <= product_rating <= 5):
        raise ValidationError("Ratings are from 1 to 5.")
    if order.status != Status.COMPLETED and order.status != Status.DELIVERED:
        raise ValidationError("You can review an order once it is delivered.")
    if hasattr(order, "review"):
        raise ValidationError("You already reviewed this order.")
    return Review.objects.create(order=order, shop_rating=shop_rating,
                                 product_rating=product_rating, text=text)


# --------------------------------------------------------------- daily jobs

def expire_windows(country):
    """Cancel unaccepted and unpaid orders, complete delivered ones (FR-78, FR-84, FR-98)."""
    t = now()
    counts = {"unaccepted": 0, "unpaid": 0, "completed": 0}
    for order in Order.objects.filter(country=country, status__in=[Status.PLACED,
                                                                   Status.RX_REVIEW],
                                      accept_by__lt=t):
        with transaction.atomic():
            _release(order)
            order.close_reason = "Not accepted in time"
            _move(order, Status.EXPIRED, None, "Expired: the seller did not answer in time")
        counts["unaccepted"] += 1
    for order in Order.objects.filter(country=country, status=Status.AWAITING_PAYMENT,
                                      pay_by__lt=t).exclude(payment__status="submitted"):
        with transaction.atomic():
            _release(order)
            order.close_reason = "Not paid in time"
            _move(order, Status.EXPIRED, None, "Expired: no transfer receipt in time")
        counts["unpaid"] += 1
    cutoff = t - timedelta(days=rule_int(country, "auto_complete_days"))
    for order in Order.objects.filter(country=country, status=Status.DELIVERED,
                                      delivered_at__lt=cutoff):
        order.completed_at = t
        _move(order, Status.COMPLETED, None, "Completed automatically", quiet=True)
        counts["completed"] += 1
    return counts


def remind_windows(country):
    """Remind buyers to pay before the window closes (FR-85)."""
    soon = now() + timedelta(hours=12)
    for order in Order.objects.filter(country=country, status=Status.AWAITING_PAYMENT,
                                      pay_by__lt=soon, payment__status="awaiting"):
        notify(order.buyer.user, f"{order.reference}: upload your transfer receipt before "
               f"{timezone.localtime(order.pay_by):%d %b %H:%M}", url=f"/orders/{order.reference}/")


def subscription_job(country):
    """Expire subscriptions past their grace period and remind renewals (FR-30)."""
    from market.models import Subscription

    t = timezone.localdate()
    grace = rule_int(country, "grace_days")
    expired = 0
    for sub in Subscription.objects.filter(shop__country=country, status="active",
                                           end__lt=t - timedelta(days=grace)):
        sub.status = "expired"
        sub.save(update_fields=["status"])
        expired += 1
        notify(shop_staff(sub.shop, SellerRole.OWNER), f"{sub.shop}: your subscription has "
               "expired and your listings are hidden. Renew to publish them again.",
               url="/seller/shop/subscription/")
    for days in (14, 7, 1):
        for sub in Subscription.objects.filter(shop__country=country, status="active",
                                               end=t + timedelta(days=days)):
            notify(shop_staff(sub.shop, SellerRole.OWNER),
                   f"{sub.shop}: your {sub.plan.name} plan renews in {days} day(s).",
                   url="/seller/shop/subscription/", email=False)
    return {"subscriptions_expired": expired}


def run_daily_jobs(country):
    """All the daily jobs of FR-121 for one country."""
    from market.services import expiry_scan

    out = {}
    out.update(expiry_scan(country))
    out.update(expire_windows(country))
    out.update(subscription_job(country))
    remind_windows(country)
    return out
