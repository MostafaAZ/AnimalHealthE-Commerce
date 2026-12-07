"""Login realms and the buyer's country (FR-02, FR-09, FR-10)."""
import time
from importlib import import_module

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.sessions.backends.base import UpdateError
from django.contrib.sessions.exceptions import SessionInterrupted
from django.shortcuts import redirect
from django.utils.cache import patch_vary_headers
from django.utils.http import http_date

from .models import Country, User

REALMS = (("/seller/", "seller"), ("/console/", "console"))
COOKIES = {"buyer": "zv_buyer", "seller": "zv_seller", "console": "zv_console"}
ACCOUNT = {"buyer": User.BUYER, "seller": User.SELLER, "console": User.STAFF}


def realm_of(path):
    for prefix, realm in REALMS:
        if path.startswith(prefix):
            return realm
    return "buyer"


class RealmSessionMiddleware:
    """One session cookie per application.

    The buyer site, the seller centre and the console each keep their own
    session, so one browser can be signed in to all three at once during a
    demo while no session ever crosses from one application to another.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.SessionStore = import_module(settings.SESSION_ENGINE).SessionStore

    def __call__(self, request):
        request.realm = realm_of(request.path)
        name = COOKIES[request.realm]
        request.session = self.SessionStore(request.COOKIES.get(name))
        response = self.get_response(request)
        return self._save(request, response, name)

    def _save(self, request, response, name):
        try:
            accessed = request.session.accessed
            modified = request.session.modified
            empty = request.session.is_empty()
        except AttributeError:
            return response
        if name in request.COOKIES and empty:
            response.delete_cookie(name, path="/", samesite=settings.SESSION_COOKIE_SAMESITE)
            need_vary = True
        else:
            need_vary = accessed
            if modified and not empty:
                if request.session.get_expire_at_browser_close():
                    max_age, expires = None, None
                else:
                    max_age = request.session.get_expiry_age()
                    expires = http_date(time.time() + max_age)
                if response.status_code < 500:
                    try:
                        request.session.save()
                    except UpdateError:
                        raise SessionInterrupted("The session was deleted before the request "
                                                 "completed.")
                    response.set_cookie(name, request.session.session_key, max_age=max_age,
                                        expires=expires, path="/",
                                        secure=settings.SESSION_COOKIE_SECURE or None,
                                        httponly=True, samesite=settings.SESSION_COOKIE_SAMESITE)
                    need_vary = True
        if need_vary:
            patch_vary_headers(response, ("Cookie",))
        return response


class RealmGuardMiddleware:
    """A session is only accepted by the application it was opened in."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            if user.account_type != ACCOUNT[request.realm] or user.is_locked:
                logout(request)
        return self.get_response(request)


OPEN_PATHS = ("/choose-country/", "/static/", "/media/", "/lang/", "/manifest", "/sw.js",
              "/offline/", "/favicon")


class CountryMiddleware:
    """Every buyer screen belongs to one country (FR-09, FR-10)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.country = None
        request.buyer = None
        if request.realm == "buyer":
            code = request.session.get("country") or request.COOKIES.get("zv_country")
            user = request.user
            if not code and user.is_authenticated and user.country_id:
                code = user.country.code
            if code:
                request.country = Country.objects.filter(code=code, is_active=True).first()
            if request.country is None and not request.path.startswith(OPEN_PATHS):
                return redirect(f"/choose-country/?next={request.get_full_path()}")
            if request.country is not None and user.is_authenticated:
                from market.services import buyer_for

                request.buyer = buyer_for(user, request.country)
        return self.get_response(request)
