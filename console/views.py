"""Platform console (UC-08, UC-10, UC-12, UC-15, UC-45, UC-51 to UC-55)."""
from datetime import timedelta
from functools import wraps

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.auth import check_code, issue_code
from core.models import AuditLog, BusinessRule, Country, Notification, OneTimeCode, StaffRole, User
from core.rules import DEFAULT_RULES, ensure_rules
from core.services import audit, verify_audit_chain
from core.views import DEMO_PASSWORD, private_file, safe_next
from market.models import (Buyer, BuyerDocument, CatalogueProduct, Listing, Shop, ShopDocument,
                           Subscription, SubscriptionPlan)
from orders import services as osv
from orders.documents import excel
from orders.models import Dispute, Message, Order, Review, Status
from storefront.forms import StyledForm, StyledModelForm
from storefront.views import demo_cards

from . import services as csv

S = StaffRole
CLOSED = [Status.DECLINED, Status.CANCELLED, Status.EXPIRED]


# ------------------------------------------------------------------ access

def staff_required(*roles):
    """Platform staff, signed in with the one-time code, with a role (FR-03, FR-05, FR-06)."""
    def deco(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated or not request.session.get("otp_ok") or \
                    user.account_type != User.STAFF:
                return redirect(f"/console/login/?next={request.get_full_path()}")
            if roles and not user.has_role(*roles):
                messages.error(request, "Your role does not include that page.")
                return redirect("/console/")
            request.scope = list(user.countries_scope())
            code = request.session.get("console_country", "all")
            chosen = [c for c in request.scope if c.code == code]
            request.countries = chosen or request.scope
            request.one_country = chosen[0] if chosen else None
            return view(request, *args, **kwargs)
        return wrapper
    return deco


def in_scope(request, country):
    if country not in request.scope:
        raise Http404
    return country


def ctx(request, **kw):
    cs = request.countries
    kw.update({
        "scope": request.scope, "one_country": request.one_country,
        "n_buyers": Buyer.objects.filter(country__in=cs, status="pending").count(),
        "n_shops": Shop.objects.filter(country__in=cs, status__in=["applied", "more_info"]).count(),
        "n_products": CatalogueProduct.objects.filter(country__in=cs, status="pending").count(),
        "n_subs": Subscription.objects.filter(shop__country__in=cs, status="submitted").count(),
        "n_disputes": Dispute.objects.filter(order__country__in=cs, status="open").count(),
        "n_rules": BusinessRule.objects.filter(country__in=cs, changed_by__isnull=False,
                                                approved_by__isnull=True).count(),
    })
    return kw


def _fail(request, err):
    messages.error(request, " ".join(getattr(err, "messages", [str(err)])))


def _act(request, fn, *args, ok="Done.", **kwargs):
    try:
        fn(*args, **kwargs)
        messages.success(request, ok)
        return True
    except ValidationError as e:
        _fail(request, e)
        return False


@staff_required()
def set_country(request, code):
    request.session["console_country"] = code if code in [c.code for c in request.scope] else "all"
    return redirect(safe_next(request, "/console/"))


# ------------------------------------------------------------- dashboard

@staff_required()
def dashboard(request):
    """UC-54: the marketplace at a glance, per country (FR-117)."""
    since = timezone.now() - timedelta(days=30)
    rows = []
    for c in request.countries:
        orders = Order.objects.filter(country=c, placed_at__gte=since).exclude(status__in=CLOSED)
        agg = orders.aggregate(n=Count("id"), gmv=Sum("total"))
        deal_orders = orders.filter(lines__deal__isnull=False).distinct().count()
        subs = Subscription.objects.filter(shop__country=c, status="active",
                                           end__gte=timezone.localdate())
        all_orders = Order.objects.filter(country=c, placed_at__gte=since)
        rows.append({
            "c": c, "orders": agg["n"] or 0, "gmv": agg["gmv"] or 0, "deal_orders": deal_orders,
            "shops": Shop.objects.filter(country=c, status="approved").count(),
            "live_shops": sum(1 for s in Shop.objects.filter(country=c, status="approved")
                              if s.is_live),
            "buyers": Buyer.objects.filter(country=c).count(),
            "verified": Buyer.objects.filter(country=c, status="verified").count(),
            "mrr": sum(s.plan.fee / s.plan.period_months for s in subs.select_related("plan")),
            "cancel_rate": round(100 * all_orders.filter(status__in=CLOSED).count() /
                                 all_orders.count()) if all_orders.count() else 0,
            "disputes": Dispute.objects.filter(order__country=c, status="open").count(),
        })
    days = []
    for i in range(29, -1, -1):
        d = timezone.localdate() - timedelta(days=i)
        days.append([d.strftime("%d %b")] + [
            Order.objects.filter(country=r["c"], placed_at__date=d).exclude(
                status__in=CLOSED).count() for r in rows])
    recent = AuditLog.objects.filter(Q(country__in=request.countries) | Q(country__isnull=True)) \
        .select_related("user", "country")[:8]
    return render(request, "console/dashboard.html", ctx(request, rows=rows, days=days,
                                                         recent=recent, can_jobs=request.user.has_role(
                                                             S.COUNTRY_MANAGER)))


@staff_required(S.COUNTRY_MANAGER)
@require_POST
def run_jobs(request):
    """Run the daily jobs now (FR-121), for a demo or after an outage."""
    out = {}
    for c in request.countries:
        for k, v in osv.run_daily_jobs(c).items():
            out[k] = out.get(k, 0) + (v if isinstance(v, int) else 0)
    audit(request.user, "jobs.run", None, ", ".join(f"{k}={v}" for k, v in out.items()))
    messages.success(request, "Daily jobs ran: " + (", ".join(
        f"{k.replace('_', ' ')} {v}" for k, v in out.items()) or "nothing to do") + ".")
    return redirect("/console/")


# ------------------------------------------------------------------ buyers

@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER, S.SUPPORT)
def buyers(request):
    """UC-08: verification queue and buyer search (FR-17)."""
    tab = request.GET.get("tab", "pending")
    qs = Buyer.objects.filter(country__in=request.countries).select_related("user", "country")
    if tab != "all":
        qs = qs.filter(status=tab)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(business_name__icontains=q) | Q(user__email__icontains=q) |
                       Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) |
                       Q(user__mobile__icontains=q) | Q(cr_number__icontains=q))
    page = Paginator(qs.annotate(n_orders=Count("orders")).order_by("-created_at"), 30).get_page(request.GET.get("page"))
    return render(request, "console/buyers.html", ctx(request, page=page, tab=tab, q=q,
                                                      tabs=[("pending", "To verify"),
                                                            ("verified", "Verified"),
                                                            ("rejected", "Rejected"),
                                                            ("suspended", "Suspended"),
                                                            ("unverified", "Not verified"),
                                                            ("all", "All")]))


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER, S.SUPPORT)
def buyer_detail(request, pk):
    buyer = get_object_or_404(Buyer.objects.select_related("user", "country"), pk=pk)
    in_scope(request, buyer.country)
    can_decide = request.user.has_role(S.COMPLIANCE)
    if request.method == "POST" and can_decide:
        a = request.POST.get("action")
        if a in ("doc_ok", "doc_reject"):
            doc = get_object_or_404(BuyerDocument, pk=request.POST.get("doc"), buyer=buyer)
            _act(request, csv.review_buyer_document, doc, request.user, a == "doc_ok",
                 request.POST.get("note", ""), ok="Document reviewed.")
        elif a == "decide":
            perms = {p: request.POST.get(p) == "on" for p in csv.BUYER_PERMS}
            _act(request, csv.decide_buyer, buyer, request.user, request.POST.get("decision"),
                 request.POST.get("note", "").strip(), perms, ok="Buyer updated.")
        elif a == "unlock":
            buyer.user.is_locked = False
            buyer.user.failed_login_attempts = 0
            buyer.user.save(update_fields=["is_locked", "failed_login_attempts"])
            audit(request.user, "user.unlock", buyer.user, str(buyer.user), country=buyer.country)
            messages.success(request, "Account unlocked.")
        return redirect(request.path)
    orders = buyer.orders.select_related("shop").order_by("-placed_at")[:15]
    log = AuditLog.objects.filter(record_type="Buyer", record_id=str(buyer.pk))[:10]
    return render(request, "console/buyer_detail.html", ctx(
        request, b=buyer, docs=buyer.documents.all(), orders=orders, log=log,
        can_decide=can_decide, addresses=buyer.addresses.all()))


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER, S.SUPPORT)
def buyer_doc_file(request, pk):
    doc = get_object_or_404(BuyerDocument, pk=pk)
    in_scope(request, doc.buyer.country)
    audit(request.user, "buyer_doc.view", doc.buyer, doc.get_doc_type_display(),
          country=doc.buyer.country)
    return private_file(doc.file)


# ------------------------------------------------------------------- shops

@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER, S.SUPPORT, S.FINANCE)
def shops(request):
    """UC-10, UC-53: shop applications and every shop (FR-25, FR-116)."""
    tab = request.GET.get("tab", "applied")
    qs = Shop.objects.filter(country__in=request.countries).select_related("country", "area")
    if tab == "applied":
        qs = qs.filter(status__in=["applied", "more_info"])
    elif tab != "all":
        qs = qs.filter(status=tab)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(legal_name__icontains=q) | Q(cr_number__icontains=q))
    qs = qs.annotate(n_listings=Count("listings", distinct=True),
                     n_orders=Count("orders", distinct=True))
    return render(request, "console/shops.html", ctx(request, shops=qs, tab=tab, q=q, tabs=[
        ("applied", "Applications"), ("approved", "Approved"), ("suspended", "Suspended"),
        ("rejected", "Rejected"), ("all", "All")]))


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER, S.SUPPORT, S.FINANCE)
def shop_detail(request, pk):
    shop = get_object_or_404(Shop.objects.select_related("country"), pk=pk)
    in_scope(request, shop.country)
    u = request.user
    if request.method == "POST":
        a = request.POST.get("action")
        note = request.POST.get("note", "").strip()
        if a in ("doc_ok", "doc_reject") and u.has_role(S.COMPLIANCE):
            doc = get_object_or_404(ShopDocument, pk=request.POST.get("doc"), shop=shop)
            _act(request, csv.review_shop_document, doc, u, a == "doc_ok", note,
                 ok="Document reviewed.")
        elif a == "decide" and u.has_role(S.COMPLIANCE, S.COUNTRY_MANAGER):
            _act(request, csv.decide_shop, shop, u, request.POST.get("decision"), note,
                 ok="Shop updated.")
        elif a == "hide" and u.has_role(S.COMPLIANCE, S.COUNTRY_MANAGER):
            listing = get_object_or_404(Listing, pk=request.POST.get("listing"), shop=shop)
            _act(request, csv.hide_listing, listing, u, note, ok="Listing hidden.")
        elif a == "restore" and u.has_role(S.COMPLIANCE, S.COUNTRY_MANAGER):
            listing = get_object_or_404(Listing, pk=request.POST.get("listing"), shop=shop)
            _act(request, csv.restore_listing, listing, u, ok="Listing restored.")
        else:
            messages.error(request, "Your role does not allow that.")
        return redirect(request.path + ("#listings" if a in ("hide", "restore") else ""))
    listings = shop.listings.select_related("product").order_by("is_active", "product__name_en")
    return render(request, "console/shop_detail.html", ctx(
        request, s=shop, docs=shop.documents.all(), team=shop.members.select_related("user"),
        subs=shop.subscriptions.select_related("plan"), listings=listings,
        zones=shop.zones.select_related("area"),
        orders=shop.orders.select_related("buyer").order_by("-placed_at")[:10],
        rating=shop.rating(), log=AuditLog.objects.filter(record_type="Shop",
                                                          record_id=str(shop.pk))[:10]))


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER)
def shop_doc_file(request, pk):
    doc = get_object_or_404(ShopDocument, pk=pk)
    in_scope(request, doc.shop.country)
    return private_file(doc.file)


# --------------------------------------------------------------- catalogue

class ProductForm(StyledModelForm):
    class Meta:
        model = CatalogueProduct
        fields = ["name_en", "name_ar", "brand", "active_ingredients", "form", "strength",
                  "pack_size", "category", "species", "manufacturer", "registration_no",
                  "registration_expiry", "rx_only", "business_only", "storage", "description"]
        widgets = {"registration_expiry": forms.DateInput(attrs={"type": "date"}),
                   "description": forms.Textarea(attrs={"rows": 3}),
                   "species": forms.CheckboxSelectMultiple}


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER)
def catalogue(request):
    """UC-15: the country master catalogue and seller requests (FR-36 to FR-38)."""
    tab = request.GET.get("tab", "pending")
    qs = CatalogueProduct.objects.filter(country__in=request.countries) \
        .select_related("country", "category", "requested_by")
    qs = qs.filter(status=tab) if tab != "all" else qs
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(name_en__icontains=q) | Q(active_ingredients__icontains=q) |
                       Q(registration_no__icontains=q))
    qs = qs.annotate(n_listings=Count("listings"))
    return render(request, "console/catalogue.html", ctx(request, products=qs, tab=tab, q=q, tabs=[
        ("pending", "Requests"), ("active", "Active"), ("rejected", "Rejected"),
        ("withdrawn", "Withdrawn"), ("all", "All")]))


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER)
def product_detail(request, pk):
    p = get_object_or_404(CatalogueProduct, pk=pk)
    in_scope(request, p.country)
    form = ProductForm(request.POST or None, instance=p)
    if request.method == "POST":
        a = request.POST.get("action")
        note = request.POST.get("note", "").strip()
        if a == "save" and form.is_valid():
            form.save()
            audit(request.user, "product.edit", p, p.name_en, country=p.country)
            messages.success(request, "Product saved.")
        elif a == "approve":
            if form.is_valid():
                form.save()
                _act(request, csv.decide_product, p, request.user, True, ok="Added to the catalogue.")
        elif a == "reject":
            _act(request, csv.decide_product, p, request.user, False, note, ok="Request rejected.")
        elif a == "withdraw":
            _act(request, csv.withdraw_product, p, request.user, note,
                 ok="Withdrawn. Every listing of it is hidden.")
        if not form.errors:
            return redirect(request.path)
    listings = p.listings.select_related("shop")
    return render(request, "console/product_detail.html", ctx(request, p=p, form=form,
                                                              listings=listings))


@staff_required(S.COMPLIANCE, S.COUNTRY_MANAGER)
def product_new(request):
    country = request.one_country or request.scope[0]
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        p = form.save(commit=False)
        p.country = country
        p.status = "active"
        p.save()
        form.save_m2m()
        audit(request.user, "product.add", p, p.name_en, country=country)
        messages.success(request, f"{p.name_en} added to the {country.name} catalogue.")
        return redirect(f"/console/catalogue/{p.pk}/")
    return render(request, "console/product_new.html", ctx(request, form=form, country=country))


# ----------------------------------------------------------- subscriptions

@staff_required(S.FINANCE, S.COUNTRY_MANAGER)
def subscriptions(request):
    """UC-12: confirm subscription transfers to Zoovita (FR-28)."""
    tab = request.GET.get("tab", "submitted")
    qs = Subscription.objects.filter(shop__country__in=request.countries) \
        .select_related("shop__country", "plan", "confirmed_by")
    qs = qs.filter(status=tab) if tab != "all" else qs
    if request.method == "POST" and request.user.has_role(S.FINANCE):
        sub = get_object_or_404(Subscription, pk=request.POST.get("sub"),
                                shop__country__in=request.scope)
        if request.POST.get("action") == "confirm":
            _act(request, csv.confirm_subscription, sub, request.user, ok="Payment confirmed.")
        else:
            _act(request, csv.reject_subscription, sub, request.user,
                 request.POST.get("note", "").strip(), ok="Receipt rejected.")
        return redirect(request.get_full_path())
    if request.GET.get("export"):
        return excel("subscriptions.xlsx", ["Reference", "Country", "Shop", "Plan", "Fee",
                                            "Currency", "Status", "Start", "End", "Confirmed by"],
                     [[s.reference, s.shop.country.code, s.shop.name, s.plan.name, s.plan.fee,
                       s.shop.country.currency, s.get_status_display(), s.start, s.end,
                       str(s.confirmed_by or "")] for s in qs], "Subscriptions")
    return render(request, "console/subscriptions.html", ctx(request, subs=qs, tab=tab, tabs=[
        ("submitted", "To confirm"), ("pending", "Awaiting payment"), ("active", "Active"),
        ("rejected", "Rejected"), ("expired", "Expired"), ("all", "All")]))


@staff_required(S.FINANCE, S.COUNTRY_MANAGER)
def subscription_receipt(request, pk):
    sub = get_object_or_404(Subscription, pk=pk)
    in_scope(request, sub.shop.country)
    return private_file(sub.receipt)


# ------------------------------------------------------------------ orders

@staff_required(S.SUPPORT, S.COUNTRY_MANAGER, S.FINANCE)
def orders(request):
    """Support looks up any order in its countries (UC-45)."""
    qs = Order.objects.filter(country__in=request.countries).select_related("buyer", "shop",
                                                                           "country")
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(reference__icontains=q) | Q(buyer__business_name__icontains=q) |
                       Q(buyer__user__email__icontains=q) | Q(shop__name__icontains=q))
    page = Paginator(qs.order_by("-placed_at"), 30).get_page(request.GET.get("page"))
    return render(request, "console/orders.html", ctx(request, page=page, q=q, status=status,
                                                      statuses=Status.choices))


@staff_required(S.SUPPORT, S.COUNTRY_MANAGER, S.FINANCE)
def order_detail(request, ref):
    order = get_object_or_404(Order.objects.select_related("buyer__user", "shop", "country"),
                              reference=ref)
    in_scope(request, order.country)
    dispute = order.disputes.order_by("-opened_at").first()
    if request.method == "POST" and request.user.has_role(S.SUPPORT):
        a = request.POST.get("action")
        if a == "close_dispute" and dispute and dispute.status == "open":
            note = request.POST.get("note", "").strip()
            if not note:
                messages.error(request, "Write the outcome both parties will see.")
            else:
                _act(request, osv.close_dispute, dispute, request.user,
                     request.POST.get("outcome"), note, request.POST.get("warn") == "on",
                     ok="Dispute closed.")
        elif a == "cancel":
            _act(request, osv.cancel, order, request.user, request.POST.get("note", "Cancelled by "
                 "Zoovita support").strip() or "Cancelled by Zoovita support", by="platform",
                 ok="Order cancelled.")
        return redirect(request.path)
    return render(request, "console/order_detail.html", ctx(
        request, o=order, dispute=dispute, lines=order.lines.prefetch_related("reservations__batch"),
        events=order.events.select_related("user"), returns=order.returns.all(),
        msgs=Message.objects.filter(order=order).select_related("sender").order_by("at"),
        payment=getattr(order, "payment", None), invoice=getattr(order, "invoice", None),
        review=getattr(order, "review", None)))


@staff_required(S.SUPPORT, S.COUNTRY_MANAGER)
def disputes(request):
    """UC-45: mediate disputes (FR-103, FR-104)."""
    tab = request.GET.get("tab", "open")
    qs = Dispute.objects.filter(order__country__in=request.countries) \
        .select_related("order__buyer", "order__shop", "order__country", "agent")
    qs = qs.filter(status=tab) if tab != "all" else qs
    return render(request, "console/disputes.html", ctx(request, disputes=qs.order_by("-opened_at"),
                                                        tab=tab))


# ---------------------------------------------------------------- reviews

@staff_required(S.SUPPORT, S.COMPLIANCE, S.COUNTRY_MANAGER)
def reviews(request):
    """UC-53: moderate reviews (FR-105)."""
    qs = Review.objects.filter(order__country__in=request.countries) \
        .select_related("order__buyer", "order__shop").order_by("-created_at")
    if request.method == "POST":
        r = get_object_or_404(Review, pk=request.POST.get("review"),
                              order__country__in=request.scope)
        hide = request.POST.get("action") == "hide"
        _act(request, csv.set_review_hidden, r, request.user, hide,
             request.POST.get("note", "").strip(), ok="Review hidden." if hide else "Review shown.")
        return redirect(request.get_full_path())
    if request.GET.get("tab") == "hidden":
        qs = qs.filter(is_hidden=True)
    elif request.GET.get("tab") == "low":
        qs = qs.filter(Q(shop_rating__lte=2) | Q(product_rating__lte=2))
    return render(request, "console/reviews.html", ctx(request, reviews=qs[:100],
                                                       tab=request.GET.get("tab", "all")))


# ------------------------------------------------------------------ rules

@staff_required(S.COUNTRY_MANAGER)
def rules(request):
    """UC-52: business rules per country (FR-114)."""
    for c in request.countries:
        ensure_rules(c)
    if request.method == "POST":
        a = request.POST.get("action")
        if a == "approve":
            r = get_object_or_404(BusinessRule, pk=request.POST.get("rule"),
                                  country__in=request.scope)
            if StaffRole.SUPER_ADMIN not in request.user.staff_roles:
                messages.error(request, "Only a Super Administrator approves rule changes.")
            else:
                _act(request, csv.approve_rule, r, request.user, ok="Change approved.")
        else:
            c = get_object_or_404(Country, code=request.POST.get("country"))
            in_scope(request, c)
            _act(request, csv.set_rule, c, request.POST.get("key"), request.POST.get("value"),
                 request.user, ok=f"{c.name}: rule saved.")
        return redirect(request.path)
    values = {(r.country_id, r.key): r for r in BusinessRule.objects.filter(
        country__in=request.countries).select_related("changed_by", "approved_by")}
    table = [{"key": k, "name": d[0], "unit": d[2], "help": d[3], "fr": d[4],
              "cells": [(c, values.get((c.pk, k))) for c in request.countries]}
             for k, d in DEFAULT_RULES.items()]
    return render(request, "console/rules.html", ctx(request, table=table,
                                                     countries=request.countries))


# ---------------------------------------------------------- countries/plans

class CountryForm(StyledModelForm):
    class Meta:
        model = Country
        fields = ["name", "name_ar", "currency", "decimals", "vat_rate", "time_zone", "dial_code",
                  "regulator", "tax_label", "platform_bank", "platform_iban", "is_active"]


class PlanForm(StyledModelForm):
    class Meta:
        model = SubscriptionPlan
        fields = ["name", "fee", "period_months", "listing_limit", "deal_limit", "team_limit",
                  "is_active"]


@staff_required(S.SUPER_ADMIN)
def countries(request):
    """UC-52: countries, currencies, VAT and plans (FR-113, FR-27)."""
    return render(request, "console/countries.html", ctx(request, all_countries=[
        (c, c.plans.all()) for c in Country.objects.all()]))


@staff_required(S.SUPER_ADMIN)
def country_edit(request, code):
    c = get_object_or_404(Country, code=code)
    form = CountryForm(request.POST or None, instance=c)
    if request.method == "POST" and form.is_valid():
        old = {f: str(form.initial.get(f)) for f in form.changed_data}
        form.save()
        audit(request.user, "country.edit", c, c.name, old=old,
              new={f: str(form.cleaned_data[f]) for f in form.changed_data}, country=c)
        messages.success(request, f"{c.name} saved.")
        return redirect("/console/countries/")
    return render(request, "console/edit.html", ctx(request, form=form, title=f"{c.flag} {c.name}",
                                                    back="/console/countries/"))


@staff_required(S.SUPER_ADMIN)
def plan_edit(request, pk=None, code=None):
    plan = get_object_or_404(SubscriptionPlan, pk=pk) if pk else None
    country = plan.country if plan else get_object_or_404(Country, code=code)
    form = PlanForm(request.POST or None, instance=plan)
    if request.method == "POST" and form.is_valid():
        p = form.save(commit=False)
        p.country = country
        p.save()
        audit(request.user, "plan.edit", p, f"{p} {p.fee}", country=country)
        messages.success(request, "Plan saved. Current subscriptions keep their price until "
                                  "renewal.")
        return redirect("/console/countries/")
    return render(request, "console/edit.html", ctx(
        request, form=form, back="/console/countries/",
        title=f"{country.flag} {plan.name + ' plan' if plan else 'New plan'} · {country.name}"))


# ------------------------------------------------------------------ audit

@staff_required(S.SUPER_ADMIN, S.COUNTRY_MANAGER, S.COMPLIANCE, S.FINANCE)
def audit_log(request):
    """UC-55: the append-only audit trail (FR-120)."""
    qs = AuditLog.objects.filter(Q(country__in=request.countries) | Q(country__isnull=True)) \
        .select_related("user", "country")
    action = request.GET.get("action", "").strip()
    if action:
        qs = qs.filter(action__startswith=action)
    q = request.GET.get("q", "").strip()
    if q:
        qs = qs.filter(Q(summary__icontains=q) | Q(user__email__icontains=q) |
                       Q(record_id=q))
    if request.GET.get("export"):
        return excel("audit-trail.xlsx", ["Time", "User", "Country", "Action", "Record", "Summary",
                                          "Old", "New", "Hash"],
                     [[timezone.localtime(a.at).replace(tzinfo=None), str(a.user or "system"),
                       a.country.code if a.country else "", a.action,
                       f"{a.record_type} {a.record_id}", a.summary, str(a.old_value or ""),
                       str(a.new_value or ""), a.hash] for a in qs[:5000]], "Audit trail")
    chain = None
    if request.GET.get("verify"):
        chain = verify_audit_chain()
    actions = sorted({a.split(".")[0] for a in AuditLog.objects.values_list("action", flat=True)})
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    return render(request, "console/audit.html", ctx(request, page=page, action=action, q=q,
                                                     actions=actions, chain=chain,
                                                     total=AuditLog.objects.count()))


# ------------------------------------------------------------------ staff

class StaffForm(StyledForm):
    email = forms.EmailField()
    first_name = forms.CharField()
    last_name = forms.CharField()
    roles = forms.MultipleChoiceField(choices=S.choices, widget=forms.CheckboxSelectMultiple)
    countries = forms.ModelMultipleChoiceField(queryset=Country.objects.all(),
                                               widget=forms.CheckboxSelectMultiple, required=False)


@staff_required(S.SUPER_ADMIN)
def staff(request):
    """UC-51: staff accounts, roles and the countries they act in (FR-05, FR-06)."""
    form = StaffForm(request.POST or None)
    if request.method == "POST":
        a = request.POST.get("action")
        if a == "unlock":
            u = get_object_or_404(User, pk=request.POST.get("user"))
            u.is_locked = False
            u.failed_login_attempts = 0
            u.save(update_fields=["is_locked", "failed_login_attempts"])
            audit(request.user, "user.unlock", u, str(u))
            messages.success(request, f"{u} unlocked.")
            return redirect(request.path)
        if a == "disable":
            u = get_object_or_404(User, pk=request.POST.get("user"), account_type=User.STAFF)
            if u == request.user:
                messages.error(request, "You cannot disable your own account.")
            else:
                u.is_active = not u.is_active
                u.save(update_fields=["is_active"])
                audit(request.user, "staff.disable" if not u.is_active else "staff.enable", u, str(u))
                messages.success(request, f"{u} {'enabled' if u.is_active else 'disabled'}.")
            return redirect(request.path)
        if form.is_valid():
            d = form.cleaned_data
            u = User.objects.filter(email__iexact=d["email"]).first()
            if u and u.account_type != User.STAFF:
                form.add_error("email", "This email belongs to a buyer or seller account.")
            else:
                if not u:
                    import secrets

                    u = User.objects.create_user(d["email"], secrets.token_urlsafe(12),
                                                 account_type=User.STAFF)
                u.first_name, u.last_name = d["first_name"], d["last_name"]
                u.staff_roles = d["roles"]
                u.save()
                u.staff_countries.set(d["countries"])
                audit(request.user, "staff.save", u, f"{u}: {', '.join(d['roles'])}",
                      new={"roles": d["roles"], "countries": [c.code for c in d["countries"]]})
                messages.success(request, f"{u} saved. They set a password from the sign-in page.")
                return redirect(request.path)
    team = User.objects.filter(account_type=User.STAFF).prefetch_related("staff_countries")
    locked = User.objects.filter(is_locked=True)
    return render(request, "console/staff.html", ctx(request, team=team, form=form, locked=locked))


# ---------------------------------------------------------- notifications

@staff_required()
def notifications(request):
    items = Notification.objects.filter(user=request.user).order_by("-created_at")[:60]
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return render(request, "console/notifications.html", ctx(request, items=items))


# ------------------------------------------------------------------- auth

DEMO_STAFF = [
    ("admin@zoovita.demo", "Sara Mansour", "Super Administrator · every country"),
    ("manager.eg@zoovita.demo", "Karim Fouad", "Country Manager · Egypt"),
    ("compliance@zoovita.demo", "Nadia Hamdy", "Compliance Officer"),
    ("finance@zoovita.demo", "Omar Saleh", "Platform Finance Officer"),
    ("support@zoovita.demo", "Laila Youssef", "Support Agent"),
]


class StaffLogin(StyledForm):
    username = forms.CharField(label="Email")
    password = forms.CharField(widget=forms.PasswordInput)


def login_view(request):
    form = StaffLogin(request.POST or None)
    nxt = safe_next(request, "/console/")
    if request.method == "POST" and form.is_valid():
        user = authenticate(request, username=form.cleaned_data["username"],
                            password=form.cleaned_data["password"])
        if user is None:
            form.add_error(None, "The email or password is not correct, or the account is locked.")
        elif user.account_type != User.STAFF:
            form.add_error(None, "This is not a Zoovita staff account.")
        else:
            code = issue_code(user)
            from django.core.mail import send_mail

            send_mail("Your Zoovita console code", f"Your code is {code}. It expires in 10 "
                      "minutes.", None, [user.email], fail_silently=True)
            request.session["otp_user"] = user.pk
            request.session["otp_next"] = nxt
            return redirect("/console/login/code/")
    return render(request, "console/login.html", {
        "form": form, "next": nxt, "demo_accounts": demo_cards(DEMO_STAFF),
        "demo_password": DEMO_PASSWORD, "action": "/console/login/"})


def login_code(request):
    uid = request.session.get("otp_user")
    if not uid:
        return redirect("/console/login/")
    user = get_object_or_404(User, pk=uid)
    error = None
    if request.method == "POST":
        if check_code(user, request.POST.get("code")):
            nxt = request.session.get("otp_next", "/console/")
            login(request, user, backend="core.auth.EmailBackend")
            request.session["otp_ok"] = True
            audit(user, "login.staff", user, "Staff signed in")
            return redirect(nxt)
        error = "The code is not correct or has expired."
    if request.GET.get("resend"):
        issue_code(user)
    demo_code = None
    if settings.DEMO_MODE:
        demo_code = OneTimeCode.objects.filter(user=user, used=False).order_by("-id") \
            .values_list("code", flat=True).first()
    return render(request, "console/login_code.html", {"email": user.email, "error": error,
                                                       "demo_code": demo_code})


def logout_view(request):
    logout(request)
    return redirect("/console/login/")
