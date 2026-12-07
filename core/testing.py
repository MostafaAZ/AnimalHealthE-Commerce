"""Shared test fixtures: every test runs on the full demo marketplace."""
import shutil
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from core.models import OneTimeCode
from core.views import DEMO_PASSWORD

MEDIA = tempfile.mkdtemp(prefix="zoovita-test-media-")


@override_settings(MEDIA_ROOT=MEDIA, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class DemoTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def signed_in(self, realm, email, country="EG"):
        """A client signed in to one realm, through the one-time code where needed."""
        c = Client()
        c.cookies["zv_country"] = country
        base = {"buyer": "", "seller": "/seller", "console": "/console"}[realm]
        r = c.post(f"{base}/login/", {"username": email, "password": DEMO_PASSWORD})
        self.assertEqual(r.status_code, 302, r.content[:500])
        if realm != "buyer":
            code = OneTimeCode.objects.filter(user__email=email, used=False).latest("id").code
            r = c.post(f"{base}/login/code/", {"code": code})
            self.assertEqual(r.status_code, 302)
        return c
