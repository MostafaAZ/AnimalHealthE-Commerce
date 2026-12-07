"""Load demo data for the four countries: staff, shops, catalogue, stock,
deals, buyers and orders in every status."""
import random
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from core.models import Area, Category, Country, Species, StaffRole, User
from core.rules import ensure_rules
from core.views import DEMO_PASSWORD
from market.models import (Address, Buyer, BuyerDocument, CatalogueProduct, DeliveryZone, Listing,
                           SavedItem, Shop, ShopDocument, ShopMember, Subscription,
                           SubscriptionPlan)
from market.services import expiry_scan, post_deal, record_batch

COUNTRIES = [
    # code, name, name_ar, flag, currency, decimals, vat, tz, dial, lat, lng, zoom, regulator, tax label, price factor
    ("EG", "Egypt", "مصر", "🇪🇬", "EGP", 2, 14, "Africa/Cairo", "+20", 30.3, 31.2, 7,
     "Egyptian Drug Authority", "Tax registration", Decimal("1")),
    ("SA", "Saudi Arabia", "السعودية", "🇸🇦", "SAR", 2, 15, "Asia/Riyadh", "+966", 24.5, 45.0, 5,
     "Saudi Food and Drug Authority", "VAT number", Decimal("0.078")),
    ("KW", "Kuwait", "الكويت", "🇰🇼", "KWD", 3, 0, "Asia/Kuwait", "+965", 29.25, 47.9, 9,
     "Public Authority for Agriculture Affairs and Fish Resources", "Tax registration",
     Decimal("0.0064")),
    ("AE", "United Arab Emirates", "الإمارات", "🇦🇪", "AED", 2, 5, "Asia/Dubai", "+971", 24.8, 55.0,
     7, "Ministry of Climate Change and Environment", "TRN", Decimal("0.076")),
]

AREAS = {
    "EG": [("Cairo", "القاهرة", 30.0444, 31.2357), ("Giza", "الجيزة", 30.0131, 31.2089),
           ("Alexandria", "الإسكندرية", 31.2001, 29.9187), ("Mansoura", "المنصورة", 31.0409, 31.3785),
           ("Ismailia", "الإسماعيلية", 30.5965, 32.2715)],
    "SA": [("Riyadh", "الرياض", 24.7136, 46.6753), ("Jeddah", "جدة", 21.4858, 39.1925),
           ("Dammam", "الدمام", 26.4207, 50.0888), ("Buraidah", "بريدة", 26.3592, 43.9818)],
    "KW": [("Kuwait City", "مدينة الكويت", 29.3759, 47.9774), ("Hawalli", "حولي", 29.3328, 48.0286),
           ("Al Ahmadi", "الأحمدي", 29.0769, 48.0838), ("Al Jahra", "الجهراء", 29.3375, 47.6581)],
    "AE": [("Dubai", "دبي", 25.2048, 55.2708), ("Abu Dhabi", "أبوظبي", 24.4539, 54.3773),
           ("Sharjah", "الشارقة", 25.3463, 55.4209), ("Al Ain", "العين", 24.2075, 55.7447)],
}

CATEGORIES = [
    ("vaccines", "Vaccines", "اللقاحات", "bi-shield-plus", "blush"),
    ("antibiotics", "Antibiotics", "المضادات الحيوية", "bi-capsule", "sky"),
    ("antiparasitics", "Antiparasitics", "مضادات الطفيليات", "bi-bug", "mint"),
    ("vitamins", "Vitamins", "الفيتامينات", "bi-droplet-half", "sand"),
    ("supplements", "Supplements", "المكملات", "bi-heart-pulse", "mint"),
    ("feed", "Feed and nutrition", "الأعلاف والتغذية", "bi-basket", "sand"),
    ("disinfectants", "Disinfectants", "المطهرات", "bi-stars", "sky"),
    ("pet-care", "Pet care", "رعاية الحيوانات الأليفة", "bi-heart", "blush"),
    ("water-care", "Aquaculture", "الاستزراع المائي", "bi-water", "sky"),
    ("equipment", "Equipment", "المعدات", "bi-tools", "sand"),
]

SPECIES = [("poultry", "Poultry", "الدواجن", "🐔"), ("cattle", "Cattle", "الأبقار", "🐄"),
           ("sheep", "Sheep and goats", "الأغنام والماعز", "🐑"), ("camel", "Camels", "الإبل", "🐪"),
           ("horse", "Horses", "الخيول", "🐎"), ("dog", "Dogs", "الكلاب", "🐕"),
           ("cat", "Cats", "القطط", "🐈"), ("fish", "Fish", "الأسماك", "🐟")]

# name, arabic, brand, ingredients, form, strength, pack, category, species, rx, biz, storage, maker, EGP price
PRODUCTS = [
    ("Newcastle Disease Vaccine (La Sota)", "لقاح النيوكاسل (لاسوتا)", "VaxiPoult", "Live Newcastle disease virus, La Sota strain", "Lyophilized vial", "", "1,000 doses", "vaccines", ["poultry"], False, True, "cold", "MEVAC", 480),
    ("Gumboro (IBD) Vaccine", "لقاح الجمبورو", "VaxiPoult", "Live infectious bursal disease virus", "Lyophilized vial", "", "1,000 doses", "vaccines", ["poultry"], False, True, "cold", "MEVAC", 520),
    ("Foot-and-Mouth Disease Vaccine", "لقاح الحمى القلاعية", "Aftovax", "Inactivated FMD virus, serotypes O, A, SAT2", "Injectable emulsion", "", "25 doses", "vaccines", ["cattle", "sheep", "camel"], True, True, "cold", "VSVRI", 900),
    ("Enrofloxacin 10% Oral Solution", "إنروفلوكساسين ١٠٪ محلول فموي", "Enroxil", "Enrofloxacin", "Oral solution", "100 mg/ml", "1 L", "antibiotics", ["poultry"], True, False, "ambient", "Pharma Swede", 650),
    ("Oxytetracycline 20% LA Injection", "أوكسي تتراسيكلين ٢٠٪ حقن طويل المفعول", "Oxyvet LA", "Oxytetracycline dihydrate", "Injectable solution", "200 mg/ml", "100 ml", "antibiotics", ["cattle", "sheep", "camel"], True, False, "ambient", "Adwia", 210),
    ("Amoxicillin + Clavulanic Acid Tablets", "أموكسيسيلين مع حمض الكلافولانيك أقراص", "Clavupet", "Amoxicillin, clavulanic acid", "Tablet", "250 mg", "10 tablets", "antibiotics", ["dog", "cat"], True, False, "cool", "Zoetis", 340),
    ("Ivermectin 1% Injection", "إيفرمكتين ١٪ حقن", "Ivomec", "Ivermectin", "Injectable solution", "10 mg/ml", "50 ml", "antiparasitics", ["cattle", "sheep", "camel"], False, False, "ambient", "Boehringer Ingelheim", 260),
    ("Albendazole 10% Oral Suspension", "ألبندازول ١٠٪ معلق فموي", "Albenzol", "Albendazole", "Oral suspension", "100 mg/ml", "1 L", "antiparasitics", ["cattle", "sheep"], False, False, "ambient", "Pharma Swede", 330),
    ("Fipronil Spot-on for Dogs 10-20 kg", "فيبرونيل نقاط للكلاب ١٠-٢٠ كجم", "Frontguard", "Fipronil", "Spot-on pipette", "134 mg", "3 pipettes", "antiparasitics", ["dog"], False, False, "ambient", "Virbac", 390),
    ("Praziquantel + Pyrantel Dewormer", "برازيكوانتيل مع بيرانتيل طارد للديدان", "Drontapet", "Praziquantel, pyrantel embonate", "Tablet", "50 mg / 144 mg", "10 tablets", "antiparasitics", ["dog", "cat"], False, False, "ambient", "Bayer", 280),
    ("AD3E Vitamin Injection", "فيتامين أ د٣ هـ حقن", "Vitavet AD3E", "Vitamins A, D3, E", "Injectable solution", "", "100 ml", "vitamins", ["cattle", "sheep", "horse", "camel"], False, False, "cool", "Adwia", 150),
    ("Multivitamin Water-Soluble Powder", "مسحوق فيتامينات متعددة ذائب في الماء", "Polyvit", "Vitamins A, D3, E, K3, B complex", "Water-soluble powder", "", "1 kg", "vitamins", ["poultry"], False, False, "ambient", "Pharma Swede", 420),
    ("Broiler Premix", "بريمكس التسمين", "GrowMax", "Vitamins, trace minerals, amino acids", "Premix powder", "0.5%", "25 kg", "feed", ["poultry"], False, False, "ambient", "Sinai Feed Co.", 1900),
    ("Calcium and Phosphorus Drench", "محلول الكالسيوم والفوسفور", "CalPhos", "Calcium, phosphorus, magnesium", "Oral drench", "", "1 L", "supplements", ["cattle", "sheep"], False, False, "ambient", "Adwia", 240),
    ("Horse Electrolyte Paste", "معجون الأملاح للخيول", "EquiLyte", "Sodium, potassium, chloride, glucose", "Oral paste", "", "60 g", "supplements", ["horse", "camel"], False, False, "ambient", "Equistro", 190),
    ("Virkon S Disinfectant", "مطهر فيركون إس", "Virkon S", "Potassium peroxymonosulfate", "Powder", "", "1 kg", "disinfectants", ["poultry", "cattle", "sheep"], False, False, "ambient", "LANXESS", 760),
    ("Adult Cat Dry Food, Chicken", "طعام جاف للقطط البالغة بالدجاج", "PurrFeast", "Chicken, rice, taurine", "Dry food", "", "2 kg", "pet-care", ["cat"], False, False, "ambient", "Royal Pet", 520),
    ("Puppy Dry Food, Lamb and Rice", "طعام جاف للجراء باللحم والأرز", "PawStart", "Lamb, rice, DHA", "Dry food", "", "3 kg", "pet-care", ["dog"], False, False, "ambient", "Royal Pet", 690),
    ("Meloxicam 2% Injection", "ميلوكسيكام ٢٪ حقن", "Melovem", "Meloxicam", "Injectable solution", "20 mg/ml", "50 ml", "antibiotics", ["cattle", "horse", "dog"], True, False, "ambient", "Dopharma", 310),
    ("Aquarium Water Conditioner", "مُحسِّن مياه الأحواض", "AquaSafe", "Sodium thiosulfate, aloe vera", "Liquid", "", "500 ml", "water-care", ["fish"], False, False, "ambient", "Tetra", 160),
    ("Automatic Poultry Drinker", "مشرب أوتوماتيكي للدواجن", "FarmFlow", "Plastic, valve set", "Equipment", "", "10 L", "equipment", ["poultry"], False, False, "ambient", "FarmFlow", 230),
    ("Lumpy Skin Disease Vaccine", "لقاح الجلد العقدي", "LSD-Vax", "Live attenuated Neethling strain", "Lyophilized vial", "", "50 doses", "vaccines", ["cattle"], True, True, "cold", "MEVAC", 750),
]

SHOPS = {
    "EG": [
        ("Delta Agro Vet", "Delta Agro Vet S.A.E.", "Mansoura", "#0E4D45", "Vaccines, antibiotics and farm supplies for the Delta", True, ["Mansoura", "Cairo", "Giza", "Ismailia"]),
        ("Cairo Pet Pharmacy", "Cairo Pet Pharmacy LLC", "Cairo", "#C2412D", "Everything for dogs and cats, delivered same day", False, ["Cairo", "Giza"]),
        ("Giza Livestock Care", "Giza Livestock Care Co.", "Giza", "#7A5230", "Antiparasitics and vitamins for cattle, sheep and camels", True, ["Giza", "Cairo", "Alexandria"]),
        ("Sinai Feed Co.", "Sinai Feed Company", "Ismailia", "#2B6CB0", "Premixes and poultry equipment from the factory", False, ["Ismailia", "Cairo", "Mansoura", "Alexandria"]),
    ],
    "SA": [
        ("Riyadh Vet Supply", "Riyadh Veterinary Supply Co.", "Riyadh", "#0E4D45", "Full range of veterinary medicines for the Kingdom", True, ["Riyadh", "Buraidah", "Dammam"]),
        ("Al-Qassim Livestock Care", "Al-Qassim Livestock Care Est.", "Buraidah", "#7A5230", "Camel and sheep health specialists", False, ["Buraidah", "Riyadh"]),
        ("Jeddah Pet Pharmacy", "Jeddah Pet Pharmacy Est.", "Jeddah", "#C2412D", "Pet medicines and food for the western region", False, ["Jeddah"]),
    ],
    "KW": [
        ("Gulf Vet Pharmacy", "Gulf Veterinary Pharmacy W.L.L.", "Hawalli", "#0E4D45", "Kuwait's veterinary pharmacy since 2004", True, ["Hawalli", "Kuwait City", "Al Ahmadi", "Al Jahra"]),
        ("Kuwait Pet Care", "Kuwait Pet Care Co. W.L.L.", "Kuwait City", "#C2412D", "Pet food, care and dewormers", False, ["Kuwait City", "Hawalli"]),
    ],
    "AE": [
        ("Emirates Vet Supplies", "Emirates Veterinary Supplies LLC", "Dubai", "#0E4D45", "Licensed distributor across the Emirates", True, ["Dubai", "Sharjah", "Abu Dhabi", "Al Ain"]),
        ("Dubai Pet Pharmacy", "Dubai Pet Pharmacy LLC", "Dubai", "#C2412D", "Pet pharmacy with 6-hour delivery in Dubai", False, ["Dubai", "Sharjah"]),
        ("Al Ain Livestock Care", "Al Ain Livestock Care LLC", "Al Ain", "#7A5230", "Camel, horse and sheep health", True, ["Al Ain", "Abu Dhabi"]),
    ],
}

SHOP_FOCUS = {
    "Delta Agro Vet": ["vaccines", "antibiotics", "vitamins", "disinfectants", "antiparasitics", "supplements"],
    "Cairo Pet Pharmacy": ["pet-care", "antiparasitics", "antibiotics", "water-care"],
    "Giza Livestock Care": ["antiparasitics", "vitamins", "supplements", "antibiotics", "vaccines"],
    "Sinai Feed Co.": ["feed", "equipment", "vitamins", "disinfectants"],
    "Riyadh Vet Supply": ["vaccines", "antibiotics", "antiparasitics", "vitamins", "disinfectants", "supplements"],
    "Al-Qassim Livestock Care": ["antiparasitics", "supplements", "vitamins"],
    "Jeddah Pet Pharmacy": ["pet-care", "antiparasitics", "water-care", "antibiotics"],
    "Gulf Vet Pharmacy": ["vaccines", "antibiotics", "antiparasitics", "vitamins", "pet-care", "supplements"],
    "Kuwait Pet Care": ["pet-care", "antiparasitics", "water-care"],
    "Emirates Vet Supplies": ["vaccines", "antibiotics", "antiparasitics", "vitamins", "disinfectants", "feed"],
    "Dubai Pet Pharmacy": ["pet-care", "antiparasitics", "antibiotics", "water-care"],
    "Al Ain Livestock Care": ["antiparasitics", "supplements", "vitamins", "vaccines"],
}

PLANS = [("Starter", Decimal("1500"), 30, 5, 2), ("Growth", Decimal("4000"), 200, 30, 6),
         ("Pro", Decimal("9000"), 1000, 200, 20)]

PDF = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]"
       b"/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]>>endobj\n"
       b"trailer<</Root 1 0 R>>\n%%EOF")


def nice(value, decimals):
    """Round converted prices to tidy shelf prices."""
    if decimals == 3:
        return (value).quantize(Decimal("0.250")) if value > 2 else value.quantize(Decimal("0.050"))
    if value > 100:
        return Decimal(round(value / 5) * 5)
    return Decimal(round(value)) if value > 10 else value.quantize(Decimal("0.5"))


class Command(BaseCommand):
    help = "Load Zoovita demo data (four countries, shops, stock, deals, buyers, orders)."

    def add_arguments(self, parser):
        parser.add_argument("--flush", action="store_true", help="Delete existing data first.")

    def handle(self, *args, **opts):
        if Country.objects.exists() and not opts["flush"]:
            self.stdout.write("Demo data already loaded (use --flush to reload).")
            return
        if opts["flush"]:
            from django.core.management import call_command

            call_command("flush", interactive=False, verbosity=0)
        settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
        random.seed(7)
        with transaction.atomic():
            self.reference()
            self.staff()
            for c in Country.objects.all():
                self.country_data(c)
        for c in Country.objects.all():
            expiry_scan(c)
        with transaction.atomic():
            self.orders()
        if opts.get("verbosity", 1):
            self.stdout.write(self.style.SUCCESS(
                f"Demo data loaded. Password for every account: {DEMO_PASSWORD}"))

    # ------------------------------------------------------------ reference
    def reference(self):
        for (code, name, ar, flag, cur, dec, vat, tz, dial, lat, lng, zoom, reg, tax, _f) in COUNTRIES:
            c = Country.objects.create(code=code, name=name, name_ar=ar, flag=flag, currency=cur,
                                       decimals=dec, vat_rate=vat, time_zone=tz, dial_code=dial,
                                       lat=lat, lng=lng, zoom=zoom, regulator=reg, tax_label=tax,
                                       platform_bank="Zoovita Marketplace Ltd · National Bank",
                                       platform_iban=f"{code}00ZOOV0000000000{random.randint(1000, 9999)}")
            ensure_rules(c)
            for n, a, la, ln in AREAS[code]:
                Area.objects.create(country=c, name=n, name_ar=a, lat=la, lng=ln)
            for i, (pn, fee, lim, deals, team) in enumerate(PLANS):
                factor = [x for x in COUNTRIES if x[0] == code][0][-1]
                SubscriptionPlan.objects.create(country=c, name=pn, fee=nice(fee * factor, dec),
                                                listing_limit=lim, deal_limit=deals, team_limit=team)
        for i, (slug, n, a, icon, tint) in enumerate(CATEGORIES):
            Category.objects.create(slug=slug, name=n, name_ar=a, icon=icon, tint=tint, position=i)
        for i, (slug, n, a, e) in enumerate(SPECIES):
            Species.objects.create(slug=slug, name=n, name_ar=a, emoji=e, position=i)

    def user(self, email, first, last, kind, **extra):
        return User.objects.create_user(email, DEMO_PASSWORD, first_name=first, last_name=last,
                                        account_type=kind, **extra)

    def staff(self):
        eg = Country.objects.get(code="EG")
        self.user("admin@zoovita.demo", "Sara", "Mansour", User.STAFF,
                  staff_roles=[StaffRole.SUPER_ADMIN], is_staff=True)
        u = self.user("manager.eg@zoovita.demo", "Karim", "Fouad", User.STAFF,
                      staff_roles=[StaffRole.COUNTRY_MANAGER])
        u.staff_countries.add(eg)
        u = self.user("compliance@zoovita.demo", "Nadia", "Hamdy", User.STAFF,
                      staff_roles=[StaffRole.COMPLIANCE])
        u.staff_countries.set(Country.objects.all())
        u = self.user("finance@zoovita.demo", "Omar", "Saleh", User.STAFF,
                      staff_roles=[StaffRole.FINANCE])
        u.staff_countries.set(Country.objects.all())
        u = self.user("support@zoovita.demo", "Laila", "Youssef", User.STAFF,
                      staff_roles=[StaffRole.SUPPORT])
        u.staff_countries.set(Country.objects.all())

    # ------------------------------------------------------------- countries
    def country_data(self, c):
        factor = [x for x in COUNTRIES if x[0] == c.code][0][-1]
        cats = {x.slug: x for x in Category.objects.all()}
        species = {x.slug: x for x in Species.objects.all()}
        products = []
        for (n, ar, brand, ing, form, strength, pack, cat, sp, rx, biz, storage, maker, price) in PRODUCTS:
            p = CatalogueProduct.objects.create(
                country=c, name_en=n, name_ar=ar, brand=brand, active_ingredients=ing, form=form,
                strength=strength, pack_size=pack, category=cats[cat], manufacturer=maker,
                registration_no=f"{c.code}-VET-{random.randint(10000, 99999)}",
                registration_expiry=date.today() + timedelta(days=random.randint(400, 1500)),
                rx_only=rx, business_only=biz, storage=storage,
                description=f"{n} by {maker}. Use as directed by a veterinarian.")
            p.species.set([species[s] for s in sp])
            p.base_price = nice(Decimal(price) * factor, c.decimals)
            products.append(p)
        areas = {a.name: a for a in c.areas.all()}
        plans = list(c.plans.all())
        for i, (name, legal, city, color, tagline, cold, zones) in enumerate(SHOPS[c.code]):
            slug = slugify(name) + "-" + c.code.lower()
            area = areas[city]
            shop = Shop.objects.create(
                country=c, name=name, slug=slug, legal_name=legal,
                cr_number=f"{random.randint(100000, 999999)}", tax_number=f"{random.randint(100000000, 999999999)}",
                status="approved", tagline=tagline, description=f"{tagline}. Licensed by the {c.regulator}.",
                color=color, area=area, lat=area.lat + random.uniform(-.03, .03),
                lng=area.lng + random.uniform(-.03, .03), cold_chain=cold,
                accepts_cod=True, accepts_bank=True,
                min_order_value=nice(Decimal(300) * factor, c.decimals) if i == 0 else 0,
                bank_name=random.choice(["National Bank", "Commercial International Bank", "Gulf Bank",
                                         "Emirates NBD", "Al Rajhi Bank"]),
                bank_account_name=legal, iban=f"{c.code}{random.randint(10, 99)}00{random.randint(10**15, 10**16 - 1)}")
            for j, z in enumerate(zones):
                DeliveryZone.objects.create(shop=shop, area=areas[z], hours=[6, 24, 48, 72][min(j, 3)],
                                            fee=nice(Decimal([25, 40, 60, 80][min(j, 3)]) * factor, c.decimals))
            Subscription.objects.create(shop=shop, plan=plans[1 if i == 0 else 0], status="active",
                                        start=date.today() - timedelta(days=40),
                                        end=date.today() + timedelta(days=325 if i == 0 else 20))
            for t in ("cr", "tax", "licence", "pharmacist"):
                ShopDocument.objects.create(shop=shop, doc_type=t, number=f"{random.randint(10000, 99999)}",
                                            file=ContentFile(PDF, name=f"{t}.pdf"), review_status="approved",
                                            expiry=date.today() + timedelta(days=random.randint(200, 900)))
            email = f"owner@{slugify(name).replace('-', '')}.demo"
            if c.code == "AE" and i == 0:
                # One owner runs a shop in Kuwait and one in the UAE (FR-26).
                owner = User.objects.get(email="owner@gulfvetpharmacy.demo")
            else:
                owner = self.user(email, *self.person(i, c.code), User.SELLER)
            ShopMember.objects.create(shop=shop, user=owner,
                                      roles=["owner", "pharmacist"] if i % 2 == 0 else ["owner"])
            if c.code == "EG" and i == 0:
                for r, (fn, ln) in [("pharmacist", ("Dr. Hala", "Ibrahim")), ("warehouse", ("Mahmoud", "Ali")),
                                    ("finance", ("Rania", "Samir")), ("sales", ("Tamer", "Nabil"))]:
                    u = self.user(f"{r}@deltaagrovet.demo", fn, ln, User.SELLER)
                    ShopMember.objects.create(shop=shop, user=u, roles=[r])
            elif i % 2 == 1:
                u = self.user(f"pharmacist@{slugify(name).replace('-', '')}.demo", "Dr. Amal", "Fathy",
                              User.SELLER)
                ShopMember.objects.create(shop=shop, user=u, roles=["pharmacist"])
            self.stock(shop, products, owner)
        if c.code == "EG":
            # A shop application waiting for the Compliance Officer.
            shop = Shop.objects.create(country=c, name="Nile Valley Vet Store", slug="nile-valley-vet-store-eg",
                                       legal_name="Nile Valley Veterinary Store", cr_number="884213",
                                       tax_number="551200331", status="applied", area=areas["Cairo"],
                                       tagline="Veterinary pharmacy in Maadi", color="#1F6158",
                                       bank_name="Banque Misr", iban="EG150002000156789012345678901",
                                       bank_account_name="Nile Valley Veterinary Store")
            u = self.user("owner@nilevalley.demo", "Ahmed", "Zaki", User.SELLER)
            ShopMember.objects.create(shop=shop, user=u, roles=["owner", "pharmacist"])
            for t in ("cr", "tax", "licence", "pharmacist"):
                ShopDocument.objects.create(shop=shop, doc_type=t, number=f"{random.randint(10000, 99999)}",
                                            file=ContentFile(PDF, name=f"{t}.pdf"),
                                            expiry=date.today() + timedelta(days=500))
            Subscription.objects.create(shop=shop, plan=plans[0], status="submitted",
                                        receipt=ContentFile(PDF, name="receipt.pdf"))
            # A product requested by a seller, waiting for approval.
            CatalogueProduct.objects.create(
                country=c, name_en="Tylosin 20% Injection", name_ar="تايلوسين ٢٠٪ حقن", brand="Tylovet",
                active_ingredients="Tylosin tartrate", form="Injectable solution", strength="200 mg/ml",
                pack_size="100 ml", category=cats["antibiotics"], manufacturer="Pharma Swede",
                registration_no="EG-VET-77120", rx_only=True, storage="ambient", status="pending",
                requested_by=Shop.objects.get(slug="giza-livestock-care-eg"))
        self.buyers(c)

    def person(self, i, code):
        names = {"EG": [("Mostafa", "Hassan"), ("Yasmin", "Adel"), ("Hany", "Shawky"), ("Walid", "Ezz")],
                 "SA": [("Faisal", "Al-Otaibi"), ("Abdullah", "Al-Harbi"), ("Reem", "Al-Ghamdi")],
                 "KW": [("Khaled", "Al-Mutairi"), ("Dana", "Al-Sabah")],
                 "AE": [("Rashid", "Al-Mansoori"), ("Mariam", "Al-Hashimi"), ("Saeed", "Al-Dhaheri")]}
        return names[code][i % len(names[code])]

    def stock(self, shop, products, user):
        focus = SHOP_FOCUS[shop.name]
        mine = [p for p in products if p.category.slug in focus and (shop.cold_chain or not p.cold_chain)]
        today = date.today()
        for k, p in enumerate(mine):
            price = p.base_price * Decimal(random.choice(["0.95", "1", "1", "1.05", "1.1"]))
            price = nice(price, shop.country.decimals)
            listing = Listing.objects.create(shop=shop, product=p, price=price,
                                             sku=f"{shop.initials}-{p.pk:04d}",
                                             min_qty=5 if p.category.slug == "feed" else 1)
            cost = shop.country.q(price * Decimal("0.68"))
            far = today + timedelta(days=random.randint(320, 760))
            record_batch(listing, f"L{random.randint(10000, 99999)}", far, random.randint(20, 160), user,
                         mfg=far - timedelta(days=900), location=f"A{k % 6 + 1}-{k % 4 + 1}", unit_cost=cost)
            roll = (k + len(shop.name)) % 5
            if roll in (0, 2):
                near = today + timedelta(days=random.choice([55, 75, 95, 120, 150, 170]))
                b = record_batch(listing, f"N{random.randint(10000, 99999)}", near, random.randint(8, 40), user,
                                 mfg=near - timedelta(days=700), location="Q1", unit_cost=cost)
                if roll == 0:
                    pct = Decimal(random.choice([60, 65, 70, 75, 80, 85]))
                    post_deal(b, max(1, b.qty_on_hand - random.randint(0, 5)),
                              nice(price * pct / 100, shop.country.decimals), user)
            if roll == 4 and k % 3 == 0:
                b = listing.batches.first()
                b.qty_on_hand = random.randint(2, 5)
                b.save(update_fields=["qty_on_hand"])

    # ---------------------------------------------------------------- buyers
    BUYERS = {
        "EG": [("clinic@zoovita.demo", "Dr. Ayman", "Nour", "business", "clinic", "El-Nour Vet Clinic", "verified", "Cairo"),
               ("farm@zoovita.demo", "Hassan", "Abdelrahman", "business", "farm", "Hassan Poultry Farm", "pending", "Mansoura"),
               ("petowner@zoovita.demo", "Mona", "Adel", "individual", "", "", "unverified", "Giza")],
        "SA": [("riyadh.clinic@zoovita.demo", "Dr. Turki", "Al-Qahtani", "business", "clinic", "Al-Rawda Vet Clinic", "verified", "Riyadh")],
        "KW": [("kw.petowner@zoovita.demo", "Fahad", "Al-Sabah", "individual", "", "", "unverified", "Hawalli")],
        "AE": [("uae.farm@zoovita.demo", "Hamad", "Al-Ketbi", "business", "farm", "Al Ain Camel Farm", "verified", "Al Ain")],
    }

    def buyers(self, c):
        areas = {a.name: a for a in c.areas.all()}
        for email, fn, ln, kind, btype, bname, status, city in self.BUYERS[c.code]:
            u = self.user(email, fn, ln, User.BUYER, country=c, mobile=f"{c.dial_code}1{random.randint(10**8, 10**9 - 1)}")
            verified = status == "verified"
            b = Buyer.objects.create(user=u, country=c, kind=kind, business_type=btype, business_name=bname,
                                     cr_number=str(random.randint(100000, 999999)) if kind == "business" else "",
                                     status=status, rx_permission=verified, business_only_permission=verified,
                                     cold_chain_receiving=verified, consent_at=timezone.now())
            a = areas[city]
            Address.objects.create(buyer=b, label="Clinic" if btype == "clinic" else ("Farm" if btype == "farm" else "Home"),
                                   area=a, street=f"{random.randint(2, 90)} {random.choice(['El-Tahrir', 'King Fahd', 'Gulf', 'Sheikh Zayed', 'El-Nasr'])} Street",
                                   building=f"Building {random.randint(1, 40)}", phone=u.mobile,
                                   lat=a.lat + .01, lng=a.lng + .01, is_default=True)
            if kind == "business":
                for t in ("cr", "licence", "id"):
                    BuyerDocument.objects.create(buyer=b, doc_type=t, number=str(random.randint(10000, 99999)),
                                                 file=ContentFile(PDF, name=f"{t}.pdf"),
                                                 expiry=date.today() + timedelta(days=random.randint(120, 700)),
                                                 review_status="approved" if verified else "pending")
            shop = Shop.objects.filter(country=c, status="approved").first()
            SavedItem.objects.create(buyer=b, shop=shop)

    # ---------------------------------------------------------------- orders
    def orders(self):
        from market.services import annotate, live_listings
        from orders import services as osv

        def basket(buyer, shop, n, deal=False, rx=None):
            listings = annotate(live_listings(buyer.country).filter(shop=shop), buyer.country)
            picked = 0
            for l in listings:
                if not l.available:
                    continue
                if rx is not None and l.product.rx_only != rx:
                    continue
                status, _ = osv.eligibility(buyer, l.product)
                if status == "blocked" or (status == "rx" and not rx):
                    continue
                if deal and l.best_deal:
                    osv.add_to_cart(buyer, l, min(2, l.best_deal.available), l.best_deal)
                    picked += 1
                    deal = False
                    continue
                osv.add_to_cart(buyer, l, max(l.min_qty, min(3, l.available)))
                picked += 1
                if picked >= n:
                    break

        def place(buyer, method, **kw):
            addr = buyer.default_address()
            groups = osv.cart_groups(buyer, addr.area)
            choices = {g["shop"].pk: method if method in g["methods"] else g["methods"][0] for g in groups}
            return osv.place_orders(buyer, addr, choices, buyer.user, expiry_ack=True, cold_chain_ack=True, **kw)

        eg = Country.objects.get(code="EG")
        delta = Shop.objects.get(slug="delta-agro-vet-eg")
        pet = Shop.objects.get(slug="cairo-pet-pharmacy-eg")
        giza = Shop.objects.get(slug="giza-livestock-care-eg")
        clinic = Buyer.objects.get(user__email="clinic@zoovita.demo")
        owner = ShopMember.objects.filter(shop=delta).first().user
        back = lambda o, days: Order_set_time(o, days)

        # 1. Completed bank-transfer order with a review.
        basket(clinic, delta, 3, deal=True)
        o = place(clinic, "bank")[0]
        osv.accept(o, owner)
        osv.submit_receipt(o, ContentFile(PDF, name="receipt.pdf"), "TRX-55120", clinic.user)
        osv.confirm_payment(o, owner)
        osv.dispatch(o, owner, "Bosta Express", "BX-889201", cold_chain_packed=True, lots_confirmed=True)
        osv.mark_delivered(o, clinic.user, by_buyer=True)
        osv.leave_review(o, clinic.user, 5, 5, "Fast delivery and the cold chain was kept. Lot numbers matched.")
        o.refresh_from_db()
        o.status = "completed"
        o.completed_at = timezone.now()
        o.save()
        back(o, 9)
        # 2. Awaiting payment, receipt submitted, to confirm.
        basket(clinic, giza, 2)
        o = place(clinic, "bank")[0]
        osv.accept(o, ShopMember.objects.filter(shop=giza).first().user)
        osv.submit_receipt(o, ContentFile(PDF, name="receipt.pdf"), "TRX-55871", clinic.user)
        back(o, 1)
        # 3. Placed, waiting for Delta to accept.
        basket(clinic, delta, 2)
        place(clinic, "cod")
        # 4. COD accepted, ready to dispatch.
        basket(clinic, pet, 2)
        o = place(clinic, "cod")[0]
        osv.accept(o, ShopMember.objects.filter(shop=pet).first().user)
        # Pet owner: prescription order waiting for the pharmacist.
        mona = Buyer.objects.get(user__email="petowner@zoovita.demo")
        basket(mona, pet, 1, rx=True)
        basket(mona, pet, 1, rx=False)
        rx = {"file": ContentFile(PDF, name="prescription.pdf"), "vet_name": "Dr. Samy Rizk",
              "vet_licence": "VET-20931", "issue_date": date.today() - timedelta(days=2),
              "animal": "Dog, 'Luna', 14 kg"}
        place(mona, "cod", prescription=rx)
        # Mona: a dispatched COD order.
        basket(mona, pet, 2, rx=False)
        o = place(mona, "cod")[0]
        osv.accept(o, ShopMember.objects.filter(shop=pet).first().user)
        osv.dispatch(o, ShopMember.objects.filter(shop=pet).first().user, "Shop driver: Sayed",
                     lots_confirmed=True)
        # Delta: a delivered order with a return request.
        basket(clinic, delta, 1)
        o = place(clinic, "cod")[0]
        osv.accept(o, owner)
        osv.dispatch(o, owner, "Bosta Express", "BX-889777", cold_chain_packed=True, lots_confirmed=True)
        osv.record_cash(o, o.total, owner)
        osv.request_return(o, clinic.user, "damaged", "Two vials arrived cracked.")
        # Other countries: a few completed orders so dashboards are not empty.
        for email in ("riyadh.clinic@zoovita.demo", "uae.farm@zoovita.demo", "kw.petowner@zoovita.demo"):
            b = Buyer.objects.get(user__email=email)
            shop = Shop.objects.filter(country=b.country, status="approved").order_by("id")[1 if "kw" in email else 0]
            basket(b, shop, 2, deal=True)
            if not b.cart.exists():
                continue
            o = place(b, "cod")[0]
            u = ShopMember.objects.filter(shop=o.shop).first().user
            osv.accept(o, u)
            osv.dispatch(o, u, "Aramex", "AX-1200", cold_chain_packed=True, lots_confirmed=True)
            osv.record_cash(o, o.total, u)
            o.refresh_from_db()
            o.status = "completed"
            o.save()
            osv.leave_review(o, b.user, 4, 5, "Good service.")
            basket(b, shop, 1)
            if b.cart.exists():
                place(b, "bank")
        # Saudi Arabia: a delivered order the buyer disputes, for the support queue.
        b = Buyer.objects.get(user__email="riyadh.clinic@zoovita.demo")
        shop = Shop.objects.filter(country=b.country, status="approved").order_by("id")[1]
        basket(b, shop, 2)
        if b.cart.exists():
            o = place(b, "cod")[0]
            u = ShopMember.objects.filter(shop=o.shop).first().user
            osv.accept(o, u)
            osv.dispatch(o, u, "SMSA", "SM-44120", cold_chain_packed=True, lots_confirmed=True)
            osv.record_cash(o, o.total, u)
            osv.open_dispute(o, b.user, "We paid for the full order but one carton was missing "
                             "and the driver left before we could count. The shop does not "
                             "answer our messages.")


def Order_set_time(order, days):
    """Move an order's timestamps into the past so the demo has history."""
    from orders.models import Order, OrderEvent

    delta = timedelta(days=days)
    fields = ["placed_at", "accept_by", "accepted_at", "pay_by", "paid_at", "dispatched_at",
              "delivered_at", "completed_at"]
    for f in fields:
        v = getattr(order, f)
        if v:
            setattr(order, f, v - delta)
    if order.status in ("awaiting_payment",):
        order.pay_by = timezone.now() + timedelta(hours=30)
    Order.objects.filter(pk=order.pk).update(**{f: getattr(order, f) for f in fields})
    for e in OrderEvent.objects.filter(order=order):
        OrderEvent.objects.filter(pk=e.pk).update(at=e.at - delta)
