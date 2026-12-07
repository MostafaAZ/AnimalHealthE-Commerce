# Zoovita Phase 1 Prototype

This is the working prototype the SRS calls for in Phase 1 (Section 5.3). It
runs the three applications of the SRS from one Django project, with demo data
for Egypt, Saudi Arabia, Kuwait and the UAE. See the README for how to run it.

## 1. The three applications

| Application | Address | Django app | Who signs in |
|---|---|---|---|
| Buyer website and app | `/` | `storefront` | Guests, business buyers, individual buyers |
| Seller centre and app | `/seller/` | `sellercentre` | Seller Owner and seller staff |
| Admin console | `/console/` | `console` | Platform staff |

Shared code sits in `core` (users, countries, business rules, audit trail,
notifications, Arabic), `market` (buyers, shops, subscriptions, catalogue,
listings, batches, deals) and `orders` (cart, orders, payments, invoices,
returns, disputes, reviews, messages, the daily jobs).

Each application keeps its own sign-in cookie, so a buyer, a seller and a staff
member can be signed in side by side in one browser, and an account of one kind
is refused by the other two applications (FR-02). The buyer website and the
seller centre install on a phone as apps (PWAs) from the browser menu.

## 2. Where each use case lives

Routes are relative to each application's address.

| Use case | Buyer `/` | Seller `/seller/` | Console `/console/` |
|---|---|---|---|
| UC-01 Select Country and Language | `choose-country/`, `lang/ar/` | `lang/ar/` | `lang/ar/` |
| UC-02 Register Buyer Account | `register/` | | |
| UC-03 Log In | `login/` | `login/`, `login/code/` | `login/`, `login/code/` |
| UC-04 Reset Password or Unlock Account | `forgot/` | `forgot/` | `forgot/` |
| UC-05 Log Out | `logout/` | `logout/` | `logout/` |
| UC-06 Manage Profile and Addresses | `account/profile/`, `account/addresses/` | | |
| UC-07 Submit Business Verification Documents | `account/verification/` | | |
| UC-08 Review Buyer Verification | | | `buyers/` |
| UC-09 Apply to Open a Shop | | `apply/` | |
| UC-10 Review Shop Application | | | `shops/` |
| UC-11 Choose and Pay Subscription | | `shop/subscription/` | |
| UC-12 Confirm Subscription Payment | | | `subscriptions/` |
| UC-13 Manage Shop Team | | `shop/team/` | |
| UC-14 Manage Shop Profile, Delivery and Payment Settings | | `shop/`, `shop/zones/` | |
| UC-15 Maintain Country Catalogue | | | `catalogue/` |
| UC-16 Request New Catalogue Product | | `listings/request/` | |
| UC-17 Create or Edit Listing | | `listings/` | |
| UC-18 Record Stock Batch | | `stock/`, `listings/<id>/` | |
| UC-19 Import Stock from Spreadsheet | | `stock/import/` | |
| UC-20 Run Daily Expiry Scan | | | `jobs/` button, or `manage.py run_daily_jobs` |
| UC-21, UC-22 Post and Manage Near-Expiry Deal | | `deals/` | |
| UC-23 Browse Home and Categories | `/`, `deals/` | | |
| UC-24 Search Products and Suppliers | `search/` | | |
| UC-25 View Suppliers and Map | `suppliers/`, `s/<shop>/` | | |
| UC-26 View Product and Offers | `p/<id>/` | | |
| UC-27 Save Favourites and Deal Alerts | `account/saved/` | | |
| UC-28 Request Order Suggestion | `advisor/` | | |
| UC-29 Manage Cart | `cart/` | | |
| UC-30, UC-31 Check Out, Place Orders, Reserve Stock | `checkout/` | | |
| UC-32 Upload Prescription | `checkout/` | | |
| UC-33 to UC-39, UC-41, UC-42, UC-44 Seller side of an order | | `orders/` | |
| UC-35, UC-40 to UC-46 Buyer side of an order | `orders/` | | |
| UC-45 Open and Resolve Dispute | `orders/<ref>/` | | `disputes/` |
| UC-47 Exchange Messages | `account/messages/` | `messages/` | |
| UC-48 Receive Notifications | `account/notifications/` | `notifications/` | `notifications/` |
| UC-49 View Seller Dashboard and Reminders | | `/` | |
| UC-50 Export Seller Reports | | `reports/` | |
| UC-51 Manage Platform Staff | | | `staff/` |
| UC-52 Configure Country, Rules and Plans | | | `countries/`, `rules/` |
| UC-53 Moderate Listings and Accounts | | | `shops/`, `buyers/`, `reviews/` |
| UC-54 View Platform Dashboard | | | `/` |
| UC-55 Review Audit Trail | | | `audit/` |

The business logic sits in services, not in the views: `orders/services.py`
(ordering, FEFO reservation, payment, delivery, returns, disputes, credit
notes), `market/services.py` (listings, batches, deals, eligibility, delivery
zones), `console/services.py` (every console decision) and `core/services.py`
(audit trail, notifications). Each function names the FR it implements.

## 3. A demo walkthrough

1. **Buyer, Egypt.** Open `/`, choose Egypt, sign in as El-Nour Vet Clinic.
   Browse "Save before it expires", open a product with several offers, add
   lines from two shops to the cart and check out: one order per shop, one
   paying by bank transfer and one cash on delivery.
2. **Seller.** Open `/seller/`, sign in as the owner of Delta Agro Vet (the
   code is on the screen). Accept the new order, confirm the transfer,
   dispatch it with the lots FEFO chose, and see the invoice. On the
   dashboard, post a deal from a near-expiry reminder.
3. **Buyer again.** Track the order, confirm delivery, and rate the shop.
4. **Console.** Open `/console/`, sign in as the Super Administrator. Verify
   Hassan Poultry Farm, approve the Nile Valley shop application, confirm its
   subscription transfer, and resolve the open dispute in Saudi Arabia. Then
   change a business rule as the Country Manager for Egypt and approve it as
   the Super Administrator. Every step appears in the audit trail, whose chain
   can be verified from its page.
5. **Arabic.** Switch any application to Arabic (ع in the header): the whole
   interface turns right to left.

## 4. What Phase 1 simplifies

| Area | In the prototype | In Phase 2 production |
|---|---|---|
| Database | SQLite file | PostgreSQL, with backups and replicas |
| Email and SMS | Emails are printed in the server window; no SMS | An email provider and an SMS gateway per country |
| One-time codes | Shown on the screen in demo mode | Sent only to the user's email or phone |
| Uploaded files | On the local disk, outside the public web root; served only through permission checks | Encrypted object storage (FR-18) |
| Daily jobs | `manage.py run_daily_jobs` or the console button | A scheduler running each night per country time zone |
| Order suggestion | Rules, no AI service | Optional AI service behind the same eligibility checks (FR-69) |
| Search | Matching on name, ingredient, brand, species and shop, in Arabic and English | A search engine with Arabic stemming and spelling tolerance (FR-61) |
| Maps | OpenStreetMap tiles, which need an internet connection | A licensed map service |
| Apps | Installable PWAs | Native iOS and Android apps |
| Payments | Bank transfer and cash on delivery | Local payment methods once the client approves them |

Demo data that a user types in, such as product and shop names, stays in the
language it was entered in when the interface switches to Arabic.

## 5. Tests

`python manage.py test` runs 40 tests over the order flow (FEFO, reservation
expiry, credit notes, cash-on-delivery limit, eligibility, deals), access
(realms, one-time codes, lockout, password reset, roles, country isolation,
private files), the console decisions, the audit chain and the Arabic
interface.
