"""Run the daily jobs of FR-121 for every active country.

Schedule it once a day (cron, Windows Task Scheduler or a platform scheduler):
    python manage.py run_daily_jobs
"""
from django.core.management.base import BaseCommand

from core.models import Country
from core.services import audit
from orders.services import run_daily_jobs


class Command(BaseCommand):
    help = "Expiry scan, unaccepted and unpaid order windows, completion and subscriptions."

    def add_arguments(self, parser):
        parser.add_argument("--country", help="Run for one country code only, such as EG.")

    def handle(self, *args, **opts):
        countries = Country.objects.filter(is_active=True)
        if opts.get("country"):
            countries = countries.filter(code=opts["country"].upper())
        for c in countries:
            out = run_daily_jobs(c)
            summary = ", ".join(f"{k}={v}" for k, v in out.items())
            audit(None, "jobs.run", c, summary, country=c)
            self.stdout.write(f"{c.code}: {summary}")
