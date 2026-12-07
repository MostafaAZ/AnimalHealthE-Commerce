from django.urls import path

from core import views as core_views

from . import views as v

urlpatterns = [
    path("", v.dashboard),
    path("country/<str:code>/", v.set_country),
    path("jobs/", v.run_jobs),
    path("buyers/", v.buyers),
    path("buyers/<int:pk>/", v.buyer_detail),
    path("buyers/docs/<int:pk>/", v.buyer_doc_file),
    path("shops/", v.shops),
    path("shops/<int:pk>/", v.shop_detail),
    path("shops/docs/<int:pk>/", v.shop_doc_file),
    path("catalogue/", v.catalogue),
    path("catalogue/new/", v.product_new),
    path("catalogue/<int:pk>/", v.product_detail),
    path("subscriptions/", v.subscriptions),
    path("subscriptions/<int:pk>/receipt/", v.subscription_receipt),
    path("orders/", v.orders),
    path("orders/<str:ref>/", v.order_detail),
    path("disputes/", v.disputes),
    path("reviews/", v.reviews),
    path("rules/", v.rules),
    path("countries/", v.countries),
    path("countries/<str:code>/", v.country_edit),
    path("countries/<str:code>/plans/new/", v.plan_edit),
    path("plans/<int:pk>/", v.plan_edit),
    path("audit/", v.audit_log),
    path("staff/", v.staff),
    path("notifications/", v.notifications),
    path("login/", v.login_view),
    path("login/code/", v.login_code),
    path("logout/", v.logout_view),
    path("forgot/", core_views.forgot, {"realm": "console"}),
    path("lang/<str:code>/", core_views.set_language),
]
