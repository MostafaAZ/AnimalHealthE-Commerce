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
