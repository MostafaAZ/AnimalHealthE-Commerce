from django.urls import include, path

# Uploaded files (licences, prescriptions, receipts) are never served from
# /media/: each is returned by a view that checks who is asking (FR-18).
urlpatterns = [
    path("seller/", include("sellercentre.urls")),
    path("console/", include("console.urls")),
    path("", include("storefront.urls")),
]
