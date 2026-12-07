from django.conf import settings
from django.urls import include, path

urlpatterns = [
    path("seller/", include("sellercentre.urls")),
    path("console/", include("console.urls")),
    path("", include("storefront.urls")),
]

if settings.DEBUG:
    from django.views.static import serve

    urlpatterns.insert(0, path("media/<path:path>", serve,
                               {"document_root": settings.MEDIA_ROOT}))
