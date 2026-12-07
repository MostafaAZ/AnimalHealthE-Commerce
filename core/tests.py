"""Access, realms, countries and the audit trail (FR-01 to FR-15, FR-120)."""
from django.core.exceptions import PermissionDenied
from django.test import Client

from core.models import AuditLog, User
from core.services import audit, verify_audit_chain
from core.testing import DemoTestCase
from core.views import DEMO_PASSWORD
from market.models import Listing


class RealmTests(DemoTestCase):
    def test_each_realm_keeps_its_own_session(self):
        c = self.signed_in("buyer", "clinic@zoovita.demo")
        self.assertEqual(c.get("/orders/").status_code, 200)
        # The buyer session does not open the seller centre or the console.
        self.assertRedirects(c.get("/seller/"), "/seller/login/?next=/seller/",
                             fetch_redirect_response=False)
        self.assertRedirects(c.get("/console/"), "/console/login/?next=/console/",
                             fetch_redirect_response=False)
        self.assertIn("zv_buyer", c.cookies)

    def test_buyer_account_cannot_sign_in_to_seller_centre(self):
        c = Client()
        r = c.post("/seller/login/", {"username": "clinic@zoovita.demo",
                                      "password": DEMO_PASSWORD})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "not a seller account")

    def test_seller_needs_the_one_time_code(self):
        c = Client()
        r = c.post("/seller/login/", {"username": "owner@deltaagrovet.demo",
                                      "password": DEMO_PASSWORD})
        self.assertRedirects(r, "/seller/login/code/", fetch_redirect_response=False)
        # Password alone does not open the seller centre.
        self.assertEqual(c.get("/seller/").status_code, 302)
        r = c.post("/seller/login/code/", {"code": "000000"})
        self.assertContains(r, "not correct")
        self.assertEqual(c.get("/seller/").status_code, 302)

    def test_account_locks_after_five_failures(self):
        c = Client()
        c.cookies["zv_country"] = "EG"
        for _ in range(5):
            c.post("/login/", {"username": "petowner@zoovita.demo", "password": "wrong"})
        self.assertTrue(User.objects.get(email="petowner@zoovita.demo").is_locked)
        r = c.post("/login/", {"username": "petowner@zoovita.demo", "password": DEMO_PASSWORD})
        self.assertContains(r, "locked")

    def test_seller_staff_roles(self):
        c = self.signed_in("seller", "warehouse@deltaagrovet.demo")
        self.assertEqual(c.get("/seller/stock/").status_code, 200)
        # Warehouse staff cannot change shop settings.
        self.assertEqual(c.get("/seller/shop/").status_code, 302)

    def test_all_seller_pages_open(self):
        c = self.signed_in("seller", "owner@deltaagrovet.demo")
        for url in ["/seller/", "/seller/orders/?tab=all", "/seller/listings/", "/seller/stock/",
                    "/seller/deals/", "/seller/messages/", "/seller/shop/", "/seller/shop/zones/",
                    "/seller/shop/team/", "/seller/shop/subscription/",
                    "/seller/shop/documents/", "/seller/reports/"]:
            self.assertEqual(c.get(url).status_code, 200, url)


class CountryTests(DemoTestCase):
    def test_buyer_sees_only_their_country(self):
        c = Client()
        c.cookies["zv_country"] = "EG"
        kw = Listing.objects.filter(shop__country__code="KW").first().product
        eg = Listing.objects.filter(shop__country__code="EG", product__rx_only=False).first()
        self.assertEqual(c.get(f"/p/{kw.pk}/").status_code, 404)
        self.assertEqual(c.get(f"/p/{eg.product.pk}/").status_code, 200)

    def test_new_visitor_chooses_a_country(self):
        r = Client().get("/")
        self.assertRedirects(r, "/choose-country/?next=/", fetch_redirect_response=False)

    def test_kuwaiti_dinar_has_three_decimals_and_no_vat(self):
        from core.models import Country

        kw = Country.objects.get(code="KW")
        self.assertEqual(str(kw.q(1.23456)), "1.235")
        self.assertEqual(kw.vat_in(10), 0)


class AuditTests(DemoTestCase):
    def test_trail_is_append_only_and_verifiable(self):
        entry = audit(None, "test.event", None, "hello")
        ok, broken = verify_audit_chain()
        self.assertTrue(ok)
        entry.summary = "changed"
        with self.assertRaises(PermissionDenied):
            entry.save()
        with self.assertRaises(PermissionDenied):
            entry.delete()
        # Tampering behind the application's back is detected.
        AuditLog.objects.filter(pk=entry.pk).update(summary="tampered")
        ok, broken = verify_audit_chain()
        self.assertFalse(ok)
        self.assertEqual(broken.pk, entry.pk)


class PrivateFileTests(DemoTestCase):
    def test_uploads_are_not_public(self):
        from market.models import BuyerDocument

        doc = BuyerDocument.objects.exclude(file="").first()
        c = Client()
        c.cookies["zv_country"] = "EG"
        self.assertEqual(c.get("/media/" + doc.file.name).status_code, 404)
        staff = self.signed_in("console", "compliance@zoovita.demo")
        self.assertEqual(staff.get(f"/console/buyers/docs/{doc.pk}/").status_code, 200)
        self.assertEqual(c.get(f"/console/buyers/docs/{doc.pk}/").status_code, 302)


class ArabicTests(DemoTestCase):
    def test_pages_render_right_to_left_in_arabic(self):
        c = Client()
        c.cookies["zv_country"] = "EG"
        c.get("/lang/ar/")
        r = c.get("/")
        self.assertContains(r, 'dir="rtl"')
        self.assertContains(r, "وفّر قبل انتهاء الصلاحية")
        seller = self.signed_in("seller", "owner@deltaagrovet.demo")
        seller.get("/seller/lang/ar/")
        self.assertContains(seller.get("/seller/"), "لوحة المتابعة")

    def test_figures_and_names_keep_their_place(self):
        from core.i18n import lookup

        self.assertEqual(lookup("Page 2 of 5"), "صفحة 2 من 5")
        self.assertIn("⁨N73565⁩", lookup("Lot N73565 · 19 units"))


class PasswordResetTests(DemoTestCase):
    """UC-04: reset a forgotten password; it also unlocks a locked account."""

    def test_reset_unlocks_and_changes_password(self):
        from django.core import mail

        user = User.objects.get(email="petowner@zoovita.demo")
        user.is_locked, user.failed_login_attempts = True, 5
        user.save()
        c = Client()
        c.cookies["zv_country"] = "EG"
        r = c.post("/forgot/", {"email": "PetOwner@zoovita.demo"}, follow=True)
        self.assertContains(r, "6-digit code")
        self.assertEqual(len(mail.outbox), 1)
        code = r.content.decode().split('data-demo-code="')[1][:6]
        r = c.post("/forgot/", {"code": code, "password": "x", "password2": "x"})
        self.assertContains(r, "too short")
        # A failed attempt does not use up the code.
        r = c.post("/forgot/", {"code": code, "password": "Fresh-pass-77",
                                "password2": "Fresh-pass-77"})
        self.assertRedirects(r, "/login/", fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertFalse(user.is_locked)
        self.assertTrue(user.check_password("Fresh-pass-77"))
        self.assertTrue(AuditLog.objects.filter(action="password.reset").exists())

    def test_unknown_email_gets_the_same_answer(self):
        from django.core import mail

        c = Client()
        r = c.post("/seller/forgot/", {"email": "nobody@example.com"}, follow=True)
        self.assertContains(r, "6-digit code")
        self.assertNotContains(r, "data-demo-code")
        self.assertEqual(len(mail.outbox), 0)
        # A buyer account cannot reset through the seller centre.
        r = c.post("/seller/forgot/?step=email", {"email": "clinic@zoovita.demo"}, follow=True)
        self.assertEqual(len(mail.outbox), 0)

    def test_code_is_voided_after_five_wrong_tries(self):
        from core.auth import check_code, issue_code

        user = User.objects.get(email="admin@zoovita.demo")
        code = issue_code(user)
        for _ in range(5):
            self.assertFalse(check_code(user, "000000" if code != "000000" else "111111"))
        self.assertFalse(check_code(user, code))

    def test_staff_reset_keeps_the_lock(self):
        staff = User.objects.get(email="support@zoovita.demo")
        staff.is_locked = True
        staff.save()
        c = Client()
        r = c.post("/console/forgot/", {"email": staff.email}, follow=True)
        code = r.content.decode().split('data-demo-code="')[1][:6]
        r = c.post("/console/forgot/", {"code": code, "password": "Fresh-pass-77",
                                        "password2": "Fresh-pass-77"}, follow=True)
        self.assertContains(r, "stays locked")
        staff.refresh_from_db()
        self.assertTrue(staff.is_locked)
        self.assertTrue(staff.check_password("Fresh-pass-77"))
