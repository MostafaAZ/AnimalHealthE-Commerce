"""Views shared by the three applications: language, PWA files, private files."""
from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import redirect
from django.templatetags.static import static
from django.utils.http import url_has_allowed_host_and_scheme

from .i18n import COOKIE, LANGS

DEMO_PASSWORD = "Zoovita2026demo"


def safe_next(request, default="/"):
    nxt = request.POST.get("next") or request.GET.get("next") or ""
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return default


def set_language(request, code):
    if code not in LANGS:
        raise Http404
    request.session["lang"] = code
    if request.user.is_authenticated:
        request.user.language = code
        request.user.save(update_fields=["language"])
    response = redirect(safe_next(request, "/"))
    response.set_cookie(COOKIE, code, max_age=365 * 24 * 3600, samesite="Lax")
    return response


def private_file(fieldfile):
    """Serve an uploaded document to a user the caller has already authorized (FR-18)."""
    if not fieldfile:
        raise Http404
    try:
        return FileResponse(fieldfile.open("rb"), filename=fieldfile.name.rsplit("/", 1)[-1])
    except FileNotFoundError:
        raise Http404


def manifest(request, realm="buyer"):
    """Web app manifest: the buyer app and the seller app install separately."""
    import json

    if realm == "seller":
        data = {"name": "Zoovita Seller", "short_name": "Zoovita Seller", "start_url": "/seller/",
                "scope": "/seller/", "id": "/seller/",
                "icons": [{"src": static("zoovita/seller-icon-192.png"), "sizes": "192x192",
                           "type": "image/png"},
                          {"src": static("zoovita/seller-icon-512.png"), "sizes": "512x512",
                           "type": "image/png"}]}
    else:
        data = {"name": "Zoovita", "short_name": "Zoovita", "start_url": "/", "scope": "/",
                "id": "/",
                "icons": [{"src": static("zoovita/icon-192.png"), "sizes": "192x192",
                           "type": "image/png"},
                          {"src": static("zoovita/icon-512.png"), "sizes": "512x512",
                           "type": "image/png"},
                          {"src": static("zoovita/icon-512-maskable.png"), "sizes": "512x512",
                           "type": "image/png", "purpose": "maskable"}]}
    data.update({"display": "standalone", "background_color": "#FAF7F2",
                 "theme_color": "#0E4D45",
                 "description": "Animal-health marketplace for Egypt, Saudi Arabia, Kuwait and "
                                "the UAE"})
    return HttpResponse(json.dumps(data), content_type="application/manifest+json")


SW = """// Zoovita service worker: network first, offline page as fallback.
const CACHE = 'zoovita-v1';
const OFFLINE = '%(offline)s';
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll([OFFLINE, '%(css)s'])));
  self.skipWaiting();
});
self.addEventListener('activate', e => self.clients.claim());
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  if (e.request.mode === 'navigate') {
    e.respondWith(fetch(e.request).catch(() => caches.match(OFFLINE)));
  } else if (e.request.url.includes('/static/')) {
    e.respondWith(caches.match(e.request).then(r => r || fetch(e.request).then(resp => {
      const copy = resp.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return resp;
    })));
  }
});
"""


def service_worker(request, realm="buyer"):
    offline = "/seller/offline/" if realm == "seller" else "/offline/"
    body = SW % {"offline": offline, "css": static("zoovita/zoovita.css")}
    resp = HttpResponse(body, content_type="application/javascript")
    resp["Service-Worker-Allowed"] = "/seller/" if realm == "seller" else "/"
    return resp


def offline(request):
    return HttpResponse(
        "<!doctype html><meta name=viewport content='width=device-width'><title>Offline</title>"
        "<body style='font-family:system-ui;background:#FAF7F2;color:#1B2A28;display:flex;"
        "align-items:center;justify-content:center;height:100vh;text-align:center'>"
        "<div><h1 style='color:#0E4D45'>You are offline</h1><p>Zoovita needs a connection to "
        "show live stock and prices. Try again when you are back online.</p></div>")


# ------------------------------------------------------------ password reset

REALM_BASE = {"buyer": "", "seller": "/seller", "console": "/console"}


def forgot(request, realm="buyer"):
    """UC-04: reset a forgotten password and unlock the account with an emailed code."""
    from django import forms
    from django.contrib import messages
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError
    from django.core.mail import send_mail
    from django.shortcuts import render

    from .auth import check_code, issue_code
    from .middleware import ACCOUNT
    from .models import OneTimeCode, User
    from .services import audit

    base = REALM_BASE[realm]
    if request.GET.get("step") == "email":
        for k in ("reset_user", "reset_email"):
            request.session.pop(k, None)
    uid = request.session.get("reset_user")
    step = "code" if "reset_email" in request.session else "email"
    error, demo_code = None, None
    if request.method == "POST" and request.POST.get("email") is not None:
        email = request.POST.get("email", "").strip().lower()
        user = User.objects.filter(email__iexact=email, account_type=ACCOUNT[realm],
                                   is_active=True).first()
        if user:
            code = issue_code(user)
            send_mail("Reset your Zoovita password", f"Your code is {code}. It expires in 30 "
                      "minutes. If you did not ask for it, ignore this email.", None,
                      [user.email], fail_silently=True)
            request.session["reset_user"] = user.pk
        else:
            request.session["reset_user"] = None
        # The same answer whether or not the account exists.
        request.session["reset_email"] = email
        return redirect(f"{base}/forgot/")
    if request.method == "POST":
        user = User.objects.filter(pk=uid).first() if uid else None
        password = request.POST.get("password", "")
        try:
            if password != request.POST.get("password2", ""):
                raise ValidationError("The two passwords do not match.")
            validate_password(password, user)
            # The code is checked last, so a weak password does not use it up.
            if user is None or not check_code(user, request.POST.get("code"), minutes=30):
                raise ValidationError("The code is not correct or has expired.")
        except ValidationError as e:
            error = " ".join(e.messages)
        else:
            user.set_password(password)
            # Only a Super Administrator unlocks a staff account (FR-04).
            stays_locked = user.is_locked and user.account_type == User.STAFF
            if not stays_locked:
                user.is_locked = False
                user.failed_login_attempts = 0
            user.save()
            audit(user, "password.reset", user, "Password reset" if stays_locked else
                  "Password reset and account unlocked")
            for k in ("reset_user", "reset_email"):
                request.session.pop(k, None)
            if stays_locked:
                messages.warning(request, "Your password is changed. Your account stays locked "
                                 "until a Super Administrator unlocks it.")
            else:
                messages.success(request, "Your password is changed. Sign in with it now.")
            return redirect(f"{base}/login/")
    if settings.DEMO_MODE and uid:
        demo_code = OneTimeCode.objects.filter(user_id=uid, used=False).order_by("-id") \
            .values_list("code", flat=True).first()
    return render(request, "zv/forgot.html", {
        "step": step, "email": request.session.get("reset_email", ""), "error": error, "base": base,
        "realm": realm, "demo_code": demo_code})
