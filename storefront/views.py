"""Buyer website and app (UC-01 to UC-07, UC-23 to UC-48)."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Min, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.models import Area, Category, Country, Species, User
from core.rules import rule_int
from core.services import audit
from core.views import DEMO_PASSWORD, private_file, safe_next
from market.models import Address, Buyer, CatalogueProduct, Deal, SavedItem, Shop
from market.services import (annotate, buyer_area, deal_available, live_deals, live_listings,
                             live_shops, suggest_basket)
from orders import services as osv
from orders.models import CartLine, Message, Order, OrderEvent, Status

from .forms import (AddressForm, AdvisorForm, BuyerDocumentForm, LoginForm, PrescriptionForm,
                    ProfileForm, ReceiptForm, RegisterForm, ReturnForm)


def buyer_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.buyer is None:
            return redirect(f"/login/?next={request.get_full_path()}")
        return view(request, *args, **kwargs)
    return wrapper


def _fail(request, err):
    messages.error(request, " ".join(err.messages) if hasattr(err, "messages") else str(err))


# ----------------------------------------------------------------- country

def choose_country(request):
    """UC-01: choose a country before anything else (FR-09, FR-11)."""
    if request.method == "POST":
        country = get_object_or_404(Country, code=request.POST.get("code"), is_active=True)
        old = request.session.get("country")
        if old and old != country.code and request.user.is_authenticated:
            old_buyer = Buyer.objects.filter(user=request.user, country__code=old).first()
            if old_buyer and old_buyer.cart.exists():
                old_buyer.cart.all().delete()
                messages.info(request, "Your cart was emptied because you changed country.")
        request.session["country"] = country.code
        request.session.pop("area", None)
        if request.user.is_authenticated:
            request.user.country = country
            request.user.save(update_fields=["country"])
        nxt = safe_next(request, "/")
        if nxt.startswith("/choose-country"):
            nxt = "/"
        resp = redirect(nxt)
        resp.set_cookie("zv_country", country.code, max_age=365 * 24 * 3600, samesite="Lax")
        return resp
    return render(request, "storefront/choose_country.html",
                  {"countries": Country.objects.filter(is_active=True),
                   "next": request.GET.get("next", "/")})


@require_POST
def set_area(request):
    area = get_object_or_404(Area, pk=request.POST.get("area"), country=request.country)
    request.session["area"] = area.pk
    return redirect(safe_next(request, "/"))


# -------------------------------------------------------------- discovery

def home(request):
    """UC-23: the home feed (FR-60)."""
    country = request.country
    area = buyer_area(request)
    listings = live_listings(country)
    deals = live_deals(country)[:10]
    recommended = annotate(listings.order_by("-created_at")[:24], country)
    if request.buyer:
        bought = Order.objects.filter(buyer=request.buyer).values_list(
            "lines__listing__product__category", flat=True)
        if bought:
            recommended = sorted(recommended, key=lambda l: l.product.category_id not in set(bought))
    recommended = [l for l in recommended if l.available][:10]
    trending_ids = list(Order.objects.filter(country=country)
                        .values("lines__listing").annotate(n=Sum("lines__qty"))
                        .order_by("-n").values_list("lines__listing", flat=True)[:10])
    trending = annotate(listings.filter(pk__in=trending_ids), country)
    trending = sorted([l for l in trending if l.available],
                      key=lambda l: trending_ids.index(l.pk))[:10]
    fast = []
    if area:
        for shop in live_shops(country).filter(zones__area=area).annotate(
                h=Min("zones__hours")).order_by("h")[:6]:
            shop.zone = shop.zone_for(area)
            fast.append(shop)
    else:
        fast = list(live_shops(country)[:6])
    stats = {"deals": len(live_deals(country)), "shops": live_shops(country).count()}
    return render(request, "storefront/home.html", {
        "deals": deals, "recommended": recommended, "trending": trending, "fast": fast,
        "categories": Category.objects.all(), "species": Species.objects.all(), "area": area,
        "stats": stats})


SORTS = {"relevance": None, "price": "price", "-price": "-price", "new": "-created_at"}


def search(request):
    """UC-24: search and filter (FR-61, FR-62)."""
    country = request.country
    qs = live_listings(country)
    q = request.GET.get("q", "").strip()
    cat = request.GET.get("category")
    sp = request.GET.get("species")
    if q:
        words = q.split()
        for w in words:
            stem = w[:-1] if len(w) > 4 else w  # tolerate a wrong last letter
            qs = qs.filter(Q(product__name_en__icontains=stem) | Q(product__name_ar__icontains=w)
                           | Q(product__active_ingredients__icontains=stem)
                           | Q(product__brand__icontains=stem) | Q(shop__name__icontains=stem)
                           | Q(product__species__name__icontains=stem)
                           | Q(product__category__name__icontains=stem))
        qs = qs.distinct()
    if cat:
        qs = qs.filter(product__category__slug=cat)
    if sp:
        qs = qs.filter(product__species__slug=sp)
    if request.GET.get("rx") == "no":
        qs = qs.filter(product__rx_only=False)
    if request.GET.get("rx") == "yes":
        qs = qs.filter(product__rx_only=True)
    if request.GET.get("max"):
        try:
            qs = qs.filter(price__lte=request.GET["max"])
        except (ValueError, ValidationError):
            pass
    sort = request.GET.get("sort", "relevance")
    if SORTS.get(sort):
        qs = qs.order_by(SORTS[sort])
    listings = annotate(qs, country)
    if request.GET.get("stock") == "1":
        listings = [l for l in listings if l.available]
    if request.GET.get("deals") == "1":
        listings = [l for l in listings if l.best_deal]
    area = buyer_area(request)
    if request.GET.get("fast") == "1" and area:
        fast = set(live_shops(country).filter(zones__area=area, zones__hours__lte=24)
                   .values_list("pk", flat=True))
        listings = [l for l in listings if l.shop_id in fast]
    listings.sort(key=lambda l: l.available == 0)
    shops = live_shops(country).filter(name__icontains=q)[:4] if q else []
    page = Paginator(listings, 24).get_page(request.GET.get("page"))
    return render(request, "storefront/search.html", {
        "page": page, "q": q, "categories": Category.objects.all(),
        "species": Species.objects.all(), "shops": shops, "count": len(listings),
        "cat": Category.objects.filter(slug=cat).first() if cat else None})


def deals(request):
    """UC-23: Save before it expires (FR-57)."""
    country = request.country
    items = live_deals(country)
    area = buyer_area(request)
    hours = {}
    if area:
        from market.models import DeliveryZone

        hours = dict(DeliveryZone.objects.filter(area=area).values_list("shop", "hours"))
    cat = request.GET.get("category")
    sp = request.GET.get("species")
    if cat:
        items = [d for d in items if d.listing.product.category.slug == cat]
    if sp:
        items = [d for d in items if d.listing.product.species.filter(slug=sp).exists()]
    try:
        min_off = int(request.GET.get("off") or 0)
    except ValueError:
        min_off = 0
    items = [d for d in items if d.discount_pct >= min_off]
    items.sort(key=lambda d: (d.batch.expiry_date, hours.get(d.listing.shop_id, 999)))
    saved = sum((d.listing.price - d.price) * d.available for d in items)
    return render(request, "storefront/deals.html", {
        "deals": items, "categories": Category.objects.all(), "species": Species.objects.all(),
        "min_off": min_off, "saved": saved})


def product(request, pk):
    """UC-26: product page with every offer side by side (FR-46 to FR-48, FR-54)."""
    country = request.country
    p = get_object_or_404(CatalogueProduct, pk=pk, country=country)
    offers = annotate(live_listings(country).filter(product=p), country)
    if not offers:
        raise Http404("No shop sells this product in your country right now.")
    area = buyer_area(request)
    for o in offers:
        o.zone = o.shop.zone_for(area)
        o.rating = o.shop.rating()
    offers.sort(key=lambda o: (o.available == 0, o.price))
    deals_here = [d for d in live_deals(country) if d.listing.product_id == p.pk]
    status, why = osv.eligibility(request.buyer, p)
    chosen_deal = None
    if request.GET.get("deal"):
        chosen_deal = next((d for d in deals_here if str(d.pk) == request.GET["deal"]), None)
    saved = request.buyer and SavedItem.objects.filter(buyer=request.buyer, product=p).exists()
    related = annotate(live_listings(country).filter(product__category=p.category)
                       .exclude(product=p).order_by("price")[:8], country)
    return render(request, "storefront/product.html", {
        "p": p, "offers": offers, "best": offers[0], "deals": deals_here, "eligibility": status,
        "why": why, "chosen_deal": chosen_deal, "saved": saved, "area": area,
        "related": [r for r in related if r.available][:4]})


def suppliers(request):
    """UC-25: supplier list and map (FR-63, FR-64)."""
    country = request.country
    area = buyer_area(request)
    shops = list(live_shops(country).select_related("area").annotate(
        n_listings=Count("listings", filter=Q(listings__is_active=True), distinct=True)))
    for s in shops:
        s.zone = s.zone_for(area)
        s.rating_value = s.rating()
    if request.GET.get("delivers") == "1" and area:
        shops = [s for s in shops if s.zone]
    shops.sort(key=lambda s: (s.zone is None, s.zone.hours if s.zone else 0, s.name))
    return render(request, "storefront/suppliers.html", {"shops": shops, "area": area})


def supplier(request, slug):
    country = request.country
    shop = get_object_or_404(live_shops(country), slug=slug)
    area = buyer_area(request)
    listings = annotate(live_listings(country).filter(shop=shop), country)
    from orders.models import Review

    reviews = Review.objects.filter(order__shop=shop, is_hidden=False).select_related(
        "order__buyer")[:6]
    saved = request.buyer and SavedItem.objects.filter(buyer=request.buyer, shop=shop).exists()
    return render(request, "storefront/supplier.html", {
        "shop": shop, "listings": listings, "zone": shop.zone_for(area), "area": area,
        "zones": shop.zones.select_related("area"), "reviews": reviews, "saved": saved,
        "rating": shop.rating(), "metrics": shop_metrics(shop),
        "deals": [d for d in live_deals(country) if d.listing.shop_id == shop.pk]})


def shop_metrics(shop):
    """Acceptance, on-time and cancellation rates (FR-105)."""
    orders = Order.objects.filter(shop=shop)
    decided = orders.exclude(status__in=[Status.PLACED, Status.RX_REVIEW])
    n = decided.count() or 1
    accepted = decided.exclude(status__in=[Status.DECLINED, Status.EXPIRED]).count()
    cancelled = decided.filter(status=Status.CANCELLED).exclude(
        close_reason__startswith="Cancelled by the buyer").count()
    delivered = orders.filter(delivered_at__isnull=False, dispatched_at__isnull=False)
    on_time = sum(1 for o in delivered if (o.delivered_at - o.placed_at).total_seconds()
                  <= (o.delivery_hours + 48) * 3600)
    return {"acceptance": round(100 * accepted / n), "cancellation": round(100 * cancelled / n),
            "on_time": round(100 * on_time / (delivered.count() or 1)) if delivered else None,
            "orders": orders.count()}


@buyer_required
@require_POST
def toggle_saved(request):
    """FR-67: save products and suppliers for deal alerts."""
    kind, pk = request.POST.get("kind"), request.POST.get("pk")
    filt = {"buyer": request.buyer}
    if kind == "product":
        filt["product"] = get_object_or_404(CatalogueProduct, pk=pk, country=request.country)
    else:
        filt["shop"] = get_object_or_404(Shop, pk=pk, country=request.country)
    existing = SavedItem.objects.filter(**filt)
    if existing.exists():
        existing.delete()
        messages.info(request, "Removed from saved.")
    else:
        SavedItem.objects.create(**filt)
        messages.success(request, "Saved. We will tell you about new deals and price drops.")
    return redirect(safe_next(request, "/"))


def advisor(request):
    """UC-28: a suggested basket, advice only (FR-68, FR-69)."""
    form = AdvisorForm(request.GET or None)
    basket = None
    if request.GET and form.is_valid():
        d = form.cleaned_data
        basket = suggest_basket(request.country, d["species"], d["count"], d["purpose"])
        audit(request.user, "advisor.request", None,
              f"{d['species']} x{d['count']} ({d['purpose']}): {len(basket)} suggestions",
              country=request.country)
    if request.method == "POST" and request.buyer:
        added = 0
        for key, val in request.POST.items():
            if key.startswith("l_") and val:
                listing = get_object_or_404(live_listings(request.country), pk=key[2:])
                try:
                    osv.add_to_cart(request.buyer, listing, int(val))
                    added += 1
                except (ValidationError, ValueError) as e:
                    _fail(request, e)
        if added:
            messages.success(request, f"{added} product(s) added to your cart.")
        return redirect("/cart/")
    return render(request, "storefront/advisor.html", {"form": form, "basket": basket})


# -------------------------------------------------------------------- cart

@require_POST
def cart_add(request):
    if request.buyer is None:
        messages.info(request, "Sign in to add products to your cart.")
        return redirect(f"/login/?next={safe_next(request, '/')}")
    listing = get_object_or_404(live_listings(request.country), pk=request.POST.get("listing"))
    deal = None
    if request.POST.get("deal"):
        deal = get_object_or_404(Deal, pk=request.POST["deal"], batch__listing=listing,
                                 status="active")
    try:
        qty = max(1, int(request.POST.get("qty") or 1))
        osv.add_to_cart(request.buyer, listing, qty, deal)
        messages.success(request, f"Added to cart: {listing.product.name_en}.")
    except (ValidationError, ValueError) as e:
        _fail(request, e)
    if request.POST.get("go") == "cart":
        return redirect("/cart/")
    return redirect(safe_next(request, "/cart/"))


@buyer_required
@require_POST
def cart_update(request, pk):
    line = get_object_or_404(CartLine, pk=pk, buyer=request.buyer)
    try:
        osv.set_cart_qty(line, int(request.POST.get("qty") or 0))
    except ValueError:
        pass
    return redirect("/cart/")


@buyer_required
def cart(request):
    """UC-29: the multi-shop cart (FR-70, FR-71)."""
    area = buyer_area(request)
    groups = osv.cart_groups(request.buyer, area)
    total = sum(g["total"] for g in groups)
    return render(request, "storefront/cart.html", {
        "groups": groups, "total": total, "area": area,
        "ok": groups and not any(g["problems"] for g in groups),
        "savings": sum(g["savings"] for g in groups)})


@buyer_required
def checkout(request):
    """UC-30 to UC-32: one order per shop, atomic FEFO reservation (FR-72 to FR-77)."""
    buyer = request.buyer
    addresses = list(buyer.addresses.select_related("area"))
    if not addresses:
        messages.info(request, "Add a delivery address first.")
        return redirect("/account/addresses/?next=/checkout/")
    addr_id = request.POST.get("address") or request.GET.get("address")
    address = next((a for a in addresses if str(a.pk) == str(addr_id)), None) or \
        buyer.default_address()
    groups = osv.cart_groups(buyer, address.area)
    if not groups:
        return redirect("/cart/")
    needs_rx = any(g["needs_rx"] for g in groups)
    rx_form = PrescriptionForm(request.POST or None, request.FILES or None) if needs_rx else None
    if request.method == "POST" and request.POST.get("place"):
        choices = {g["shop"].pk: request.POST.get(f"pay_{g['shop'].pk}") for g in groups}
        prescription = None
        if needs_rx:
            if rx_form.is_valid():
                prescription = rx_form.cleaned_data
            else:
                messages.error(request, "Complete the prescription details.")
                return render(request, "storefront/checkout.html", _ck(locals()))
        try:
            orders = osv.place_orders(
                buyer, address, choices, request.user,
                expiry_ack=bool(request.POST.get("expiry_ack")),
                cold_chain_ack=bool(request.POST.get("cold_ack")), prescription=prescription)
        except ValidationError as e:
            _fail(request, e)
        else:
            return redirect(f"/checkout/done/{orders[0].checkout_ref}/")
    return render(request, "storefront/checkout.html", _ck(locals()))


def _ck(ns):
    groups = ns["groups"]
    return {"groups": groups, "addresses": ns["addresses"], "address": ns["address"],
            "rx_form": ns["rx_form"], "needs_rx": ns["needs_rx"],
            "total": sum(g["total"] for g in groups),
            "vat": sum(g["vat"] for g in groups),
            "fees": sum(g["fee"] for g in groups),
            "subtotal": sum(g["subtotal"] for g in groups),
            "has_deal": any(g["has_deal"] for g in groups),
            "cold": any(g["cold_chain"] for g in groups),
            "chosen": {g["shop"].pk: ns["request"].POST.get(f"pay_{g['shop'].pk}") or
                       (g["methods"][0] if g["methods"] else "") for g in groups}}


@buyer_required
def checkout_done(request, ref):
    orders = Order.objects.filter(checkout_ref=ref, buyer=request.buyer).select_related("shop")
    if not orders:
        raise Http404
    return render(request, "storefront/checkout_done.html", {"orders": orders})


# ------------------------------------------------------------------ orders

@buyer_required
def orders(request):
    tab = request.GET.get("tab", "open")
    qs = Order.objects.filter(buyer=request.buyer).select_related("shop").prefetch_related("lines")
    if tab == "open":
        qs = qs.exclude(status__in=[Status.COMPLETED, Status.DECLINED, Status.CANCELLED,
                                    Status.EXPIRED])
    elif tab == "past":
        qs = qs.filter(status__in=[Status.COMPLETED, Status.DECLINED, Status.CANCELLED,
                                   Status.EXPIRED])
    return render(request, "storefront/orders.html", {"orders": qs, "tab": tab})


@buyer_required
def order_detail(request, ref):
    """UC-35, UC-40 to UC-46: one order and everything the buyer can do with it."""
    order = get_object_or_404(Order.objects.select_related("shop", "payment", "area"),
                              reference=ref, buyer=request.buyer)
    receipt_form = ReceiptForm()
    return_form = ReturnForm()
    if order.lines.filter(rx_only=True).exists() or order.lines.filter(cold_chain=True).exists():
        return_form.fields["reason"].choices = [c for c in return_form.fields["reason"].choices
                                                if c[0] in osv.RX_RETURN_REASONS]
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "receipt":
                receipt_form = ReceiptForm(request.POST, request.FILES)
                if receipt_form.is_valid():
                    osv.submit_receipt(order, receipt_form.cleaned_data["receipt"],
                                       receipt_form.cleaned_data["transfer_ref"], request.user)
                    messages.success(request, "Receipt uploaded. The seller will confirm it.")
                    return redirect(order_url(order))
            elif action == "cancel":
                osv.cancel(order, request.user, request.POST.get("reason") or
                           "Cancelled by the buyer", by="buyer")
                messages.success(request, "Order cancelled. Nothing was charged.")
                return redirect(order_url(order))
            elif action == "request_cancel":
                osv.request_cancel(order, request.user, request.POST.get("reason", ""))
                messages.success(request, "Cancellation requested. The seller will answer.")
                return redirect(order_url(order))
            elif action == "delivered":
                osv.mark_delivered(order, request.user, by_buyer=True)
                messages.success(request, "Thank you for confirming delivery.")
                return redirect(order_url(order))
            elif action == "return":
                return_form = ReturnForm(request.POST, request.FILES)
                if return_form.is_valid():
                    d = return_form.cleaned_data
                    osv.request_return(order, request.user, d["reason"], d["details"],
                                       d.get("photo"))
                    messages.success(request, "Return requested.")
                    return redirect(order_url(order))
            elif action == "dispute":
                osv.open_dispute(order, request.user, request.POST.get("reason", "").strip()
                                 or "Disagreement with the seller")
                messages.success(request, "Dispute opened. Zoovita support will contact you.")
                return redirect(order_url(order))
            elif action == "review":
                osv.leave_review(order, request.user, int(request.POST["shop_rating"]),
                                 int(request.POST["product_rating"]),
                                 request.POST.get("text", ""))
                messages.success(request, "Thank you for your review.")
                return redirect(order_url(order))
            elif action == "reorder":
                added = 0
                for line in order.active_lines():
                    try:
                        listing = live_listings(request.country).get(pk=line.listing_id)
                        osv.add_to_cart(request.buyer, listing, line.qty)
                        added += 1
                    except Exception:
                        continue
                messages.success(request, f"{added} line(s) added to your cart.")
                return redirect("/cart/")
            elif action == "message":
                body = request.POST.get("body", "").strip()
                if body:
                    Message.objects.create(shop=order.shop, buyer=request.buyer, order=order,
                                           sender=request.user, body=body)
                    osv.notify(osv.shop_staff(order.shop), f"Message from "
                               f"{request.buyer} about {order.reference}",
                               url=f"/seller/messages/{request.buyer.pk}/", email=False)
                return redirect(order_url(order) + "#messages")
        except (ValidationError, ValueError, KeyError) as e:
            _fail(request, e)
    lines = order.lines.select_related("listing__product").prefetch_related("reservations__batch")
    return render(request, "storefront/order_detail.html", {
        "order": order, "lines": lines, "events": order.events.all(),
        "receipt_form": receipt_form, "return_form": return_form,
        "steps": progress_steps(order), "returns": order.returns.all(),
        "disputes": order.disputes.all(), "rx": order.prescriptions.first(),
        "thread": Message.objects.filter(shop=order.shop, buyer=request.buyer, order=order),
        "return_days": rule_int(order.country, "return_days"),
        "can_dispute": order.status == Status.DELIVERED or (
            order.status == Status.RETURN_REQUESTED and order.returns.filter(
                status="rejected").exists())})


def order_url(order):
    return f"/orders/{order.reference}/"


def progress_steps(order):
    """The status bar on the order page (FR-96)."""
    if order.payment_method == Order.BANK:
        flow = [Status.PLACED, Status.AWAITING_PAYMENT, Status.PAID, Status.DISPATCHED,
                Status.DELIVERED, Status.COMPLETED]
    else:
        flow = [Status.PLACED, Status.ACCEPTED, Status.DISPATCHED, Status.DELIVERED,
                Status.COMPLETED]
    reached = set(order.events.values_list("status", flat=True))
    cur = order.status
    labels = {Status.AWAITING_PAYMENT: "Accepted", Status.PLACED: "Placed"}
    out = []
    for s in flow:
        out.append({"label": labels.get(s, Status(s).label), "done": s in reached,
                    "current": s == cur})
    return out


@buyer_required
def order_file(request, ref, kind):
    order = get_object_or_404(Order, reference=ref, buyer=request.buyer)
    if kind == "invoice":
        from orders.documents import invoice_pdf

        if not hasattr(order, "invoice"):
            raise Http404
        return invoice_pdf(order.invoice)
    if kind == "receipt":
        return private_file(order.payment.receipt)
    raise Http404


# ----------------------------------------------------------------- account

@buyer_required
def account(request):
    buyer = request.buyer
    orders_qs = Order.objects.filter(buyer=buyer)
    savings = orders_qs.exclude(status__in=[Status.CANCELLED, Status.DECLINED, Status.EXPIRED]) \
        .aggregate(s=Sum("savings"))["s"] or 0
    deal_units = orders_qs.filter(lines__deal__isnull=False).exclude(
        status__in=[Status.CANCELLED, Status.DECLINED, Status.EXPIRED]).aggregate(
        n=Sum("lines__qty"))["n"] or 0
    return render(request, "storefront/account.html", {
        "buyer": buyer, "open_orders": orders_qs.filter(status__in=osv.OPEN | {Status.DISPATCHED})
        .count(), "savings": savings, "deal_units": deal_units,
        "recent": orders_qs.select_related("shop")[:3],
        "docs": buyer.documents.all()})


@buyer_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST":
        if request.POST.get("action") == "delete":
            request.user.deletion_requested = timezone.now()
            request.user.save(update_fields=["deletion_requested"])
            audit(request.user, "account.delete_request", request.user, "Buyer asked for deletion")
            messages.info(request, "We received your request to delete your account. Support will "
                                   "confirm within 30 days.")
            return redirect("/account/profile/")
        if form.is_valid():
            form.save()
            messages.success(request, "Profile saved.")
            return redirect("/account/")
    return render(request, "storefront/profile.html", {"form": form})


@buyer_required
def addresses(request):
    """FR-08: addresses with a map pin."""
    buyer = request.buyer
    edit = None
    if request.GET.get("edit"):
        edit = get_object_or_404(Address, pk=request.GET["edit"], buyer=buyer)
    form = AddressForm(request.POST or None, instance=edit, country=request.country)
    if request.method == "POST":
        if request.POST.get("delete"):
            Address.objects.filter(pk=request.POST["delete"], buyer=buyer).delete()
            return redirect("/account/addresses/")
        if form.is_valid():
            addr = form.save(commit=False)
            addr.buyer = buyer
            if addr.lat is None:
                addr.lat, addr.lng = addr.area.lat, addr.area.lng
            if addr.is_default or not buyer.addresses.exists():
                buyer.addresses.update(is_default=False)
                addr.is_default = True
            addr.save()
            request.session.pop("area", None)
            messages.success(request, "Address saved.")
            return redirect(safe_next(request, "/account/addresses/"))
    return render(request, "storefront/addresses.html", {
        "addresses": buyer.addresses.select_related("area"), "form": form, "edit": edit,
        "areas": Area.objects.filter(country=request.country)})


@buyer_required
def verification(request):
    """UC-07: business verification documents (FR-17, FR-18, FR-20, FR-22)."""
    buyer = request.buyer
    form = BuyerDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if request.POST.get("action") == "convert":
            buyer.kind = Buyer.BUSINESS
            buyer.business_name = request.POST.get("business_name", "")[:120]
            buyer.business_type = request.POST.get("business_type", "other")
            buyer.cr_number = request.POST.get("cr_number", "")[:40]
            buyer.save()
            messages.success(request, "Your account is now a business account. Upload your "
                                      "documents to get verified.")
            return redirect("/account/verification/")
        if form.is_valid():
            doc = form.save(commit=False)
            doc.buyer = buyer
            doc.save()
            if buyer.status in ("unverified", "rejected"):
                buyer.status = "pending"
                buyer.save(update_fields=["status"])
            audit(request.user, "buyer.document", doc, f"{buyer}: {doc.get_doc_type_display()}",
                  country=buyer.country)
            messages.success(request, "Document uploaded. The Compliance team will review it.")
            return redirect("/account/verification/")
    dup = None
    return render(request, "storefront/verification.html", {
        "buyer": buyer, "form": form, "docs": buyer.documents.all(), "dup": dup,
        "business_types": Buyer.BUSINESS_TYPES})


@buyer_required
def saved(request):
    items = SavedItem.objects.filter(buyer=request.buyer).select_related("product", "shop")
    products = [i.product for i in items if i.product_id]
    listings = annotate(live_listings(request.country).filter(product__in=products), request.country)
    best = {}
    for l in listings:
        if l.product_id not in best or l.price < best[l.product_id].price:
            best[l.product_id] = l
    return render(request, "storefront/saved.html", {
        "listings": list(best.values()), "shops": [i.shop for i in items if i.shop_id]})


@buyer_required
def notifications(request):
    items = request.user.notifications.all()[:60]
    resp = render(request, "storefront/notifications.html", {"items": items})
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return resp


@buyer_required
def inbox(request):
    threads = Message.objects.filter(buyer=request.buyer).values("shop").annotate(
        n=Count("id")).order_by()
    shops = {s.pk: s for s in Shop.objects.filter(pk__in=[t["shop"] for t in threads])}
    rows = []
    for t in threads:
        last = Message.objects.filter(buyer=request.buyer, shop_id=t["shop"]).last()
        rows.append({"shop": shops[t["shop"]], "last": last})
    rows.sort(key=lambda r: r["last"].at, reverse=True)
    return render(request, "storefront/inbox.html", {"rows": rows})


@buyer_required
def thread(request, slug):
    """UC-47: messages with a shop (FR-106)."""
    shop = get_object_or_404(Shop, slug=slug, country=request.country)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            Message.objects.create(shop=shop, buyer=request.buyer, sender=request.user, body=body)
            osv.notify(osv.shop_staff(shop), f"New message from {request.buyer}",
                       url=f"/seller/messages/{request.buyer.pk}/", email=False)
        return redirect(f"/account/messages/{slug}/")
    msgs = Message.objects.filter(shop=shop, buyer=request.buyer)
    msgs.filter(from_shop=True).update(is_read=True)
    return render(request, "storefront/thread.html", {"shop": shop, "msgs": msgs})


# -------------------------------------------------------------------- auth

DEMO_BUYERS = [
    ("clinic@zoovita.demo", "El-Nour Vet Clinic", "Egypt · verified business, may buy Rx"),
    ("farm@zoovita.demo", "Hassan Poultry Farm", "Egypt · business, verification pending"),
    ("petowner@zoovita.demo", "Mona Adel", "Egypt · pet owner"),
    ("riyadh.clinic@zoovita.demo", "Al-Rawda Vet Clinic", "Saudi Arabia · verified business"),
    ("kw.petowner@zoovita.demo", "Fahad Al-Sabah", "Kuwait · pet owner"),
    ("uae.farm@zoovita.demo", "Al Ain Camel Farm", "UAE · verified business"),
]


def demo_cards(rows):
    users = {u.email: u for u in User.objects.filter(email__in=[r[0] for r in rows])}
    return [{"email": e, "name": n, "note": note, "initials": users[e].initials}
            for e, n, note in rows if e in users]


def login_view(request):
    """UC-03: buyer sign-in (FR-02, FR-04)."""
    form = LoginForm(request.POST or None)
    nxt = safe_next(request, "/")
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["username"],
                            password=form.cleaned_data["password"])
        if user is None:
            locked = User.objects.filter(email__iexact=form.cleaned_data["username"],
                                         is_locked=True).exists()
            form.add_error(None, "Your account is locked after 5 failed attempts. Use 'Forgot "
                                 "your password?' to unlock it." if locked else
                           "The email or password is not correct.")
        elif user.account_type != User.BUYER:
            form.add_error(None, "This is a seller or staff account. Sign in at the seller centre.")
        else:
            login(request, user)
            buyer = Buyer.objects.filter(user=user).order_by("-created_at").first()
            code = request.session.get("country")
            if not code and buyer:
                code = buyer.country.code
                request.session["country"] = code
            if user.language:
                request.session["lang"] = user.language
            resp = redirect(nxt)
            if code:
                resp.set_cookie("zv_country", code, max_age=365 * 24 * 3600, samesite="Lax")
            return resp
    return render(request, "storefront/login.html", {
        "form": form, "next": nxt, "demo_accounts": demo_cards(DEMO_BUYERS),
        "demo_password": DEMO_PASSWORD, "action": "/login/"})


def register(request):
    """UC-02: register as a business or an individual (FR-01, FR-16)."""
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user = User.objects.create_user(d["email"], d["password"], first_name=d["first_name"],
                                        last_name=d["last_name"], mobile=d["mobile"],
                                        account_type=User.BUYER, country=request.country,
                                        language=getattr(request, "LANG", "en"))
        buyer = Buyer.objects.create(user=user, country=request.country, kind=d["kind"],
                                     business_type=d.get("business_type") or "",
                                     business_name=d.get("business_name") or "",
                                     consent_at=timezone.now())
        audit(user, "buyer.register", buyer, f"{buyer} ({buyer.kind})", country=request.country)
        login(request, user)
        if buyer.is_business:
            messages.success(request, "Welcome to Zoovita. Upload your documents to buy "
                                      "prescription-only and business-only products.")
            return redirect("/account/verification/")
        messages.success(request, "Welcome to Zoovita.")
        return redirect("/account/addresses/?next=/")
    return render(request, "storefront/register.html", {"form": form})


def logout_view(request):
    """UC-05: log out and clear the session (FR-07)."""
    country = request.session.get("country")
    logout(request)
    resp = redirect("/")
    if country:
        resp.set_cookie("zv_country", country, max_age=365 * 24 * 3600, samesite="Lax")
    return resp
