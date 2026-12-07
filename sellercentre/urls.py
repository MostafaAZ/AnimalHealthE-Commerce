from django.urls import path

from core import views as core
from . import views as v

urlpatterns = [
    path("", v.dashboard),
    path("login/", v.login_view),
    path("login/code/", v.login_code),
    path("logout/", v.logout_view),
    path("apply/", v.apply),
    path("lang/<str:code>/", core.set_language),
    path("manifest.webmanifest", core.manifest, {"realm": "seller"}),
    path("sw.js", core.service_worker, {"realm": "seller"}),
    path("offline/", core.offline),
    path("switch/<int:pk>/", v.switch_shop),
    path("reminders/<int:pk>/", v.reminder_action),
    path("orders/", v.orders),
    path("orders/<str:ref>/", v.order_detail),
    path("orders/<str:ref>/<str:kind>/", v.order_file),
    path("listings/", v.listings),
    path("listings/new/", v.listing_new),
    path("listings/request/", v.product_request),
    path("listings/<int:pk>/", v.listing_detail),
    path("stock/", v.stock),
    path("deals/", v.deals),
    path("deals/new/<int:batch_pk>/", v.deal_new),
    path("deals/<int:pk>/", v.deal_edit),
    path("messages/", v.inbox),
    path("messages/<int:buyer_pk>/", v.thread),
    path("notifications/", v.notifications),
    path("shop/", v.shop_settings),
    path("shop/zones/", v.zones),
    path("shop/team/", v.team),
    path("shop/subscription/", v.subscription),
    path("shop/documents/", v.documents),
    path("reports/", v.reports),
]
