"""The order lifecycle, stock and deals (FR-42 to FR-104)."""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils import timezone

from core.models import BusinessRule
from core.testing import DemoTestCase
from market import services as msv
from market.models import Batch, Buyer, Deal, Listing, Shop, ShopMember
from orders import services as osv
from orders.models import CartLine, Order, Status

PDF = b"%PDF-1.4\n%demo\n"


class OrderFlowTests(DemoTestCase):
    def setUp(self):
        self.clinic = Buyer.objects.get(user__email="clinic@zoovita.demo")
        self.delta = Shop.objects.get(slug="delta-agro-vet-eg")
        self.owner = ShopMember.objects.filter(shop=self.delta).first().user
        CartLine.objects.filter(buyer=self.clinic).delete()
        Shop.objects.filter(pk=self.delta.pk).update(min_order_value=0)

    def listing(self, **kw):
        listings = msv.annotate(msv.live_listings(self.clinic.country).filter(shop=self.delta,
                                                                              **kw),
                                self.clinic.country)
        return next(l for l in listings if l.available >= 5 and
                    osv.eligibility(self.clinic, l.product)[0] == "ok")

    def place(self, method="bank"):
        addr = self.clinic.default_address()
        groups = osv.cart_groups(self.clinic, addr.area)
        return osv.place_orders(self.clinic, addr, {g["shop"].pk: method for g in groups},
                                self.clinic.user, expiry_ack=True, cold_chain_ack=True)[0]

    def test_bank_transfer_order_end_to_end(self):
        l = self.listing()
        on_hand = sum(b.qty_on_hand for b in l.batches.all())
        osv.add_to_cart(self.clinic, l, 2)
        o = self.place("bank")
        self.assertEqual(o.status, Status.PLACED)
        self.assertEqual(sum(r.qty for line in o.lines.all() for r in line.reservations.all()), 2)
        osv.accept(o, self.owner)
        o.refresh_from_db()
        self.assertEqual(o.status, Status.AWAITING_PAYMENT)
        osv.submit_receipt(o, ContentFile(PDF, name="r.pdf"), "TRX-1", self.clinic.user)
        osv.confirm_payment(o, self.owner)
        o.refresh_from_db()
        self.assertEqual(o.status, Status.PAID)
        self.assertTrue(hasattr(o, "invoice"))
        osv.dispatch(o, self.owner, "Bosta", "BX-1", cold_chain_packed=True, lots_confirmed=True)
        osv.mark_delivered(o, self.clinic.user, by_buyer=True)
        o.refresh_from_db()
        self.assertEqual(o.status, Status.DELIVERED)
        l.refresh_from_db()
        self.assertEqual(sum(b.qty_on_hand for b in l.batches.all()), on_hand - 2)
        # Completion is automatic after the configured days.
        Order.objects.filter(pk=o.pk).update(delivered_at=timezone.now() - timedelta(days=10))
        osv.expire_windows(o.country)
        o.refresh_from_db()
        self.assertEqual(o.status, Status.COMPLETED)

    def test_reservation_follows_fefo_and_never_oversells(self):
        l = self.listing()
        avail = msv.listing_available(l)
        with self.assertRaises(ValidationError):
            osv.add_to_cart(self.clinic, l, avail + 1)
        osv.add_to_cart(self.clinic, l, 1)
        o = self.place()
        res = o.lines.first().reservations.first()
        sellable = Batch.objects.filter(listing=l, status__in=["active", "near_expiry"],
                                        expiry_date__gte=msv.sellable_cutoff(o.country))
        free = [b for b in sellable.order_by("expiry_date")
                if b.qty_on_hand - (b.qty_reserved - 1 if b.pk == res.batch_id else b.qty_reserved)
                - msv._deal_left(b) > 0]
        self.assertEqual(res.batch_id, free[0].pk)

    def test_unaccepted_order_expires_and_releases_stock(self):
        l = self.listing()
        before = msv.listing_available(l)
        osv.add_to_cart(self.clinic, l, 3)
        o = self.place("cod")
        self.assertEqual(msv.listing_available(l), before - 3)
        Order.objects.filter(pk=o.pk).update(accept_by=timezone.now() - timedelta(minutes=1))
        osv.expire_windows(o.country)
        o.refresh_from_db()
        self.assertEqual(o.status, Status.EXPIRED)
        self.assertEqual(msv.listing_available(l), before)

    def test_seller_cancel_after_payment_issues_credit_note(self):
        osv.add_to_cart(self.clinic, self.listing(), 1)
        o = self.place("bank")
        osv.accept(o, self.owner)
        osv.submit_receipt(o, ContentFile(PDF, name="r.pdf"), "TRX-2", self.clinic.user)
        osv.confirm_payment(o, self.owner)
        osv.cancel(o, self.owner, "Out of cold boxes", by="seller")
        o.refresh_from_db()
        self.assertEqual(o.status, Status.CANCELLED)
        self.assertEqual(o.invoice.credited, o.invoice.total)

    def test_cod_limit(self):
        l = self.listing()
        osv.add_to_cart(self.clinic, l, 1)
        group = osv.cart_groups(self.clinic, self.clinic.default_address().area)[0]
        self.assertIn("cod", group["methods"])
        BusinessRule.objects.filter(country=self.clinic.country, key="cod_max_value") \
            .update(value=l.price / 2)
        group = osv.cart_groups(self.clinic, self.clinic.default_address().area)[0]
        self.assertNotIn("cod", group["methods"])

    def test_buyer_cannot_cancel_after_acceptance(self):
        osv.add_to_cart(self.clinic, self.listing(), 1)
        o = self.place("cod")
        osv.accept(o, self.owner)
        with self.assertRaises(ValidationError):
            osv.cancel(o, self.clinic.user, "Changed my mind")


class EligibilityTests(DemoTestCase):
    def test_rx_and_business_only_rules(self):
        clinic = Buyer.objects.get(user__email="clinic@zoovita.demo")
        pet = Buyer.objects.get(user__email="petowner@zoovita.demo")
        rx = Listing.objects.filter(shop__country=clinic.country, product__rx_only=True,
                                    product__business_only=False).first().product
        biz = Listing.objects.filter(shop__country=clinic.country,
                                     product__business_only=True).first().product
        self.assertEqual(osv.eligibility(clinic, rx)[0], "ok")
        self.assertEqual(osv.eligibility(pet, rx)[0], "rx")
        self.assertEqual(osv.eligibility(pet, biz)[0], "blocked")
        self.assertEqual(osv.eligibility(None, rx)[0], "blocked")

    def test_cannot_buy_from_another_country(self):
        clinic = Buyer.objects.get(user__email="clinic@zoovita.demo")
        kw = Listing.objects.filter(shop__country__code="KW").first()
        with self.assertRaises(ValidationError):
            osv.add_to_cart(clinic, kw, 1)


class DealTests(DemoTestCase):
    def setUp(self):
        self.shop = Shop.objects.get(slug="delta-agro-vet-eg")
        self.owner = ShopMember.objects.filter(shop=self.shop).first().user
        self.batch = next(b for b in Batch.objects.filter(listing__shop=self.shop,
                                                          status="near_expiry")
                          if not b.deals.filter(status="active").exists() and b.free_qty > 2)

    def test_deal_price_cap(self):
        cap = msv.max_deal_price(self.batch)
        with self.assertRaises(ValidationError):
            msv.post_deal(self.batch, 1, cap + Decimal("1"), self.owner)
        deal = msv.post_deal(self.batch, 2, cap, self.owner)
        self.assertEqual(deal.status, "active")

    def test_deal_units_are_held_back_from_regular_stock(self):
        l = self.batch.listing
        before = msv.listing_available(l)
        deal = msv.post_deal(self.batch, 2, msv.max_deal_price(self.batch), self.owner)
        self.assertEqual(msv.listing_available(l), before - 2)
        self.assertEqual(msv.deal_available(deal), 2)

    def test_only_near_expiry_batches(self):
        fresh = Batch.objects.filter(listing__shop=self.shop, status="active").first()
        with self.assertRaises(ValidationError):
            msv.post_deal(fresh, 1, Decimal("1"), self.owner)

    def test_expiry_scan_ends_deals_below_minimum_shelf_life(self):
        deal = msv.post_deal(self.batch, 1, msv.max_deal_price(self.batch), self.owner)
        Batch.objects.filter(pk=self.batch.pk).update(
            expiry_date=timezone.localdate() + timedelta(days=5))
        msv.expiry_scan(self.shop.country)
        deal.refresh_from_db()
        self.assertNotEqual(deal.status, "active")
