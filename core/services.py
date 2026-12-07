"""Audit trail and notifications, used by every other module."""
import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import AuditLog, Notification

log = logging.getLogger("zoovita")


def audit(user, action, obj=None, summary="", old=None, new=None, country=None):
    """Append one entry to the audit trail (FR-120)."""
    if country is None and obj is not None:
        country = getattr(obj, "country", None)
    return AuditLog.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        country=country, action=action,
        record_type=obj.__class__.__name__ if obj is not None else "",
        record_id=str(getattr(obj, "pk", "") or ""), summary=summary[:255],
        old_value=old, new_value=new)


def notify(users, text, url="", icon="bi-bell", email=True):
    """Notify users in the app and by email (FR-107)."""
    if users is None:
        return
    if not isinstance(users, (list, tuple, set)) and not hasattr(users, "__iter__"):
        users = [users]
    for user in {u for u in users if u is not None}:
        Notification.objects.create(user=user, text=text[:255], url=url, icon=icon)
        if email and user.email:
            try:
                send_mail("Zoovita: " + text[:80], text + ("\n\n" + url if url else ""),
                          settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=True)
            except Exception:  # pragma: no cover - mail must never break a flow
                log.exception("email failed")


def verify_audit_chain():
    """Recompute every hash; return (ok, first broken entry or None)."""
    prev = ""
    for entry in AuditLog.objects.order_by("id").iterator():
        if entry.prev_hash != prev or entry.compute_hash() != entry.hash:
            return False, entry
        prev = entry.hash
    return True, None
