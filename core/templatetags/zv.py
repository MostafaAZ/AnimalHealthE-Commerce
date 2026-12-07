from datetime import date
from decimal import Decimal

from django import template
from django.utils import timezone
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()

TINTS = {"mint": ("#E3F1EC", "#0E4D45"), "sky": ("#E6F0FA", "#1E4E82"),
         "sand": ("#F3E9DC", "#7A5230"), "blush": ("#FDE8E4", "#A33424")}

STATUS_TAG = {
    "placed": "tag-warn", "rx_review": "tag-rx", "accepted": "tag-ok",
    "awaiting_payment": "tag-warn", "paid": "tag-ok", "dispatched": "tag-rx",
    "delivered": "tag-ok", "completed": "tag-grey", "declined": "tag-exp",
    "cancelled": "tag-exp", "expired": "tag-exp", "return_requested": "tag-biz",
    "disputed": "tag-exp", "pending": "tag-warn", "approved": "tag-ok", "rejected": "tag-exp",
    "verified": "tag-ok", "unverified": "tag-grey", "suspended": "tag-exp", "applied": "tag-warn",
    "more_info": "tag-warn", "active": "tag-ok", "submitted": "tag-warn", "awaiting": "tag-warn",
    "confirmed": "tag-ok", "pending_cod": "tag-grey", "collected": "tag-ok", "requested": "tag-warn",
    "near_expiry": "tag-exp", "ended": "tag-grey", "withdrawn": "tag-grey", "open": "tag-exp",
    "closed": "tag-grey",
}


@register.filter
def money(amount, country):
    """Price in the country's currency and decimals, never converted (FR-12)."""
    if amount is None or country is None:
        return ""
    value = country.q(amount)
    return f"{country.currency} {value:,.{country.decimals}f}"


@register.filter
def num(amount, country):
    if amount is None or country is None:
        return ""
    return f"{country.q(amount):,.{country.decimals}f}"


@register.filter
def pname(product, lang):
    """Arabic product names where the catalogue holds them (FR-14)."""
    if product is None:
        return ""
    if lang == "ar" and getattr(product, "name_ar", ""):
        return product.name_ar
    return product.name_en


@register.filter
def loc(obj, lang):
    """Name of a country, area, category or species in the user's language."""
    if obj is None:
        return ""
    if lang == "ar" and getattr(obj, "name_ar", ""):
        return obj.name_ar
    return obj.name


@register.filter
def tint_bg(category):
    return TINTS.get(getattr(category, "tint", "mint"), TINTS["mint"])[0]


@register.filter
def tint_ink(category):
    return TINTS.get(getattr(category, "tint", "mint"), TINTS["mint"])[1]


@register.simple_tag
def status_tag(value, label=None):
    cls = STATUS_TAG.get(value, "tag-grey")
    return format_html('<span class="tag {}">{}</span>', cls,
                       label or str(value).replace("_", " ").capitalize())


@register.filter
def expiry_label(d):
    """'Exp. in 4 months' as on the concept board."""
    if not d:
        return ""
    days = (d - date.today()).days
    if days < 0:
        return "Expired"
    if days < 45:
        return f"Exp. in {days} days"
    return f"Exp. in {round(days / 30.4)} months"


@register.filter
def stars(value):
    if not value:
        return ""
    return mark_safe(f'<span class="stars"><i class="bi bi-star-fill"></i> {value}</span>')


@register.filter
def hours_label(hours):
    if hours is None:
        return ""
    if hours <= 6:
        return f"Same day ({hours} h)"
    if hours <= 24:
        return "Next day"
    return f"{(hours + 23) // 24} days"


@register.filter
def until(dt):
    """'in 5 h' / 'overdue' for a deadline."""
    if not dt:
        return ""
    secs = (dt - timezone.now()).total_seconds()
    if secs <= 0:
        return "overdue"
    hours = int(secs // 3600)
    if hours >= 48:
        return f"in {hours // 24} days"
    if hours >= 1:
        return f"in {hours} h"
    return f"in {int(secs // 60)} min"


@register.filter
def mul(a, b):
    try:
        return Decimal(a) * Decimal(b)
    except Exception:
        return ""


@register.filter
def get(d, key):
    try:
        return d.get(key)
    except AttributeError:
        return None


@register.simple_tag(takes_context=True)
def qs(context, **kwargs):
    """The current query string with some parameters replaced."""
    params = context["request"].GET.copy()
    for k, v in kwargs.items():
        if v in (None, ""):
            params.pop(k, None)
        else:
            params[k] = v
    return "?" + params.urlencode() if params else "?"


@register.inclusion_tag("zv/logo.html")
def logo(size=38, light=True):
    return {"size": size, "light": light}


@register.inclusion_tag("zv/pcard.html", takes_context=True)
def pcard(context, listing, deal=None):
    return {"listing": listing, "deal": deal, "COUNTRY": context.get("COUNTRY"),
            "LANG": context.get("LANG")}


@register.filter
def plain(value):
    """A decimal without trailing zeros, for form inputs: 400.000 to 400, 0.250 to 0.25."""
    if value is None:
        return ""
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s
