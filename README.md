# Zoovita: Animal Health Marketplace

A multi-vendor animal-health marketplace for Egypt, Saudi Arabia, Kuwait and
the United Arab Emirates. Every verified supplier can open a shop and sell;
veterinary clinics, pharmacies, distributors, farms and pet owners can buy.
Each buyer sees only the sellers and products of its own country, in the local
currency. Near-expiry stock is offered in a "Save before it expires" deal
section. Buyers pay sellers directly, by bank transfer or cash on delivery.

| Document | |
|---|---|
| [`docs/srs/SRS.md`](docs/srs/SRS.md) | Software Requirements Specification, Phase 1 (with the Phase 2 roadmap in Section 12) |
| [`docs/srs/Zoovita_SRS.docx`](docs/srs/Zoovita_SRS.docx) | The same SRS as a Word document (78 pages, with diagrams) |
| [`docs/PROTOTYPE.md`](docs/PROTOTYPE.md) | The Phase 1 prototype: where each use case lives in the code, a demo walkthrough, and what is simplified |

## Run the prototype

You need Python 3.10 or newer.

- **macOS or Linux:** double-click `start.command` (or run `./start.command`).
- **Windows:** double-click `start.bat`.

The launcher creates a virtual environment, installs the requirements, builds
the database, loads the demo marketplace for all four countries, runs the
daily jobs once and opens the browser. Close the window to stop the server.

To do the same by hand:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py run_daily_jobs
python manage.py runserver
```

| Application | Address |
|---|---|
| Buyer website and app | http://127.0.0.1:8000/ |
| Seller centre and app | http://127.0.0.1:8000/seller/ |
| Admin console | http://127.0.0.1:8000/console/ |

Every sign-in page lists the demo accounts; one click signs in. The password
of every demo account is `Zoovita2026demo`. Sellers and staff also enter a
one-time code: in demo mode it is shown on the screen, and every email the
system sends is printed in the server window.

| Demo account | Who |
|---|---|
| `clinic@zoovita.demo` | El-Nour Vet Clinic, Egypt: verified business, may buy prescription-only products |
| `farm@zoovita.demo` | Hassan Poultry Farm, Egypt: business, verification pending |
| `petowner@zoovita.demo` | Mona Adel, Egypt: pet owner |
| `riyadh.clinic@zoovita.demo` | Al-Rawda Vet Clinic, Saudi Arabia |
| `kw.petowner@zoovita.demo` | Fahad Al-Sabah, Kuwait: pet owner |
| `uae.farm@zoovita.demo` | Al Ain Camel Farm, UAE |
| `owner@deltaagrovet.demo` | Owner and pharmacist of Delta Agro Vet, Egypt (also `pharmacist@`, `warehouse@`, `finance@` for each seller role) |
| `owner@gulfvetpharmacy.demo` | Owner of one shop in Kuwait and one in the UAE |
| `owner@nilevalley.demo` | New shop whose application is under review |
| `admin@zoovita.demo` | Super Administrator, every country |
| `manager.eg@zoovita.demo` | Country Manager, Egypt only |
| `compliance@zoovita.demo`, `finance@zoovita.demo`, `support@zoovita.demo` | Compliance Officer, Platform Finance Officer, Support Agent |

To start again from fresh demo data, run `python manage.py seed_demo --flush`.
Run the tests with `python manage.py test`.

## Phases

- **Phase 1:** full SRS and a working prototype in Django (buyer website and
  app, seller centre website and app as installable PWAs, admin console), with
  demo data for all four countries. Payments: bank transfer and cash on
  delivery.
- **Phase 2:** production platform: native iOS and Android apps, cloud hosting,
  and local payment methods (cards, mada, KNET, Apple Pay, InstaPay, Fawry)
  once the client approves them.

The prototype builds on the patterns of
[Theis](https://github.com/MostafaAZ/Theis), the IMS and B2B platform built for
Kubbar International.
