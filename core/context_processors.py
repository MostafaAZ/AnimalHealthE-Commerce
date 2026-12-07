from django.conf import settings

from .models import Country


def zoovita(request):
    lang = getattr(request, "LANG", "en")
    ctx = {"LANG": lang, "DIR": "rtl" if lang == "ar" else "ltr",
           "DEMO_MODE": settings.DEMO_MODE, "REALM": getattr(request, "realm", "buyer"),
           "COUNTRY": getattr(request, "country", None), "BUYER": getattr(request, "buyer", None),
           "ALL_COUNTRIES": Country.objects.filter(is_active=True)}
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        ctx["unread_count"] = user.notifications.filter(is_read=False).count()
    if ctx["REALM"] == "buyer" and ctx["COUNTRY"] is not None:
        from market.services import buyer_area

        ctx["DELIVERY_AREA"] = buyer_area(request)
    if ctx["REALM"] == "buyer" and ctx["BUYER"] is not None:
        from orders.models import CartLine

        ctx["cart_count"] = sum(CartLine.objects.filter(buyer=ctx["BUYER"])
                                .values_list("qty", flat=True))
    return ctx
