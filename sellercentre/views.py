"""Seller centre website and app (UC-09 to UC-22, UC-33 to UC-50)."""
import secrets
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.db.models import Count, F, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from core.auth import check_code, issue_code
from core.models import Area, Country, OneTimeCode, User
from core.rules import rule_int
from core.services import audit, notify
from core.views import DEMO_PASSWORD, private_file, safe_next
from market import services as msv
from market.models import (Batch, CatalogueProduct, Deal, DeliveryZone, Listing, Reminder,
                           SellerRole, Shop, ShopDocument, ShopMember, StockMovement,
                           Subscription, SubscriptionPlan)
from orders import services as osv
from orders.documents import excel, invoice_pdf
from orders.models import Message, Order, OrderLine, Payment, ReturnRequest, Review, Status
from storefront.forms import StyledForm, StyledModelForm, check_upload, style
from storefront.views import demo_cards, shop_metrics

R = SellerRole


# ------------------------------------------------------------------ access

def seller_required(*roles):
    """Signed in with the one-time code, acting for one shop, with a role (FR-03, FR-06)."""
    def deco(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated or not request.session.get("otp_ok"):
                return redirect(f"/seller/login/?next={request.get_full_path()}")
            members = list(ShopMember.objects.filter(user=user).select_related("shop__country"))
            if not members:
                return redirect("/seller/apply/")
            sid = request.session.get("shop_id")
            member = next((m for m in members if m.shop_id == sid), members[0])
            request.session["shop_id"] = member.shop_id
            request.shop = member.shop
            request.member = member
            request.members = members
            request.country = member.shop.country
            if roles and not member.has_role(*roles):
                messages.error(request, "Your role in this shop does not allow that.")
                return redirect("/seller/")
            return view(request, *args, **kwargs)
        return wrapper
    return deco


def can(request, *roles):
    return request.member.has_role(*roles)


def _fail(request, err):
    messages.error(request, " ".join(getattr(err, "messages", [str(err)])))


def ctx(request, **kw):
    """Counts for the sidebar badges."""
    shop = request.shop
    orders = Order.objects.filter(shop=shop)
    kw.update({
        "shop": shop, "member": request.member, "members": request.members,
        "COUNTRY": shop.country,
        "n_accept": orders.filter(status=Status.PLACED).count(),
        "n_rx": orders.filter(status=Status.RX_REVIEW).count(),
        "n_pay": orders.filter(status=Status.AWAITING_PAYMENT, payment__status="submitted").count(),
        "n_dispatch": orders.filter(Q(status=Status.PAID) | Q(status=Status.ACCEPTED)).count(),
        "n_returns": orders.filter(status__in=[Status.RETURN_REQUESTED]).count(),
        "n_reminders": shop.reminders.filter(is_done=False).exclude(
            snoozed_until__gt=timezone.localdate()).count(),
        "n_messages": Message.objects.filter(shop=shop, from_shop=False, is_read=False).count(),
    })
    return kw


# ------------------------------------------------------------- dashboard

@seller_required()
def dashboard(request):
    """UC-49: what needs doing today (FR-108, FR-109)."""
    shop = request.shop
    country = shop.country
    orders = Order.objects.filter(shop=shop)
    since = timezone.now() - timedelta(days=30)
    live = orders.exclude(status__in=[Status.DECLINED, Status.CANCELLED, Status.EXPIRED])
    sales = live.filter(placed_at__gte=since).aggregate(s=Sum("total"), n=Count("id"))
    deal_sales = OrderLine.objects.filter(order__in=live.filter(placed_at__gte=since),
                                          deal__isnull=False).aggregate(
        s=Sum(F("qty") * F("unit_price")))["s"] or 0
    near = Batch.objects.filter(listing__shop=shop, status="near_expiry",
                                expiry_date__gte=msv.sellable_cutoff(country))
    near_no_deal = [b for b in near.prefetch_related("deals").select_related("listing__product")
                    if b.free_qty > 0 and not any(d.status == "active" for d in b.deals.all())]
    # Daily sales for the chart.
    days = []
    for i in range(13, -1, -1):
        d = timezone.localdate() - timedelta(days=i)
        total = live.filter(placed_at__date=d).aggregate(s=Sum("total"))["s"] or 0
        days.append((d.strftime("%d %b"), float(total)))
    reminders = shop.reminders.filter(is_done=False).exclude(
        snoozed_until__gt=timezone.localdate())[:8]
    sub = shop.active_subscription()
    return render(request, "seller/dashboard.html", ctx(
        request, sales=sales, deal_sales=deal_sales, near_no_deal=near_no_deal[:6],
        n_near=len(near_no_deal), active_deals=Deal.objects.filter(
            batch__listing__shop=shop, status="active").count(),
        days=days, reminders=reminders, sub=sub, metrics=shop_metrics(shop),
        urgent=orders.filter(status=Status.PLACED).order_by("accept_by")[:5],
        rating=shop.rating(), low_stock=_low_stock(shop)[:5]))


def _low_stock(shop):
    listings = msv.annotate(shop.listings.filter(is_active=True).select_related("product"),
                            shop.country)
    return [l for l in listings if l.available <= rule_int(shop.country, "low_stock")]


@seller_required()
@require_POST
def reminder_action(request, pk):
    r = get_object_or_404(Reminder, pk=pk, shop=request.shop)
    if request.POST.get("action") == "snooze":
        r.snoozed_until = timezone.localdate() + timedelta(days=7)
    else:
        r.is_done = True
    r.save()
    return redirect(safe_next(request, "/seller/"))


@seller_required()
def switch_shop(request, pk):
    """FR-26: one user, several shops."""
    member = get_object_or_404(ShopMember, user=request.user, shop_id=pk)
    request.session["shop_id"] = member.shop_id
    messages.info(request, f"You are now working in {member.shop} ({member.shop.country}).")
    return redirect("/seller/")


# ----------------------------------------------------------------- orders

TABS = [("accept", "To accept"), ("rx", "Prescriptions"), ("payments", "Payments to confirm"),
        ("dispatch", "To dispatch"), ("transit", "On the way"), ("returns", "Returns"),
        ("all", "All")]


@seller_required()
def orders(request):
    shop = request.shop
    tab = request.GET.get("tab", "accept")
    qs = Order.objects.filter(shop=shop).select_related("buyer__user", "payment", "area")
    filters = {
        "accept": Q(status=Status.PLACED), "rx": Q(status=Status.RX_REVIEW),
        "payments": Q(status=Status.AWAITING_PAYMENT),
        "dispatch": Q(status__in=[Status.PAID, Status.ACCEPTED]),
        "transit": Q(status=Status.DISPATCHED),
        "returns": Q(status__in=[Status.RETURN_REQUESTED, Status.DISPUTED]) | Q(cancel_requested=True),
        "all": Q(),
    }
    qs = qs.filter(filters.get(tab, Q()))
    qs = qs.order_by("placed_at") if tab in ("accept", "dispatch", "rx") else qs.order_by("-placed_at")
    counts = {k: Order.objects.filter(shop=shop).filter(f).count() for k, f in filters.items()}
    return render(request, "seller/orders.html", ctx(
        request, orders=qs[:200], tab=tab, tabs=[(k, l, counts[k]) for k, l in TABS]))


@seller_required()
def order_detail(request, ref):
    """UC-33, UC-34, UC-36, UC-37, UC-39, UC-41, UC-42, UC-44."""
    order = get_object_or_404(Order.objects.select_related("buyer__user", "payment", "area"),
                              reference=ref, shop=request.shop)
    u = request.user
    if request.method == "POST":
        a = request.POST.get("action")
        try:
            if a == "accept" and can(request, R.SALES):
                qtys = {line.pk: request.POST.get(f"qty_{line.pk}", line.qty)
                        for line in order.lines.all()}
                osv.accept(order, u, qtys)
                messages.success(request, "Order accepted. The buyer has been notified.")
            elif a == "decline" and can(request, R.SALES):
                osv.decline(order, u, request.POST.get("reason", "").strip())
                messages.success(request, "Order declined and stock released.")
            elif a in ("rx_approve", "rx_reject") and can(request, R.PHARMACIST):
                osv.review_prescription(order, a == "rx_approve",
                                        request.POST.get("note", "").strip(), u)
                messages.success(request, "Prescription decision recorded.")
            elif a == "pay_confirm" and can(request, R.FINANCE):
                osv.confirm_payment(order, u)
                messages.success(request, "Payment confirmed and invoice issued.")
            elif a == "pay_reject" and can(request, R.FINANCE):
                osv.reject_payment(order, u, request.POST.get("reason", "").strip())
                messages.success(request, "Receipt rejected. The buyer can upload a corrected one.")
            elif a == "dispatch" and can(request, R.WAREHOUSE):
                osv.dispatch(order, u, request.POST.get("courier", "").strip(),
                             request.POST.get("tracking", "").strip(),
                             bool(request.POST.get("cold_packed")),
                             bool(request.POST.get("lots_ok")))
                messages.success(request, "Dispatched. Stock deducted from the batches.")
            elif a == "delivered" and can(request, R.WAREHOUSE, R.SALES):
                osv.mark_delivered(order, u, code=request.POST.get("code", ""))
                messages.success(request, "Delivery recorded.")
            elif a == "cash" and can(request, R.FINANCE, R.WAREHOUSE):
                osv.record_cash(order, Decimal(request.POST.get("amount") or "0"), u)
                messages.success(request, "Cash recorded and invoice issued.")
            elif a == "refused" and can(request, R.WAREHOUSE, R.SALES):
                osv.cod_refused(order, u, request.POST.get("note", ""))
                messages.success(request, "Recorded as refused. Stock returned to its batches.")
            elif a == "cancel" and can(request, R.SALES):
                osv.cancel(order, u, request.POST.get("reason", "").strip(), by="seller")
                messages.success(request, "Order cancelled.")
            elif a in ("return_approve", "return_reject") and can(request, R.SALES):
                ret = get_object_or_404(ReturnRequest, pk=request.POST.get("return"), order=order)
                osv.decide_return(ret, a == "return_approve", request.POST.get("resolution", "refund"),
                                  request.POST.get("note", "").strip(), u,
                                  request.POST.get("refund_ref", "").strip())
                messages.success(request, "Return decision recorded.")
            elif a == "refund_ref" and can(request, R.FINANCE):
                cn = get_object_or_404(order.invoice.credit_notes, pk=request.POST.get("cn"))
                cn.refund_ref = request.POST.get("refund_ref", "")[:60]
                cn.save(update_fields=["refund_ref"])
                messages.success(request, "Refund reference saved.")
            elif a == "message":
                body = request.POST.get("body", "").strip()
                if body:
                    Message.objects.create(shop=request.shop, buyer=order.buyer, order=order,
                                           sender=u, from_shop=True, body=body)
                    notify(order.buyer.user, f"{request.shop}: new message about {order.reference}",
                           url=f"/orders/{order.reference}/#messages", email=False)
            elif a == "reply" and can(request, R.SALES):
                review = order.review
                if not review.shop_reply:
                    review.shop_reply = request.POST.get("reply", "").strip()
                    review.save(update_fields=["shop_reply"])
            else:
                messages.error(request, "Your role in this shop does not allow that.")
        except (ValidationError, InvalidOperation, ValueError) as e:
            _fail(request, e)
        return redirect(f"/seller/orders/{order.reference}/")
    lines = order.lines.select_related("listing__product", "deal__batch").prefetch_related(
        "reservations__batch")
    return render(request, "seller/order_detail.html", ctx(
        request, order=order, lines=lines, events=order.events.all(),
        rx=order.prescriptions.order_by("-uploaded_at").first(), returns=order.returns.all(),
        thread=Message.objects.filter(shop=request.shop, buyer=order.buyer, order=order),
        buyer=order.buyer, cn=order.invoice.credit_notes.all() if hasattr(order, "invoice") else []))


@seller_required()
def order_file(request, ref, kind):
    order = get_object_or_404(Order, reference=ref, shop=request.shop)
    if kind == "receipt":
        return private_file(order.payment.receipt)
    if kind == "prescription":
        rx = order.prescriptions.order_by("-uploaded_at").first()
        return private_file(rx.file if rx else None)
    if kind == "invoice" and hasattr(order, "invoice"):
        return invoice_pdf(order.invoice)
    if kind == "picklist":
        return render(request, "seller/picklist.html", ctx(
            request, order=order, lines=order.lines.prefetch_related("reservations__batch")))
    if kind == "return":
        ret = order.returns.filter(pk=request.GET.get("id")).first()
        return private_file(ret.photo if ret else None)
    raise Http404


# --------------------------------------------------------- listings, stock

class ListingForm(StyledModelForm):
    class Meta:
        model = Listing
        fields = ["sku", "price", "min_qty", "max_qty", "is_active"]
        labels = {"is_active": "On sale", "sku": "Your SKU"}


@seller_required()
def listings(request):
    shop = request.shop
    q = request.GET.get("q", "")
    qs = shop.listings.select_related("product__category")
    if q:
        qs = qs.filter(Q(product__name_en__icontains=q) | Q(sku__icontains=q))
    items = msv.annotate(qs, shop.country)
    plan = shop.plan()
    return render(request, "seller/listings.html", ctx(
        request, listings=items, q=q, plan=plan,
        n_active=shop.listings.filter(is_active=True).count()))


@seller_required(R.SALES)
def listing_new(request):
    """UC-17: list a catalogue product (FR-35, FR-39, FR-31)."""
    shop = request.shop
    taken = shop.listings.values_list("product", flat=True)
    q = request.GET.get("q", "")
    products = CatalogueProduct.objects.filter(country=shop.country, status="active") \
        .exclude(pk__in=taken).select_related("category")
    if q:
        products = products.filter(Q(name_en__icontains=q) | Q(active_ingredients__icontains=q)
                                   | Q(name_ar__icontains=q))
    if request.method == "POST":
        p = get_object_or_404(products, pk=request.POST.get("product"))
        try:
            plan = shop.plan()
            if plan and shop.listings.filter(is_active=True).count() >= plan.listing_limit:
                raise ValidationError(f"Your {plan.name} plan allows {plan.listing_limit} active "
                                      "listings. Upgrade to add more.")
            if p.cold_chain and not shop.cold_chain:
                raise ValidationError("Declare cold-chain delivery in your shop settings before "
                                      "listing cold-chain products.")
            price = Decimal(request.POST.get("price") or "0")
            if price <= 0:
                raise ValidationError("Enter a price.")
            listing = Listing.objects.create(shop=shop, product=p, price=shop.country.q(price),
                                             sku=request.POST.get("sku", "")[:40])
            audit(request.user, "listing.create", listing, f"{p} at {price}", country=shop.country)
            messages.success(request, f"{p} listed. Record a batch so buyers can order it.")
            return redirect(f"/seller/listings/{listing.pk}/")
        except (ValidationError, InvalidOperation) as e:
            _fail(request, e)
    return render(request, "seller/listing_new.html", ctx(request, products=products[:60], q=q))


class BatchForm(StyledModelForm):
    class Meta:
        model = Batch
        fields = ["lot_no", "mfg_date", "expiry_date", "qty_on_hand", "unit_cost", "location"]
        labels = {"qty_on_hand": "Quantity", "unit_cost": "Unit cost (optional, private)",
                  "lot_no": "Lot number"}
        widgets = {"mfg_date": forms.DateInput(attrs={"type": "date"}),
                   "expiry_date": forms.DateInput(attrs={"type": "date"})}


@seller_required()
def listing_detail(request, pk):
    """UC-17, UC-18: listing price and its batches (FR-41 to FR-45)."""
    shop = request.shop
    listing = get_object_or_404(Listing.objects.select_related("product"), pk=pk, shop=shop)
    form = ListingForm(request.POST if request.POST.get("action") == "listing" else None,
                       instance=listing)
    bform = BatchForm(request.POST if request.POST.get("action") == "batch" else None)
    if request.method == "POST":
        a = request.POST.get("action")
        try:
            if a == "listing" and can(request, R.SALES) and form.is_valid():
                old = Listing.objects.get(pk=pk).price
                form.save()
                if old != listing.price:
                    audit(request.user, "listing.price", listing, f"{listing.product}: {old} to "
                          f"{listing.price}", old={"price": str(old)},
                          new={"price": str(listing.price)}, country=shop.country)
                messages.success(request, "Listing saved.")
                return redirect(request.path)
            if a == "batch" and can(request, R.WAREHOUSE) and bform.is_valid():
                d = bform.cleaned_data
                msv.record_batch(listing, d["lot_no"], d["expiry_date"], d["qty_on_hand"],
                                 request.user, d["mfg_date"], d["location"], d["unit_cost"])
                messages.success(request, f"Lot {d['lot_no']} recorded.")
                return redirect(request.path)
            if a == "adjust" and can(request, R.WAREHOUSE):
                batch = get_object_or_404(Batch, pk=request.POST.get("batch"), listing=listing)
                msv.adjust_batch(batch, int(request.POST.get("qty")), request.POST.get("reason"),
                                 request.POST.get("note", ""), request.user)
                messages.success(request, "Quantity adjusted.")
                return redirect(request.path)
        except (ValidationError, ValueError, TypeError) as e:
            _fail(request, e)
    batches = listing.batches.prefetch_related("deals")
    msv.annotate([listing], shop.country)
    return render(request, "seller/listing_detail.html", ctx(
        request, listing=listing, form=form, bform=bform, batches=batches,
        reasons=StockMovement.REASONS, cutoff=msv.sellable_cutoff(shop.country),
        moves=StockMovement.objects.filter(batch__listing=listing).select_related(
            "batch", "user")[:30]))


@seller_required()
def stock(request):
    """All batches by expiry (FR-43, FR-110)."""
    shop = request.shop
    f = request.GET.get("f", "all")
    qs = Batch.objects.filter(listing__shop=shop).select_related("listing__product") \
        .prefetch_related("deals")
    if f == "near":
        qs = qs.filter(status="near_expiry")
    elif f == "expired":
        qs = qs.filter(status="expired")
    elif f == "sellable":
        qs = qs.filter(status__in=["active", "near_expiry"],
                       expiry_date__gte=msv.sellable_cutoff(shop.country))
    if request.GET.get("export"):
        return excel(f"{shop.slug}-stock.xlsx",
                     ["Product", "SKU", "Lot", "Expiry", "On hand", "Reserved", "Free", "Status",
                      "Location"],
                     [(b.listing.product.name_en, b.listing.sku, b.lot_no, b.expiry_date,
                       b.qty_on_hand, b.qty_reserved, b.free_qty, b.get_status_display(), b.location)
                      for b in qs], "Stock by expiry")
    return render(request, "seller/stock.html", ctx(request, batches=qs, f=f,
                                                    cutoff=msv.sellable_cutoff(shop.country)))


IMPORT_HEADERS = ["SKU or registration no.", "Lot number", "Expiry date (YYYY-MM-DD)",
                  "Quantity", "Manufacture date (optional)", "Location (optional)",
                  "Unit cost (optional)"]


def _cell_date(value):
    from datetime import date, datetime

    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value in (None, ""):
        return None
    try:
        return datetime.strptime(str(value).strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(f"'{value}' is not a date in the form YYYY-MM-DD.")


def parse_stock_sheet(shop, file):
    """Read an import sheet: every row is checked before anything is saved (FR-44)."""
    from openpyxl import load_workbook

    try:
        ws = load_workbook(file, read_only=True, data_only=True).active
    except Exception:
        raise ValidationError("This is not an Excel (.xlsx) file.")
    listings = {}
    for l in shop.listings.select_related("product"):
        if l.sku:
            listings.setdefault(l.sku.strip().lower(), l)
        listings.setdefault(l.product.registration_no.strip().lower(), l)
    rows, errors, seen = [], [], set()
    for n, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        row = list(row) + [None] * 7
        if not any(c not in (None, "") for c in row[:7]):
            continue
        key, lot, expiry, qty, mfg, location, cost = row[:7]
        try:
            listing = listings.get(str(key or "").strip().lower())
            if listing is None:
                raise ValidationError(f"no listing with SKU or registration no. '{key}'.")
            lot = str(lot or "").strip()
            if not lot:
                raise ValidationError("the lot number is missing.")
            if (listing.pk, lot.lower()) in seen or listing.batches.filter(lot_no=lot).exists():
                raise ValidationError(f"lot {lot} is already recorded for this product.")
            expiry = _cell_date(expiry)
            if expiry is None:
                raise ValidationError("the expiry date is missing.")
            if expiry <= msv.today():
                raise ValidationError(f"lot {lot} has already expired.")
            mfg = _cell_date(mfg)
            if mfg and mfg >= expiry:
                raise ValidationError("the manufacture date must be before the expiry date.")
            try:
                qty = int(float(qty))
            except (TypeError, ValueError):
                raise ValidationError("the quantity must be a whole number.")
            if qty < 1:
                raise ValidationError("the quantity must be at least 1.")
            cost = Decimal(str(cost)) if cost not in (None, "") else None
            seen.add((listing.pk, lot.lower()))
            rows.append((listing, lot, expiry, qty, mfg, str(location or "").strip(), cost))
        except (ValidationError, InvalidOperation) as e:
            errors.append(f"Row {n}: " + " ".join(getattr(e, "messages", ["the unit cost is not a number."])))
    if not rows and not errors:
        errors.append("The sheet has no rows under the header.")
    return rows, errors


@seller_required(R.SALES, R.WAREHOUSE)
def stock_import(request):
    """UC-19: receive many batches from a spreadsheet (FR-44)."""
    shop = request.shop
    if request.GET.get("template"):
        listings = shop.listings.select_related("product").order_by("product__name_en")
        return excel(f"{shop.slug}-stock-import.xlsx", IMPORT_HEADERS,
                     [(l.sku or l.product.registration_no, "", "", "", "", "", "")
                      for l in listings], "Stock import")
    errors, done = [], None
    if request.method == "POST":
        f = request.FILES.get("file")
        if not f:
            errors = ["Choose the Excel file to import."]
        elif f.size > 5 * 1024 * 1024:
            errors = ["The file is larger than 5 MB."]
        else:
            rows, errors = parse_stock_sheet(shop, f)
            if not errors:
                from django.db import transaction

                with transaction.atomic():
                    for listing, lot, expiry, qty, mfg, location, cost in rows:
                        msv.record_batch(listing, lot, expiry, qty, request.user, mfg=mfg,
                                         location=location, unit_cost=cost)
                audit(request.user, "stock.import", shop, f"{len(rows)} batches imported",
                      country=shop.country)
                messages.success(request, f"{len(rows)} batches imported. Near-expiry batches "
                                          "were flagged at once.")
                return redirect("/seller/stock/")
    return render(request, "seller/stock_import.html", ctx(request, errors=errors,
                                                           headers=IMPORT_HEADERS))


class RequestProductForm(StyledModelForm):
    class Meta:
        model = CatalogueProduct
        fields = ["name_en", "name_ar", "brand", "active_ingredients", "form", "strength",
                  "pack_size", "category", "species", "manufacturer", "registration_no",
                  "registration_expiry", "rx_only", "business_only", "storage"]
        widgets = {"registration_expiry": forms.DateInput(attrs={"type": "date"}),
                   "species": forms.CheckboxSelectMultiple}
        labels = {"name_en": "Name (English)", "name_ar": "Name (Arabic)"}


@seller_required(R.SALES)
def product_request(request):
    """UC-16: ask Compliance to add a product to the catalogue (FR-37)."""
    form = RequestProductForm(request.POST or None)
    form.fields["species"].widget.attrs = {}
    if request.method == "POST" and form.is_valid():
        p = form.save(commit=False)
        p.country = request.shop.country
        p.status = "pending"
        p.requested_by = request.shop
        p.save()
        form.save_m2m()
        audit(request.user, "catalogue.request", p, f"{p} requested by {request.shop}",
              country=p.country)
        messages.success(request, "Request sent. Compliance reviews new products within two "
                                  "working days.")
        return redirect("/seller/listings/")
    mine = CatalogueProduct.objects.filter(requested_by=request.shop).order_by("-created_at")
    return render(request, "seller/product_request.html", ctx(request, form=form, mine=mine))


# ------------------------------------------------------------------ deals

@seller_required()
def deals(request):
    """UC-20 to UC-22: near-expiry batches and deals."""
    shop = request.shop
    cutoff = msv.sellable_cutoff(shop.country)
    flagged = [b for b in Batch.objects.filter(listing__shop=shop, status="near_expiry",
                                                expiry_date__gte=cutoff)
               .select_related("listing__product").prefetch_related("deals")
               if b.free_qty > 0 and not any(d.status == "active" for d in b.deals.all())]
    active = Deal.objects.filter(batch__listing__shop=shop, status="active").select_related(
        "batch__listing__product")
    for d in active:
        d.sold = d.qty_posted - d.qty_left
        d.max_price = msv.max_deal_price(d.batch)
    ended = Deal.objects.filter(batch__listing__shop=shop).exclude(status="active") \
        .select_related("batch__listing__product")[:20]
    value = sum((b.unit_cost or 0) * b.free_qty for b in flagged)
    return render(request, "seller/deals.html", ctx(
        request, flagged=flagged, active=active, ended=ended, value=value, plan=shop.plan(),
        window=rule_int(shop.country, "near_expiry_days")))


@seller_required(R.SALES)
def deal_new(request, batch_pk):
    batch = get_object_or_404(Batch.objects.select_related("listing__product"), pk=batch_pk,
                              listing__shop=request.shop)
    max_price = msv.max_deal_price(batch)
    room = batch.qty_on_hand - batch.qty_reserved - sum(
        d.qty_left for d in batch.deals.filter(status="active"))
    if request.method == "POST":
        try:
            msv.post_deal(batch, int(request.POST.get("qty")),
                          request.shop.country.q(Decimal(request.POST.get("price"))), request.user)
            messages.success(request, "Deal posted in Save before it expires.")
            return redirect("/seller/deals/")
        except (ValidationError, ValueError, InvalidOperation, TypeError) as e:
            _fail(request, e)
    suggested = request.shop.country.q(batch.listing.price * Decimal("0.7"))
    return render(request, "seller/deal_new.html", ctx(
        request, batch=batch, max_price=max_price, room=room, suggested=suggested))


@seller_required(R.SALES)
@require_POST
def deal_edit(request, pk):
    deal = get_object_or_404(Deal, pk=pk, batch__listing__shop=request.shop, status="active")
    try:
        if request.POST.get("action") == "withdraw":
            msv.end_deal(deal, "Withdrawn by the seller", request.user, status="withdrawn")
            messages.success(request, "Deal withdrawn.")
        else:
            msv.update_deal(deal, int(request.POST.get("qty")),
                            request.shop.country.q(Decimal(request.POST.get("price"))), request.user)
            messages.success(request, "Deal updated.")
    except (ValidationError, ValueError, InvalidOperation, TypeError) as e:
        _fail(request, e)
    return redirect("/seller/deals/")


# --------------------------------------------------------------- messages

@seller_required()
def inbox(request):
    shop = request.shop
    rows = []
    for t in Message.objects.filter(shop=shop).values("buyer").annotate(n=Count("id")).order_by():
        last = Message.objects.filter(shop=shop, buyer_id=t["buyer"]).select_related("buyer__user").last()
        unread = Message.objects.filter(shop=shop, buyer_id=t["buyer"], from_shop=False,
                                        is_read=False).count()
        rows.append({"buyer": last.buyer, "last": last, "unread": unread})
    rows.sort(key=lambda r: r["last"].at, reverse=True)
    return render(request, "seller/inbox.html", ctx(request, rows=rows))


@seller_required()
def thread(request, buyer_pk):
    shop = request.shop
    msgs = Message.objects.filter(shop=shop, buyer_id=buyer_pk).select_related("order", "buyer__user")
    if not msgs.exists():
        raise Http404
    buyer = msgs.first().buyer
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            Message.objects.create(shop=shop, buyer=buyer, sender=request.user, from_shop=True,
                                   body=body)
            notify(buyer.user, f"{shop}: new message", url=f"/account/messages/{shop.slug}/",
                   email=False)
        return redirect(request.path)
    msgs.filter(from_shop=False).update(is_read=True)
    return render(request, "seller/thread.html", ctx(request, msgs=msgs, buyer=buyer))


@seller_required()
def notifications(request):
    items = request.user.notifications.all()[:60]
    resp = render(request, "seller/notifications.html", ctx(request, items=items))
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return resp


# ---------------------------------------------------------- shop settings

class ShopForm(StyledModelForm):
    class Meta:
        model = Shop
        fields = ["name", "tagline", "description", "color", "area", "working_hours",
                  "min_order_value", "cold_chain", "accepts_bank", "accepts_cod", "cod_max_value",
                  "bank_name", "bank_account_name", "iban"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3}),
                   "color": forms.TextInput(attrs={"type": "color"})}
        labels = {"cod_max_value": "Your own maximum for cash on delivery (optional)",
                  "color": "Brand colour"}

    def clean(self):
        d = super().clean()
        if not d.get("accepts_bank") and not d.get("accepts_cod"):
            raise ValidationError("Accept at least one payment method.")
        if d.get("accepts_bank") and not d.get("iban"):
            self.add_error("iban", "Buyers need your IBAN to pay by bank transfer.")
        return d


@seller_required(R.OWNER)
def shop_settings(request):
    """UC-14: shop profile, payment methods and bank details (FR-33 to FR-35)."""
    shop = request.shop
    form = ShopForm(request.POST or None, instance=shop)
    form.fields["area"].queryset = Area.objects.filter(country=shop.country)
    if request.method == "POST" and form.is_valid():
        form.save()
        audit(request.user, "shop.update", shop, "Shop settings changed", country=shop.country)
        messages.success(request, "Shop settings saved.")
        return redirect("/seller/shop/")
    return render(request, "seller/shop_settings.html", ctx(request, form=form))


@seller_required(R.OWNER)
def zones(request):
    shop = request.shop
    if request.method == "POST":
        if request.POST.get("delete"):
            DeliveryZone.objects.filter(pk=request.POST["delete"], shop=shop).delete()
        else:
            try:
                area = get_object_or_404(Area, pk=request.POST.get("area"), country=shop.country)
                DeliveryZone.objects.update_or_create(
                    shop=shop, area=area, defaults={
                        "fee": shop.country.q(Decimal(request.POST.get("fee") or "0")),
                        "hours": int(request.POST.get("hours") or 24)})
                messages.success(request, f"Delivery to {area} saved.")
            except (InvalidOperation, ValueError) as e:
                _fail(request, e)
        return redirect("/seller/shop/zones/")
    return render(request, "seller/zones.html", ctx(
        request, zones=shop.zones.select_related("area"),
        areas=Area.objects.filter(country=shop.country)))


@seller_required(R.OWNER)
def team(request):
    """UC-13: invite and remove team members (FR-32, FR-31)."""
    shop = request.shop
    if request.method == "POST":
        if request.POST.get("remove"):
            m = get_object_or_404(ShopMember, pk=request.POST["remove"], shop=shop)
            if m.user == request.user:
                messages.error(request, "You cannot remove yourself.")
            else:
                m.delete()
                messages.success(request, "Team member removed.")
            return redirect("/seller/shop/team/")
        roles = [r for r in request.POST.getlist("roles") if r in R.values]
        email = request.POST.get("email", "").strip().lower()
        plan = shop.plan()
        if plan and shop.members.count() >= plan.team_limit:
            messages.error(request, f"Your {plan.name} plan allows {plan.team_limit} team members.")
        elif not roles or not email:
            messages.error(request, "Enter an email and at least one role.")
        else:
            user = User.objects.filter(email__iexact=email).first()
            if user and user.account_type != User.SELLER:
                messages.error(request, "This email belongs to a buyer or staff account.")
                return redirect("/seller/shop/team/")
            temp = None
            if user is None:
                temp = secrets.token_urlsafe(9)
                user = User.objects.create_user(email, temp, account_type=User.SELLER,
                                                first_name=request.POST.get("name", "")[:30])
            ShopMember.objects.update_or_create(shop=shop, user=user, defaults={"roles": roles})
            notify(user, f"You were added to {shop} on Zoovita as "
                   + ", ".join(dict(R.choices)[r] for r in roles), url="/seller/")
            audit(request.user, "team.invite", shop, f"{email}: {roles}", country=shop.country)
            messages.success(request, f"{email} added." + (
                f" Temporary password: {temp}" if temp else ""))
        return redirect("/seller/shop/team/")
    return render(request, "seller/team.html", ctx(
        request, team=shop.members.select_related("user"), roles=R.choices, plan=shop.plan()))


@seller_required(R.OWNER)
def subscription(request):
    """UC-11: choose a plan and pay the platform by bank transfer (FR-27, FR-28)."""
    shop = request.shop
    if request.method == "POST":
        if request.POST.get("plan"):
            plan = get_object_or_404(SubscriptionPlan, pk=request.POST["plan"], country=shop.country)
            sub = Subscription.objects.create(shop=shop, plan=plan)
            messages.success(request, f"Transfer {plan.fee} {shop.country.currency} with reference "
                                      f"{sub.reference}, then upload the receipt.")
        elif request.FILES.get("receipt"):
            sub = get_object_or_404(Subscription, pk=request.POST.get("sub"), shop=shop,
                                    status__in=["pending", "rejected"])
            try:
                sub.receipt = check_upload(request.FILES["receipt"])
            except forms.ValidationError as e:
                _fail(request, e)
                return redirect("/seller/shop/subscription/")
            sub.status = "submitted"
            sub.save()
            notify(User.objects.filter(account_type=User.STAFF, staff_roles__icontains="finance"),
                   f"Subscription receipt from {shop} ({sub.reference})",
                   url="/console/subscriptions/", email=False)
            messages.success(request, "Receipt uploaded. Zoovita Finance will confirm it.")
        return redirect("/seller/shop/subscription/")
    return render(request, "seller/subscription.html", ctx(
        request, plans=SubscriptionPlan.objects.filter(country=shop.country, is_active=True),
        subs=shop.subscriptions.select_related("plan"), active=shop.active_subscription(),
        usage={"listings": shop.listings.filter(is_active=True).count(),
               "deals": Deal.objects.filter(batch__listing__shop=shop, status="active").count(),
               "team": shop.members.count()}))


class ShopDocForm(StyledModelForm):
    class Meta:
        model = ShopDocument
        fields = ["doc_type", "number", "expiry", "file"]
        widgets = {"expiry": forms.DateInput(attrs={"type": "date"})}

    def clean_file(self):
        return check_upload(self.cleaned_data["file"])


@seller_required(R.OWNER)
def documents(request):
    shop = request.shop
    form = ShopDocForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        doc = form.save(commit=False)
        doc.shop = shop
        doc.save()
        messages.success(request, "Document uploaded for review.")
        return redirect("/seller/shop/documents/")
    return render(request, "seller/documents.html", ctx(request, form=form,
                                                        docs=shop.documents.all()))


# ---------------------------------------------------------------- reports

@seller_required()
def reports(request):
    """UC-50: exports as Excel (FR-110), invoices as PDF."""
    shop = request.shop
    kind = request.GET.get("export")
    orders = Order.objects.filter(shop=shop)
    if kind == "orders":
        return excel(f"{shop.slug}-orders.xlsx",
                     ["Reference", "Placed", "Buyer", "Status", "Payment", "Subtotal", "Delivery",
                      "VAT", "Total"],
                     [(o.reference, timezone.localtime(o.placed_at).strftime("%Y-%m-%d %H:%M"),
                       o.buyer.display_name, o.get_status_display(), o.get_payment_method_display(),
                       float(o.subtotal), float(o.delivery_fee), float(o.vat), float(o.total))
                      for o in orders.select_related("buyer__user")], "Orders")
    if kind == "products":
        rows = OrderLine.objects.filter(order__shop=shop).exclude(
            order__status__in=[Status.CANCELLED, Status.DECLINED, Status.EXPIRED]).values(
            "product_name").annotate(units=Sum("qty"), value=Sum(F("qty") * F("unit_price")),
                                     deal_units=Sum("qty", filter=Q(deal__isnull=False))) \
            .order_by("-value")
        return excel(f"{shop.slug}-sales-by-product.xlsx",
                     ["Product", "Units", "Of which on deal", "Sales value"],
                     [(r["product_name"], r["units"], r["deal_units"] or 0, float(r["value"] or 0))
                      for r in rows], "Sales by product")
    if kind == "payments":
        pays = Payment.objects.filter(order__shop=shop).exclude(
            status__in=["awaiting", "pending_cod"]).select_related("order")
        return excel(f"{shop.slug}-payments.xlsx",
                     ["Order", "Method", "Amount", "Status", "Transfer ref", "Cash collected",
                      "Confirmed"],
                     [(p.order.reference, p.get_method_display(), float(p.amount),
                       p.get_status_display(), p.transfer_ref,
                       float(p.collected_amount) if p.collected_amount is not None else "",
                       timezone.localtime(p.confirmed_at).strftime("%Y-%m-%d") if p.confirmed_at else "")
                      for p in pays], "Payments")
    invoices = [o.invoice for o in orders.select_related("invoice") if hasattr(o, "invoice")]
    return render(request, "seller/reports.html", ctx(request, invoices=invoices[:50],
                                                      metrics=shop_metrics(shop)))


# ------------------------------------------------------------------- auth

DEMO_SELLERS = [
    ("owner@deltaagrovet.demo", "Mostafa Hassan", "Owner and pharmacist · Delta Agro Vet, Egypt"),
    ("pharmacist@deltaagrovet.demo", "Dr. Hala Ibrahim", "Responsible pharmacist · Delta Agro Vet"),
    ("warehouse@deltaagrovet.demo", "Mahmoud Ali", "Warehouse · Delta Agro Vet"),
    ("finance@deltaagrovet.demo", "Rania Samir", "Finance · Delta Agro Vet"),
    ("owner@cairopetpharmacy.demo", "Yasmin Adel", "Owner · Cairo Pet Pharmacy, Egypt"),
    ("owner@gulfvetpharmacy.demo", "Khaled Al-Mutairi", "Owner of shops in Kuwait and the UAE"),
    ("owner@nilevalley.demo", "Ahmed Zaki", "New shop · application under review"),
]


class SellerLogin(StyledForm):
    username = forms.CharField(label="Email")
    password = forms.CharField(widget=forms.PasswordInput)


def login_view(request):
    """UC-03 for sellers: password, then a one-time code (FR-02, FR-03, FR-04)."""
    form = SellerLogin(request.POST or None)
    nxt = safe_next(request, "/seller/")
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["username"],
                            password=form.cleaned_data["password"])
        if user is None:
            form.add_error(None, "The email or password is not correct, or the account is locked.")
        elif user.account_type != User.SELLER:
            form.add_error(None, "This is not a seller account. Buyers sign in on the Zoovita "
                                 "website.")
        else:
            code = issue_code(user)
            from django.core.mail import send_mail

            send_mail("Your Zoovita sign-in code", f"Your code is {code}. It expires in 10 minutes.",
                      None, [user.email], fail_silently=True)
            request.session["otp_user"] = user.pk
            request.session["otp_next"] = nxt
            return redirect("/seller/login/code/")
    return render(request, "seller/login.html", {
        "form": form, "next": nxt, "demo_accounts": demo_cards(DEMO_SELLERS),
        "demo_password": DEMO_PASSWORD, "action": "/seller/login/"})


def login_code(request):
    uid = request.session.get("otp_user")
    if not uid:
        return redirect("/seller/login/")
    user = get_object_or_404(User, pk=uid)
    error = None
    if request.method == "POST":
        if check_code(user, request.POST.get("code")):
            nxt = request.session.get("otp_next", "/seller/")
            login(request, user, backend="core.auth.EmailBackend")
            request.session["otp_ok"] = True
            audit(user, "login.seller", user, "Seller signed in")
            return redirect(nxt)
        error = "The code is not correct or has expired."
    demo_code = None
    if request.GET.get("resend"):
        issue_code(user)
    if settings.DEMO_MODE:
        demo_code = OneTimeCode.objects.filter(user=user, used=False).order_by("-id") \
            .values_list("code", flat=True).first()
    return render(request, "seller/login_code.html", {"email": user.email, "error": error,
                                                      "demo_code": demo_code, "realm": "seller"})


def logout_view(request):
    logout(request)
    return redirect("/seller/login/")


class ApplyForm(StyledForm):
    first_name = forms.CharField()
    last_name = forms.CharField()
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput, help_text="At least 8 characters.")
    country = forms.ModelChoiceField(queryset=Country.objects.filter(is_active=True))
    shop_name = forms.CharField(label="Shop name")
    legal_name = forms.CharField(label="Legal company name")
    cr_number = forms.CharField(label="Commercial register no.")
    tax_number = forms.CharField(label="Tax registration no.", required=False)
    cr_file = forms.FileField(label="Commercial register")
    licence_file = forms.FileField(label="Licence to store and sell veterinary products")
    pharmacist_file = forms.FileField(label="Responsible pharmacist or veterinarian licence")

    def clean_email(self):
        e = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=e).exists():
            raise forms.ValidationError("An account with this email exists. Sign in instead.")
        return e

    def clean(self):
        d = super().clean()
        for f in ("cr_file", "licence_file", "pharmacist_file"):
            if d.get(f):
                try:
                    check_upload(d[f])
                except forms.ValidationError as e:
                    self.add_error(f, e)
        return d


def apply(request):
    """UC-09: apply to open a shop in one country (FR-24, FR-26)."""
    form = ApplyForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user = User.objects.create_user(d["email"], d["password"], first_name=d["first_name"],
                                        last_name=d["last_name"], account_type=User.SELLER)
        base = slugify(d["shop_name"]) + "-" + d["country"].code.lower()
        slug, n = base, 1
        while Shop.objects.filter(slug=slug).exists():
            n += 1
            slug = f"{base}-{n}"
        shop = Shop.objects.create(country=d["country"], name=d["shop_name"], slug=slug,
                                   legal_name=d["legal_name"], cr_number=d["cr_number"],
                                   tax_number=d["tax_number"])
        ShopMember.objects.create(shop=shop, user=user, roles=["owner"])
        for t, f in (("cr", "cr_file"), ("licence", "licence_file"), ("pharmacist", "pharmacist_file")):
            ShopDocument.objects.create(shop=shop, doc_type=t, number=d["cr_number"], file=d[f])
        audit(user, "shop.apply", shop, f"{shop} applied in {shop.country}", country=shop.country)
        notify(User.objects.filter(account_type=User.STAFF, staff_roles__icontains="compliance"),
               f"New shop application: {shop} ({shop.country})", url="/console/shops/", email=False)
        login(request, user, backend="core.auth.EmailBackend")
        request.session["otp_ok"] = True
        messages.success(request, "Application submitted. Choose a plan while Compliance reviews "
                                  "your documents.")
        return redirect("/seller/shop/subscription/")
    return render(request, "seller/apply.html", {"form": form})
