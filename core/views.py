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
