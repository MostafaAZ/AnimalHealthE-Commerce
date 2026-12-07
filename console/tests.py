"""Platform console decisions (UC-08, UC-10, UC-12, UC-15, UC-45, UC-51 to UC-55)."""
from decimal import Decimal

from django.core.exceptions import ValidationError

from core.models import BusinessRule, Country, User
from core.rules import rule
from core.testing import DemoTestCase
from market.models import Buyer, CatalogueProduct, Listing, Shop, Subscription
from orders.models import Dispute, Status
from orders import services as osv

from . import services as csv


class ConsoleTests(DemoTestCase):
    def test_compliance_verifies_a_buyer(self):
        farm = Buyer.objects.get(user__email="farm@zoovita.demo")
        officer = User.objects.get(email="compliance@zoovita.demo")
        c = self.signed_in("console", officer.email)
        # A pending document blocks verification.
        r = c.post(f"/console/buyers/{farm.pk}/", {"action": "decide", "decision": "verified",
                                                   "business_only_permission": "on"},
                   follow=True)
        farm.refresh_from_db()
        if farm.documents.exclude(review_status="approved").exists():
            self.assertNotEqual(farm.status, "verified")
            for d in farm.documents.all():
                c.post(f"/console/buyers/{farm.pk}/", {"action": "doc_ok", "doc": d.pk})
            c.post(f"/console/buyers/{farm.pk}/", {"action": "decide", "decision": "verified",
                                                   "business_only_permission": "on"})
            farm.refresh_from_db()
        self.assertEqual(farm.status, "verified")
        self.assertTrue(farm.business_only_permission)
        self.assertTrue(farm.user.notifications.exists())

    def test_rejection_needs_a_reason(self):
        farm = Buyer.objects.get(user__email="farm@zoovita.demo")
        officer = User.objects.get(email="compliance@zoovita.demo")
        with self.assertRaises(ValidationError):
            csv.decide_buyer(farm, officer, "rejected", "")

    def test_shop_application_then_subscription_makes_it_live(self):
        shop = Shop.objects.get(status="applied")
        officer = User.objects.get(email="compliance@zoovita.demo")
        finance = User.objects.get(email="finance@zoovita.demo")
        with self.assertRaises(ValidationError):  # documents still pending
            csv.decide_shop(shop, officer, "approved")
        for d in shop.documents.all():
            csv.review_shop_document(d, officer, True)
        csv.decide_shop(shop, officer, "approved")
        self.assertFalse(Shop.objects.get(pk=shop.pk).is_live)
        sub = shop.subscriptions.get(status="submitted")
        csv.confirm_subscription(sub, finance)
        self.assertTrue(Shop.objects.get(pk=shop.pk).is_live)
        sub.refresh_from_db()
        self.assertGreater(sub.end, sub.start)

    def test_suspending_a_shop_hides_it(self):
        shop = Shop.objects.get(slug="delta-agro-vet-eg")
        csv.decide_shop(shop, User.objects.get(email="admin@zoovita.demo"), "suspended",
                        "Licence under investigation")
        from market.services import live_listings

        self.assertFalse(live_listings(shop.country).filter(shop=shop).exists())

    def test_withdrawn_product_disappears(self):
        from market.services import live_listings

        listing = Listing.objects.filter(shop__country__code="EG", is_active=True).first()
        csv.withdraw_product(listing.product, User.objects.get(email="admin@zoovita.demo"),
                             "Registration cancelled")
        self.assertFalse(live_listings(listing.shop.country).filter(pk=listing.pk).exists())

    def test_catalogue_request(self):
        p = CatalogueProduct.objects.get(status="pending")
        csv.decide_product(p, User.objects.get(email="compliance@zoovita.demo"), True)
        self.assertEqual(CatalogueProduct.objects.get(pk=p.pk).status, "active")

    def test_dispute_refund_issues_credit_note(self):
        d = Dispute.objects.get(status="open")
        agent = User.objects.get(email="support@zoovita.demo")
        c = self.signed_in("console", agent.email)
        c.post(f"/console/orders/{d.order.reference}/", {
            "action": "close_dispute", "outcome": "refund", "note": "Seller agreed to refund",
            "warn": "on"})
        d.refresh_from_db()
        self.assertEqual(d.status, "closed")
        self.assertEqual(d.order.status, Status.COMPLETED)
        self.assertEqual(d.order.invoice.credited, d.order.invoice.total)
        self.assertEqual(d.order.shop.warnings, 1)

    def test_country_manager_is_limited_to_their_country(self):
        c = self.signed_in("console", "manager.eg@zoovita.demo")
        kw_buyer = Buyer.objects.get(user__email="kw.petowner@zoovita.demo")
        eg_buyer = Buyer.objects.get(user__email="clinic@zoovita.demo")
        self.assertEqual(c.get(f"/console/buyers/{kw_buyer.pk}/").status_code, 404)
        self.assertEqual(c.get(f"/console/buyers/{eg_buyer.pk}/").status_code, 200)
        # Rules for another country cannot be changed.
        r = c.post("/console/rules/", {"country": "KW", "key": "accept_hours", "value": "1"})
        self.assertEqual(r.status_code, 404)

    def test_rule_change_takes_effect_and_waits_for_approval(self):
        eg = Country.objects.get(code="EG")
        manager = User.objects.get(email="manager.eg@zoovita.demo")
        admin = User.objects.get(email="admin@zoovita.demo")
        r = csv.set_rule(eg, "accept_hours", "12", manager)
        self.assertEqual(rule(eg, "accept_hours"), Decimal(12))
        self.assertIsNone(r.approved_by)
        with self.assertRaises(ValidationError):
            csv.approve_rule(r, manager)
        csv.approve_rule(r, admin)
        self.assertEqual(BusinessRule.objects.get(pk=r.pk).approved_by, admin)
        with self.assertRaises(ValidationError):
            csv.set_rule(eg, "max_deal_ratio", "150", admin)

    def test_support_cannot_open_business_rules(self):
        c = self.signed_in("console", "support@zoovita.demo")
        self.assertRedirects(c.get("/console/rules/"), "/console/", fetch_redirect_response=False)

    def test_daily_jobs_button(self):
        c = self.signed_in("console", "admin@zoovita.demo")
        r = c.post("/console/jobs/", follow=True)
        self.assertContains(r, "Daily jobs ran")
