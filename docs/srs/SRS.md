# Zoovita: Software Requirements Specification

**Multi-Vendor Animal Health Marketplace for Egypt, Saudi Arabia, Kuwait and the United Arab Emirates**

| | |
|---|---|
| Document | Software Requirements Specification (SRS) |
| Version | 1.0, Phase 1 Draft |
| Prepared by | Mostafa Ammar Abdelazim |
| Prepared for | [Client name] |
| Date | December 2026 |
| Status | For client review and approval |

# Table of Contents

1. Solution Objective
2. Solution Overview
3. Abbreviations and Definitions
4. User Profiles
5. Solution Scope
6. Functional Requirements
7. Non-Functional Requirements
8. Use Case Diagram
9. Use Cases
10. Activity Diagrams
11. Data Models
12. Phase 2: Future Plans
13. Conclusion

# 1. Solution Objective

The animal health trade in Egypt, Saudi Arabia, Kuwait and the United
Arab Emirates runs through many suppliers and many buyers that rarely
meet. A veterinary clinic, a poultry farm or a pet owner buys from the
few suppliers it already knows, at the prices those suppliers set,
because no single place shows who else holds the product. Suppliers face
the mirror image of the same problem. Each one sells through its own
field team into a customer base it has already reached, so stock that
those customers do not need sits in the warehouse until it expires. The
Theis project for Kubbar International showed what that costs one
importer: the company pays once in lost profit, once in holding cost,
and once in regulated disposal. Every supplier in the market carries a
version of that loss, and every buyer pays for it in higher prices and
narrower choice.

This is not a shortage of stock. It is a shortage of meeting points.

The proposed solution, Zoovita, is a multi-vendor marketplace where
every verified supplier can sell and every eligible buyer can buy. It
gives buyers one place to compare suppliers, prices, delivery and
expiry dates, and it gives suppliers a channel that reaches buyers their
field teams do not. Near-expiry stock, which a single supplier struggles
to move, becomes a visible deal section that the whole market can see
while the stock still has value.

The proposed solution is designed to achieve the following outcomes:

- One marketplace per country, so that a buyer sees only products that
  are registered and sold in the buyer's own country, in the local
  currency.

- Open supply: any licensed supplier, distributor, pharmacy or feed
  store can open a shop, list its catalogue and manage its own orders.

- Open demand with control: licensed businesses buy the full range,
  while farmers and pet owners buy freely available products and buy
  prescription-only products only against a veterinary prescription.

- Batch-level transparency: every listing shows its lot number, expiry
  date and storage condition, so the buyer knows exactly what it is
  buying.

- A near-expiry deal channel that routes short-dated stock to buyers
  before it becomes a disposal cost.

- A simple, trusted payment model: the buyer pays the seller directly
  by bank transfer or cash on delivery, and the platform earns from
  seller subscriptions rather than from holding buyers' money.

- A website and a mobile app for both sides of the market, in Arabic
  and English.

Every requirement in this document traces back to one objective: to
connect the animal health market's supply with its demand, country by
country, so that stock is sold before it is destroyed.

# 2. Solution Overview

The proposed solution is one platform with four faces and one back
office. Buyers use the **buyer website** and the **buyer app**. Sellers
use the **seller centre website** and the **seller app**. The platform
operator uses the **admin console**. All five read and write one shared
database, so that a batch shown to a buyer is the same batch the seller
holds, and stock that has been sold cannot be offered again.

The platform runs as four country marketplaces: Egypt (EGP), Saudi
Arabia (SAR), Kuwait (KWD) and the United Arab Emirates (AED). The
buyer chooses a country when it first opens the platform and sees only
that country's sellers, products and prices. Each country has its own
product registrations, business rules, compliance team and currency.
Sellers are registered per country: a supplier active in Egypt and
Kuwait operates two shops, each with its own documents, listings,
subscription and team. The data model holds a country on every seller,
buyer, product registration and order, so a fifth country can be added
by configuration rather than redesign.

Money does not pass through the platform. The buyer pays the seller
directly, by bank transfer to the seller's account or in cash to the
seller's driver on delivery. The seller confirms the payment in the
seller centre. The platform's revenue comes from seller subscription
plans, paid by bank transfer in Phase 1. Card and local payment methods
are planned for Phase 2, subject to client approval (Section 12).

The platform is organized into twelve modules:

**Module 1: Accounts and Access.** Every user registers with an email
address or mobile number and a password. Buyers, sellers and platform
staff log in through separate entry points, and every screen and action
is limited to the role that holds it.

**Module 2: Country and Localization.** The buyer selects a country and
a language. The country sets the catalogue, the currency, the tax
display, the time zone and the business rules. Arabic screens are laid
out right to left.

**Module 3: Buyer Verification.** A business buyer uploads its
commercial register and the licence that authorizes it to trade or use
veterinary products. The country's Compliance Officer verifies the
documents and records which restricted categories the buyer may
purchase. Individual buyers (farmers and pet owners) need no business
verification but must attach a prescription to buy prescription-only
products.

**Module 4: Seller Onboarding and Subscription.** A supplier applies to
open a shop, uploads its trade licence and product authorization, and
chooses a subscription plan. The Compliance Officer approves the shop,
and the Platform Finance Officer confirms the subscription payment. The
seller then adds its team, delivery zones and bank details.

**Module 5: Catalogue, Listings and Stock.** Each country has a master
catalogue of registered products maintained by the Compliance Officer,
with the registration number, the prescription status and the storage
condition. Sellers list catalogue products at their own prices and
record stock by batch, with lot number and expiry date.

**Module 6: Near-Expiry Deals.** The system scans every seller's
batches daily and reminds the seller when a batch enters the
near-expiry window. The seller posts the batch as a deal at a reduced
price, and the deal appears in the "Save before it expires" section.

**Module 7: Discovery.** Buyers browse by category, search products,
active ingredients and suppliers, view suppliers on a map, save
favourites and receive deal alerts. An order assistant suggests a
basket from the buyer's animals and herd size.

**Module 8: Cart, Checkout and Ordering.** One cart can hold products
from several sellers. At checkout the system splits it into one order
per seller and reserves the stock. Each seller accepts or declines its
own order.

**Module 9: Payment and Invoicing.** The buyer pays each seller by bank
transfer, uploading the transfer receipt, or by cash on delivery. The
seller confirms the payment and the system issues the seller's invoice
to the buyer.

**Module 10: Fulfilment and After-Sales.** The seller dispatches the
order from the batch with the earliest expiry date, and the buyer
tracks it to delivery. Buyers can cancel before acceptance, request
returns within the return window, open disputes, and rate the seller.

**Module 11: Communication and Seller Insight.** Buyers and sellers
message each other about products and orders. Every user receives
in-app, email and mobile notifications. Sellers see a dashboard of
orders, payments, stock at risk and sales, with reminders for work that
is due.

**Module 12: Platform Administration.** The operator manages staff
accounts, country settings, business rules and subscription plans,
moderates listings, suspends sellers, and reviews a complete audit
trail.

At the data level, the shared database holds countries, users and
roles, buyers and their verification documents, prescriptions, seller
shops and their teams, subscriptions, the country catalogues and
product registrations, listings, stock batches, deals, carts, orders
and order lines, payments and receipts, invoices, deliveries, returns,
disputes, reviews, messages, notifications, business rules, and the
audit trail.

# 3. Abbreviations and Definitions

As shown in Exhibit #1, the document uses a small set of abbreviations
and a few operational terms that carry a precise meaning in this
specification. Near-expiry, deal, prescription-only and business-only
are defined here because each one changes what a buyer may see or buy.

| Term | Definition |
|---|---|
| AED | United Arab Emirates dirham |
| B2B / B2C | Business-to-Business / Business-to-Consumer |
| Batch | A quantity of one product that shares one lot number and one expiry date |
| Business Buyer | A verified company that buys for professional use or resale: a veterinary clinic, pharmacy, distributor, farm company, feed mill or similar |
| Business-Only Product | A product that the country catalogue restricts to verified business buyers holding a qualifying licence |
| Catalogue Product | A product in a country's master catalogue, with its registration number, prescription status and storage condition |
| COD | Cash on Delivery |
| Cold Chain | Storage and transport at a controlled temperature, normally 2 °C to 8 °C |
| Country Marketplace | The set of sellers, products, prices and rules of one country; a buyer sees only one at a time |
| Deal | A listing of a near-expiry batch at a reduced price |
| EGP | Egyptian pound |
| FEFO | First-Expired-First-Out: the rule that allocates the batch with the earliest expiry date first |
| FR / NFR | Functional Requirement / Non-Functional Requirement |
| Individual Buyer | A farmer or pet owner who buys for its own animals, without business verification |
| KWD | Kuwaiti dinar, shown with three decimal places |
| Listing | A seller's offer of a catalogue product at the seller's price, linked to the seller's stock |
| Near-Expiry | A batch with 180 days or less of remaining shelf life (configurable per country) |
| PDPL | Personal Data Protection Law (each of the four countries has its own) |
| Prescription-Only (Rx) Product | A product that may be sold to an individual buyer only against a valid veterinary prescription |
| PWA | Progressive Web App: a website that installs on a phone and behaves like an app |
| Responsible Pharmacist | The licensed pharmacist or veterinarian a seller names to review prescriptions |
| RTL | Right-to-left layout, used for Arabic |
| SAR | Saudi riyal |
| Shop | One seller's presence in one country marketplace |
| SRS | Software Requirements Specification |
| Subscription Plan | The paid plan that allows a shop to sell; the platform's source of revenue |
| UAT | User Acceptance Testing |
| UC | Use Case |
| VAT | Value Added Tax (Egypt, Saudi Arabia and the UAE; Kuwait has none) |

*Exhibit #1: Abbreviations and Definitions*

# 4. User Profiles

The proposed solution serves three groups of users: the buyers who
create demand, the sellers who supply it, and the platform staff who
keep the market trustworthy. A marketplace fails if either side
distrusts the other, so the platform roles exist mainly to verify,
moderate and resolve, not to trade. The platform never buys or sells
stock itself.

| User Role | Application | Responsibilities | Key Competencies |
|---|---|---|---|
| Guest | Buyer website and app | Chooses a country and language, browses products and suppliers, sees regular prices of non-restricted products, registers. | None |
| Business Buyer | Buyer website and app | Registers a company account, uploads verification documents, buys all products its licence allows, pays sellers by bank transfer or cash, tracks orders, requests returns, rates sellers. | Trade purchasing; licensed to trade or use veterinary products |
| Individual Buyer | Buyer website and app | Registers a personal account, buys freely available products, attaches a veterinary prescription for prescription-only products, pays, tracks and rates. | Basic smartphone use |
| Seller Owner | Seller centre and app | Applies to open a shop, chooses and pays the subscription, sets the shop profile, delivery zones and bank details, manages the shop team and names the responsible pharmacist. | Business ownership, regulatory licences |
| Seller Sales Staff | Seller centre and app | Creates listings and deals, sets prices, accepts or declines orders, answers buyer messages, decides returns. | Product and customer knowledge |
| Seller Warehouse Staff | Seller centre and app | Records stock batches with lot and expiry, picks and dispatches orders by FEFO, records cash collected on delivery. | Stock handling, cold-chain handling |
| Seller Finance Staff | Seller centre and app | Confirms bank transfers, issues invoices and credit notes, records refunds, exports sales reports. | Receivables, invoicing |
| Responsible Pharmacist | Seller centre and app | Reviews prescriptions attached to orders for prescription-only products and approves or rejects them. | Licensed pharmacist or veterinarian |
| Compliance Officer | Admin console | Maintains the country catalogue and registrations, verifies buyers and sellers, moderates listings, suspends sellers that break the rules. One or more per country. | Veterinary product regulation, document verification |
| Support Agent | Admin console | Answers users, mediates disputes between buyers and sellers, records the outcome. | Customer service, mediation |
| Platform Finance Officer | Admin console | Confirms subscription payments, manages plan renewals and grace periods, reports platform revenue. | Receivables |
| Country Manager | Admin console | Sets the country's business rules, reviews the country dashboard, approves seller suspensions. | Commercial oversight |
| Super Administrator | Admin console | Manages platform staff accounts and roles across countries, configures countries and plans, reviews the audit trail. | Access control, configuration |

*Exhibit #2: User Profiles*

As shown in Exhibit #2, authority over trade stays with the parties who
trade. Sellers set their own prices, accept their own orders and
confirm their own payments, because the money is theirs. The platform
holds authority only where trust is at stake: who may sell, who may buy
restricted products, which products may be listed in a country, and how
disputes end. The responsible pharmacist sits inside the seller rather
than the platform, because the legal duty to dispense against a
prescription belongs to the seller that dispenses.

# 5. Solution Scope

The scope covers the full life of a trade on the platform, from the
moment a seller is verified to the moment an order is delivered,
returned or disputed. It is deliberately limited to that life. The
proposed solution does not deliver goods, does not hold or move money,
and does not replace any seller's own ERP or accounting system. Its job
is to bring the two sides together and keep the record of what they
agreed.

## 5.1 In Scope

**Accounts and Access (Module 1)**

- Registration and login for buyers, sellers and platform staff, with
  separate entry points and role-based access.
- Password reset, account lockout after repeated failures, and two-step
  login for seller and platform staff.

**Country and Localization (Module 2)**

- Country selection with catalogue, currency, tax display, time zone
  and rules per country; Arabic and English with RTL layout.

**Buyer Verification (Module 3)**

- Business buyer registration with document upload and review by the
  Compliance Officer; restricted categories allowed per buyer.
- Individual buyer registration without business verification.

**Seller Onboarding and Subscription (Module 4)**

- Shop application, document review, subscription plan choice and
  payment by bank transfer, shop profile, delivery zones, bank details
  and team roles.

**Catalogue, Listings and Stock (Module 5)**

- Country master catalogue with registration, prescription status,
  business-only flag and storage condition.
- Listings at seller prices; stock by batch with lot and expiry;
  spreadsheet import of stock.

**Near-Expiry Deals (Module 6)**

- Daily expiry scan, seller reminders, deal posting, repricing and
  withdrawal, and the buyer-facing deal section.

**Discovery (Module 7)**

- Home feed, categories, search, supplier list and map, product and
  batch details, favourites, deal alerts, and the order assistant.

**Cart, Checkout and Ordering (Module 8)**

- Multi-seller cart, split checkout, stock reservation, prescription
  upload and review, and order acceptance by the seller.

**Payment and Invoicing (Module 9)**

- Bank transfer with receipt upload and seller confirmation; cash on
  delivery with collection recorded by the seller; seller invoices and
  credit notes.

**Fulfilment and After-Sales (Module 10)**

- FEFO dispatch, delivery tracking and confirmation, cancellations,
  returns, disputes, and ratings.

**Communication and Seller Insight (Module 11)**

- Buyer-seller messaging, notifications, seller dashboard, reminders
  and reports.

**Platform Administration (Module 12)**

- Staff accounts, country settings, business rules, subscription
  plans, listing moderation, seller suspension, platform dashboard and
  audit trail.

## 5.2 Out of Scope

- **Online card and wallet payments.** Phase 1 accepts bank transfer
  and cash on delivery only. Card, mada, KNET, Apple Pay, InstaPay,
  Fawry and similar methods move to Phase 2 and require the client's
  approval first, because each one changes who holds the money and
  which licences the platform needs.
- **Holding or settling funds.** The platform never receives buyers'
  money. There is no wallet, escrow or seller payout.
- **Delivery operations.** Sellers deliver with their own drivers or
  couriers. The platform records status but does not dispatch vehicles.
- **Cross-border trade.** An order is always placed with a seller in
  the buyer's own country. No product crosses a border through the
  platform.
- **Sales commission.** The platform earns from subscriptions only in
  Phase 1.
- **Native iOS and Android apps.** Phase 1 delivers the apps as
  installable PWAs; native apps follow in Phase 2.
- **Seller ERP integration and tax e-invoicing.** Sellers keep their
  own accounting. Integration with seller ERPs and with national
  e-invoicing systems is planned for Phase 2.
- **Veterinary consultation.** The platform accepts prescriptions; it
  does not issue them.

## 5.3 Release Phasing

The proposed solution is delivered in two phases. Phase 1 proves the
marketplace logic in a working prototype with demonstration data for all
four countries. Phase 2 turns it into a production platform.

| Capability | Phase 1: Prototype | Phase 2: Production |
|---|---|---|
| Modules 1 to 12 | Yes | Yes, hardened |
| Buyer and seller websites | Responsive web (Django) | Same, production-hosted |
| Buyer and seller apps | Installable PWA | Native iOS and Android apps |
| Countries | Egypt, Saudi Arabia, Kuwait, UAE with demo data | Live launch, one country at a time |
| Payments | Bank transfer and cash on delivery | Plus local methods after client approval |
| Database | SQLite | PostgreSQL with replicas and backups |
| Notifications | In-app and email (console in demo) | Plus SMS, WhatsApp and push |
| Order assistant | Rule-based, with optional AI | AI-assisted, with usage limits |
| Hosting | Local machine | Cloud hosting in the region |

*Exhibit #3: Release Phasing*

### 5.4 Assumptions

- The client confirms, for each country, which authority registers
  veterinary products and which licences qualify a buyer or a seller,
  before the country catalogue is loaded.
- Sellers can provide their catalogue and stock in a spreadsheet with
  product, lot number, expiry date, quantity and price.
- Sellers deliver within their declared delivery zones and can collect
  cash on delivery.
- Buyers can make bank transfers to a seller's account and photograph
  or download the receipt.
- The client sets the subscription plans and their fees per country.
- Prescriptions are issued by licensed veterinarians outside the
  platform and uploaded as images or PDF files.

### 5.5 Dependencies

- Requirements must be approved by the client before design begins.
- The country catalogue must exist before sellers can list, because
  every listing references a registered catalogue product.
- The business rules in Exhibit #4, Section 6.12 (near-expiry window, minimum
  sellable shelf life, acceptance and payment windows, return window)
  must be signed off per country before UAT.
- Phase 2 payment methods depend on client approval and on agreements
  with payment providers in each country.

### 5.6 Constraints

- A buyer sees and buys only within its selected country marketplace.
- A product can be listed only if it is registered for sale in the
  shop's country and its batch is within the minimum sellable shelf
  life.
- Prescription-only products are sold to individual buyers only against
  an approved prescription; business-only products are sold only to
  verified business buyers with a qualifying licence.
- Cold-chain products are sold only by sellers that declare cold-chain
  delivery, to buyers that confirm cold-chain receiving.
- Personal data is collected with consent and processed under the data
  protection law of the user's country.
- Prices are held and shown in the country's currency, with two
  decimals for EGP, SAR and AED and three for KWD. No currency
  conversion is performed.

# 6. Functional Requirements

The functional requirements below are organized by module and trace to
the fifty-five use cases in Section 9. Each requirement states what the
system shall do, not how it is built. The requirements that carry the
most weight are the ones that make the market trustworthy rather than
merely large: country isolation (FR-10, FR-11), verification of buyers
and sellers (FR-16 to FR-35), batch-level expiry data (FR-41 to FR-47),
the eligibility check on restricted products (FR-75 to FR-77), and the
reservation that stops stock being sold twice (FR-74).

## 6.1 Accounts and Access

| ID | Requirement | Use Case |
|---|---|---|
| FR-01 | The system shall allow a buyer to register with an email address or mobile number and a password, and shall record acceptance of the terms of use and consent to the privacy notice of the buyer's country. | UC-02 |
| FR-02 | The system shall provide separate login entry points for buyers, sellers and platform staff, so that a buyer account can never reach a seller or admin screen and a seller account can never reach an admin screen. | UC-03 |
| FR-03 | The system shall require a one-time code, sent by email or SMS, at every login of seller and platform staff accounts. | UC-03 |
| FR-04 | The system shall lock an account after five consecutive failed login attempts, allow buyers and sellers to unlock it through a link sent to their registered contact, and require a Super Administrator to unlock platform staff accounts. | UC-03, UC-04 |
| FR-05 | The system shall allow any user to reset a forgotten password through a link or code that expires after 30 minutes. | UC-04 |
| FR-06 | The system shall restrict every screen, action and record to the roles assigned to it in Exhibit #2, to the user's own shop for seller staff, and to the assigned countries for platform staff. | All |
| FR-07 | The system shall end the session on log out and clear all session data from the device. | UC-05 |
| FR-08 | The system shall allow a buyer to edit its name, contact details and delivery addresses, pin each address on a map, and request deletion of its account. | UC-06 |

## 6.2 Country and Localization

| ID | Requirement | Use Case |
|---|---|---|
| FR-09 | The system shall ask every new visitor to choose a country (Egypt, Saudi Arabia, Kuwait or UAE) and a language (Arabic or English) before showing products, and shall remember the choice on the device and the account. | UC-01 |
| FR-10 | The system shall show a buyer only the shops, listings, deals and search results of the buyer's selected country. | UC-01, UC-23, UC-24 |
| FR-11 | The system shall empty the cart, after a warning, when a buyer changes country, and shall treat a business buyer verified in one country as unverified in any other country until it is verified there. | UC-01 |
| FR-12 | The system shall hold and display every price in the currency of its country, with two decimal places for EGP, SAR and AED and three for KWD, and shall never convert between currencies. | UC-26, UC-30 |
| FR-13 | The system shall display prices inclusive of VAT at the rate configured for the country (none for Kuwait) and show the VAT amount on order summaries and invoices. | UC-26, UC-30, UC-38 |
| FR-14 | The system shall provide every buyer and seller screen, email and notification in Arabic and English, with right-to-left layout for Arabic and Arabic product names where the catalogue holds them. | All |
| FR-15 | The system shall show dates and times, and measure every time window in Section 6.12, in the time zone of the order's country. | All |

## 6.3 Buyer Verification

| ID | Requirement | Use Case |
|---|---|---|
| FR-16 | The system shall ask a registering buyer to choose an account type, Business or Individual, and for a business, its business type (veterinary clinic, pharmacy, distributor, farm company, feed mill, other). | UC-02 |
| FR-17 | The system shall allow a business buyer to upload its commercial register, tax registration where the country requires one, the licence that authorizes it to trade or use veterinary products, and the identity document of the authorized person, each with its expiry date. | UC-07 |
| FR-18 | The system shall accept documents in PDF, JPG or PNG format up to 10 MB each and store them encrypted. | UC-07, UC-09, UC-32 |
| FR-19 | The system shall allow the Compliance Officer to approve or reject each document with a reason, and on approval to set the buyer's permissions: prescription-only products without a prescription, business-only products, and cold-chain receiving. | UC-08 |
| FR-20 | The system shall allow a business buyer that is not yet verified to browse and to buy non-restricted products only. | UC-07, UC-30 |
| FR-21 | The system shall notify the buyer of every verification decision and, on rejection, of what to correct. | UC-08 |
| FR-22 | The system shall remind a business buyer 30 days before any verification document expires and withdraw its restricted permissions on the expiry date until a renewed document is approved. | UC-07 |
| FR-23 | The system shall warn the Compliance Officer when a new business registration carries the same commercial register number as an existing buyer in the same country. | UC-08 |

## 6.4 Seller Onboarding and Subscription

| ID | Requirement | Use Case |
|---|---|---|
| FR-24 | The system shall allow a supplier to apply to open a shop in one country by entering its company details and uploading its commercial register, tax registration, the licence to store and sell veterinary products, and the licence of its responsible pharmacist or veterinarian. | UC-09 |
| FR-25 | The system shall allow the Compliance Officer to approve, reject or return a shop application with a request for more information. | UC-10 |
| FR-26 | The system shall hold each shop in exactly one country, with its own documents, listings, subscription and team, and shall allow one user to belong to several shops and switch between them. | UC-09, UC-13 |
| FR-27 | The system shall allow the Seller Owner to choose a subscription plan from the plans configured for the shop's country, monthly or annually. | UC-11 |
| FR-28 | The system shall show the platform's bank details and a unique payment reference for the subscription, and allow the Seller Owner to upload the transfer receipt. | UC-11 |
| FR-29 | The system shall allow the Platform Finance Officer to confirm or reject a subscription payment, and shall publish a shop only when its application is approved and its subscription is active. | UC-12 |
| FR-30 | The system shall remind the Seller Owner 14, 7 and 1 days before renewal, allow a grace period after expiry (default 14 days), and then hide the shop's listings while letting orders already placed run to completion. | UC-11, UC-12 |
| FR-31 | The system shall enforce the limits of the shop's plan on the number of active listings, active deals and team members. | UC-13, UC-17, UC-21 |
| FR-32 | The system shall allow the Seller Owner to invite team members by email, assign each one or more seller roles from Exhibit #2, and remove them. | UC-13 |
| FR-33 | The system shall allow the Seller Owner to maintain the shop's name, logo, description, location, working hours, delivery zones (areas or radius) with delivery fee and delivery time per zone, and minimum order value. | UC-14 |
| FR-34 | The system shall allow the Seller Owner to record the shop's bank accounts and to choose which payment methods the shop accepts: bank transfer, cash on delivery, or both. | UC-14 |
| FR-35 | The system shall allow the Seller Owner to declare whether the shop can deliver cold-chain products, and shall not allow a shop without that declaration to list them. | UC-14, UC-17 |

## 6.5 Catalogue, Listings and Stock

| ID | Requirement | Use Case |
|---|---|---|
| FR-36 | The system shall hold a master catalogue per country in which each product carries its Arabic and English names, active ingredients, form, strength, pack size, target species, category, manufacturer, registration number, registration expiry, prescription-only flag, business-only flag, storage condition and photos. | UC-15 |
| FR-37 | The system shall allow seller staff to request a new catalogue product with its registration evidence, and the Compliance Officer to approve it into the catalogue or reject it. | UC-16 |
| FR-38 | The system shall hide every listing of a catalogue product whose registration expires or is withdrawn in that country, and notify the affected sellers. | UC-15 |
| FR-39 | The system shall allow seller staff to list a catalogue product with the seller's SKU, price, minimum and maximum order quantity, and active status. | UC-17 |
| FR-40 | The system shall calculate a listing's available quantity as the sellable stock of its batches minus quantities reserved for open orders. | UC-17, UC-31 |
| FR-41 | The system shall allow warehouse staff to record a batch with lot number, manufacture date, expiry date, quantity and storage location. | UC-18 |
| FR-42 | The system shall reject a batch whose expiry date is earlier than its manufacture date or already past, and shall treat a batch below the minimum sellable shelf life as not sellable. | UC-18 |
| FR-43 | The system shall hold stock at batch level, so that two batches of the same product are never merged into one total. | UC-18 |
| FR-44 | The system shall allow seller staff to import batches and listings from an Excel or CSV template, show a validation preview with every error, and write nothing unless all rows pass. | UC-19 |
| FR-45 | The system shall allow warehouse staff to adjust a batch quantity only with a reason code, and record the user, time, old value and new value. | UC-18 |
| FR-46 | The system shall show on each listing the expiry date of the batch that FEFO will supply, so that the buyer sees the date it will receive. | UC-26 |
| FR-47 | The system shall show on the product page the seller, price, pack size, storage condition, prescription-only and business-only badges, registration number, the expiry date of the batch to be supplied, and delivery time to the buyer's address. | UC-26 |
| FR-48 | The system shall show, where several shops list the same catalogue product, every offer side by side with price, expiry date, delivery time and seller rating. | UC-26 |
| FR-49 | The system shall show "N left" on a listing whose available quantity is at or below the low-stock threshold. | UC-23, UC-26 |
| FR-50 | The system shall allow the Compliance Officer to hide a listing with a reason, which the seller sees. | UC-53 |

## 6.6 Near-Expiry Deals

| ID | Requirement | Use Case |
|---|---|---|
| FR-51 | The system shall scan every batch of every shop daily and flag each batch whose remaining shelf life is within the country's near-expiry window (default 180 days). | UC-20 |
| FR-52 | The system shall remind the shop's sales staff of every newly flagged batch that is not on a deal, with its quantity and its cost value where the seller recorded a cost. | UC-20, UC-49 |
| FR-53 | The system shall allow seller staff to post a flagged batch as a deal by setting the deal quantity and the deal price, and shall refuse a deal price above the regular price multiplied by the country's maximum deal ratio (default 90%). | UC-21 |
| FR-54 | The system shall tie each deal to its batch and show the buyer the lot number, the expiry date, the months remaining and the discount against the regular price. | UC-21, UC-26 |
| FR-55 | The system shall end a deal automatically when its batch is sold out or falls below the minimum sellable shelf life. | UC-20, UC-22 |
| FR-56 | The system shall allow seller staff to reprice a deal within the allowed ratio, change its quantity, or withdraw it. | UC-22 |
| FR-57 | The system shall present all deals of the country in a "Save before it expires" section, sorted by expiry date and then by delivery time, with filters by category, species and discount. | UC-23 |
| FR-58 | The system shall require the buyer to acknowledge the expiry date of every deal line at checkout. | UC-30 |
| FR-59 | The system shall mark a batch Expired on its expiry date, remove it from sale, and remind the seller to dispose of it under the country's rules. | UC-20 |

## 6.7 Discovery

| ID | Requirement | Use Case |
|---|---|---|
| FR-60 | The system shall show a home feed with category chips and the sections Recommended for you, Save before it expires, Trending, and Fast delivery near you. | UC-23 |
| FR-61 | The system shall search products by name, active ingredient, brand and species, and shops by name, in Arabic and English, tolerating minor spelling errors. | UC-24 |
| FR-62 | The system shall filter results by category, species, price, delivery time, deals only, in stock, prescription status and seller rating. | UC-24 |
| FR-63 | The system shall show a supplier list and a supplier page with profile, rating, delivery zones and listings. | UC-25 |
| FR-64 | The system shall show on a map the shops that deliver to the buyer's location. | UC-25 |
| FR-65 | The system shall use the buyer's delivery location to decide which shops deliver to it and at what fee and time. | UC-23, UC-30 |
| FR-66 | The system shall show guests and individual buyers the prices of non-restricted products, and show restricted products with a note of what is required to buy them. | UC-23, UC-26 |
| FR-67 | The system shall allow a buyer to save products and suppliers and receive deal alerts when a saved supplier posts a deal or a saved product's price drops, at a frequency the buyer chooses. | UC-27 |
| FR-68 | The system shall allow a buyer to describe its animals (species, number, purpose) and receive a suggested basket built only from listings in its country, which the buyer can edit before adding it to the cart. | UC-28 |
| FR-69 | The system shall label every suggestion as advice that does not replace a veterinarian, shall never bypass the eligibility check of FR-75, shall work with rules when no AI service is configured, and shall log every request. | UC-28 |

## 6.8 Cart, Checkout and Ordering

| ID | Requirement | Use Case |
|---|---|---|
| FR-70 | The system shall allow one cart to hold lines from several shops of the buyer's country, grouped by shop. | UC-29 |
| FR-71 | The system shall check each cart line against available quantity and each shop group against the shop's minimum order value. | UC-29 |
| FR-72 | The system shall ask at checkout for the delivery address and, per shop, the payment method from those the shop accepts, and show each shop's delivery fee and estimated delivery time. | UC-30 |
| FR-73 | The system shall create one order per shop, each with its own reference, status, payment and invoice. | UC-30 |
| FR-74 | The system shall reserve the ordered quantities atomically when the orders are placed, allocating batches by FEFO, so that no unit is ever reserved or sold twice. | UC-31 |
| FR-75 | The system shall check eligibility at checkout: a prescription-only line needs a verified business buyer with that permission or a prescription; a business-only line needs a verified business buyer with that permission; a cold-chain line needs the buyer's confirmation of cold-chain receiving. | UC-30, UC-32 |
| FR-76 | The system shall allow an individual buyer to upload a prescription for an order, with the veterinarian's name and licence number, the date, and the animal or herd it covers. | UC-32 |
| FR-77 | The system shall place an order that contains prescription-only lines on hold until the shop's Responsible Pharmacist approves the prescription, and cancel those lines if it is rejected. | UC-33 |
| FR-78 | The system shall allow seller staff to accept or decline an order with a reason within the acceptance window (default 24 hours), and cancel the order and release its stock automatically when the window passes. | UC-34 |
| FR-79 | The system shall allow seller staff to accept an order partially by reducing line quantities, and notify the buyer of the change. | UC-34 |
| FR-80 | The system shall move each order through the statuses Placed, Prescription Review, Accepted, Awaiting Payment, Paid, Dispatched, Delivered and Completed, with the exits Declined, Cancelled, Expired, Return Requested and Disputed. | UC-40 |
| FR-81 | The system shall notify the buyer and the shop at every status change. | UC-48 |
| FR-82 | The system shall allow a buyer to reorder the lines of a past order that are still available. | UC-40 |

## 6.9 Payment and Invoicing

| ID | Requirement | Use Case |
|---|---|---|
| FR-83 | The system shall offer bank transfer and cash on delivery as the only payment methods in Phase 1, limited per order to the methods the shop accepts. | UC-30 |
| FR-84 | The system shall show, once a bank transfer order is accepted, the shop's bank details, the amount and the order reference, and allow the buyer to upload the transfer receipt within the payment window (default 48 hours), after which the order expires and its stock is released. | UC-35 |
| FR-85 | The system shall remind the buyer before the payment window closes. | UC-35 |
| FR-86 | The system shall allow seller finance staff to confirm or reject a receipt with a reason within 24 hours, and allow the buyer to upload a corrected receipt once after a rejection. | UC-36 |
| FR-87 | The system shall release a cash-on-delivery order for dispatch on acceptance, and allow the seller to record the cash collected on delivery, flagging any difference from the order total. | UC-37 |
| FR-88 | The system shall apply a maximum cash-on-delivery order value per country and per shop, and withdraw cash on delivery from a buyer that has refused delivery more times than the country's limit. | UC-30, UC-37 |
| FR-89 | The system shall issue the invoice in the shop's name, with the shop's tax number and the VAT breakdown where applicable, when a bank transfer is confirmed or when cash is collected. | UC-38 |
| FR-90 | The system shall issue a credit note against the original invoice for every return or post-payment cancellation, and allow seller finance staff to record the refund reference. | UC-42, UC-44 |
| FR-91 | The system shall never receive, hold or transfer buyers' money; every payment goes from the buyer to the shop. | All |

## 6.10 Fulfilment and After-Sales

| ID | Requirement | Use Case |
|---|---|---|
| FR-92 | The system shall show warehouse staff a dispatch queue of paid bank transfer orders and accepted cash-on-delivery orders, oldest first. | UC-39 |
| FR-93 | The system shall produce a pick list with the FEFO batch of each line and require the lot number to be confirmed before dispatch. | UC-39 |
| FR-94 | The system shall require confirmation of cold-chain packing for cold-chain lines before dispatch. | UC-39 |
| FR-95 | The system shall record the driver or courier and any tracking reference at dispatch, deduct the stock from the batch, and notify the buyer. | UC-39 |
| FR-96 | The system shall show the buyer a status timeline and the estimated delivery time of each order. | UC-40 |
| FR-97 | The system shall record delivery when the buyer confirms it or when the seller records it with a delivery code given by the buyer, a photo or a signature. | UC-41 |
| FR-98 | The system shall complete an order automatically 3 days after delivery if no return or dispute is open. | UC-41 |
| FR-99 | The system shall allow the buyer to cancel an order before acceptance at no cost, and to request cancellation after acceptance and before dispatch, which the shop approves or refuses. | UC-42 |
| FR-100 | The system shall allow seller staff to cancel an accepted order with a reason, and count it in the shop's cancellation rate. | UC-42 |
| FR-101 | The system shall allow a buyer to request a return within the return window (default 7 days from delivery) with reason and photos, and shall accept returns of prescription-only and cold-chain products only for the reasons wrong item, damaged, defective or expired on arrival. | UC-43 |
| FR-102 | The system shall allow seller staff to approve a return with a refund or a replacement, or reject it with a reason, within 48 hours. | UC-44 |
| FR-103 | The system shall allow the buyer to open a dispute when a return is rejected, a seller does not respond within its window, or a delivery is disputed, and allow a Support Agent to mediate, record the outcome and issue a warning to the shop. | UC-45 |
| FR-104 | The system shall allow the buyer to rate the shop and each product from 1 to 5 and write a review once per completed order, and the shop to reply once. | UC-46 |
| FR-105 | The system shall show each shop's average rating, acceptance rate, on-time delivery rate and cancellation rate. | UC-25, UC-49 |

## 6.11 Communication and Seller Insight

| ID | Requirement | Use Case |
|---|---|---|
| FR-106 | The system shall allow a buyer and a shop to exchange messages about a product or an order, with attachments, and keep the thread on the record. | UC-47 |
| FR-107 | The system shall send notifications in the app and by email, and as push messages on the installed app, according to each user's preferences. | UC-48 |
| FR-108 | The system shall show the seller a dashboard of orders to accept, payments to confirm, orders to dispatch, near-expiry stock not on deal, active deals and sales, for the website and the app. | UC-49 |
| FR-109 | The system shall remind seller staff of orders close to automatic cancellation, unconfirmed receipts, near-expiry batches not on deal, low stock, document expiry and subscription renewal, each linked to the record that raised it. | UC-49 |
| FR-110 | The system shall allow seller staff to export reports of sales by product, deal sales, orders, payments received and stock by expiry, as PDF and Excel. | UC-50 |
| FR-111 | The system shall show the buyer a savings summary: the amount saved on deals and the units bought from near-expiry stock. | UC-40 |

## 6.12 Platform Administration and Business Rules

| ID | Requirement | Use Case |
|---|---|---|
| FR-112 | The system shall allow the Super Administrator to create, edit and deactivate platform staff accounts and assign roles and countries. | UC-51 |
| FR-113 | The system shall allow the Super Administrator to configure each country's currency, decimal places, VAT rate, time zone, languages, regulatory authorities and required document types. | UC-52 |
| FR-114 | The system shall hold the business rules of Exhibit #4 per country, and record every change with the user who made it and the Country Manager who approved it. | UC-52 |
| FR-115 | The system shall allow the Super Administrator to define subscription plans per country with name, fee, period and limits. | UC-52 |
| FR-116 | The system shall allow the Super Administrator to maintain reference data: categories, species, areas, reason codes and home-page banners per country. | UC-52 |
| FR-117 | The system shall allow the Compliance Officer to propose suspension of a shop, and the Country Manager to approve it; a suspended shop's listings are hidden and its open orders are cancelled or completed as the Country Manager decides, with buyers notified. | UC-53 |
| FR-118 | The system shall allow the Compliance Officer to suspend a buyer account for fraud or abuse, with a reason. | UC-53 |
| FR-119 | The system shall show a platform dashboard per country: orders and order value recorded, active shops and buyers, deals, verification backlog, subscription revenue, disputes and their age. | UC-54 |
| FR-120 | The system shall record in an append-only audit trail every verification decision, price and deal change, order status change, payment confirmation, rule change, moderation action and staff login, and allow it to be searched and exported. | UC-55 |
| FR-121 | The system shall run the daily jobs (expiry scan, reservation and payment-window expiry, document expiry, subscription renewal) and report any failure to the Super Administrator. | UC-20 |

| Business Rule | Default | Used by |
|---|---|---|
| Near-expiry window | 180 days | FR-51 |
| Minimum sellable shelf life | 30 days | FR-42, FR-55 |
| Maximum deal price ratio | 90% of regular price | FR-53 |
| Seller acceptance window | 24 hours | FR-78 |
| Bank transfer payment window | 48 hours after acceptance | FR-84 |
| Seller receipt confirmation window | 24 hours | FR-86 |
| Return window | 7 days after delivery | FR-101 |
| Seller response to return | 48 hours | FR-102 |
| Automatic completion | 3 days after delivery | FR-98 |
| Maximum COD order value | Set per country | FR-88 |
| Refused COD deliveries before COD is withdrawn | 2 | FR-88 |
| Subscription grace period | 14 days | FR-30 |
| Document expiry reminder | 30 days before | FR-22 |
| Low-stock threshold | 5 units | FR-49 |

*Exhibit #4: Business Rules and Their Defaults (configurable per country)*

As shown in Exhibit #4, every time limit in the marketplace is a rule
rather than a constant. The defaults are set so that stock is never held
for a buyer longer than about three days without payment, because a
reservation that never converts is stock that another buyer could not
buy. Each country can tighten or relax them without a code change.

# 7. Non-Functional Requirements

The non-functional requirements carry measurable targets and are
organized under the FURPS framework, with Security, Compatibility and
Legal Compliance as additional categories. A marketplace's largest risks
are trust and data integrity rather than raw scale, so the reliability,
security and compliance requirements carry the most weight. Where a
target applies only to production, it is marked Phase 2.

## 7.1 Functionality

| ID | Requirement |
|---|---|
| NFR-01 | All applications shall read and write one shared database, so that listings, reservations and stock never disagree. |
| NFR-02 | The buyer, seller and admin applications shall have separate login and session cookies, so that a session of one can never act in another. |
| NFR-03 | Every query that returns shops, listings, deals, orders or buyers shall be filtered by country, and automated tests shall prove that no record of one country is shown in another. |
| NFR-04 | Monetary values shall be stored as exact decimals with the currency's decimal places (three for KWD), never as floating-point numbers. |

## 7.2 Usability

| ID | Requirement |
|---|---|
| NFR-05 | The buyer website, buyer app, seller centre and seller app shall be fully usable in Arabic (right to left) and English. |
| NFR-06 | The buyer and seller apps shall be designed mobile first and be fully usable on a 360-pixel-wide screen; the websites shall adapt from 360 to 1,920 pixels. |
| NFR-07 | A new individual buyer shall be able to register and place a first order without help in under 10 minutes; a seller shall be able to post a deal from a flagged batch in under 2 minutes. |
| NFR-08 | Fields drawn from fixed lists (country, category, species, area, reason code, status) shall be dropdowns, not free text. |
| NFR-09 | Every reminder and notification shall link directly to the record that raised it. |
| NFR-10 | The interfaces shall meet WCAG 2.1 level AA for contrast, keyboard use and screen-reader labels. |
| NFR-11 | The apps shall follow the approved visual concept (Zoovita concept board): teal headers, cream background, coral for deals and urgency, rounded cards, and a floating bottom navigation bar. |

## 7.3 Reliability

| ID | Requirement |
|---|---|
| NFR-12 | The system shall reject any transaction that would produce a negative batch quantity, and no unit shall ever be reserved, sold or dispatched twice. |
| NFR-13 | Reservation at checkout shall be atomic: when two buyers order the last units of a listing at the same time, exactly one succeeds. |
| NFR-14 | No order, payment, invoice, stock movement or audit record shall be deleted; corrections shall be made by reversing entries that keep the original. |
| NFR-15 | Imported files shall pass validation before anything is written, and a failed import shall leave existing data unchanged. |
| NFR-16 | The daily jobs shall complete before 06:00 local time in each country, and a failed job shall be retried and reported. |

## 7.4 Performance

| ID | Requirement |
|---|---|
| NFR-17 | Pages shall load within 3 seconds on a 4G connection, and saves shall complete within 2 seconds, with 500 concurrent buyer sessions and 100 concurrent seller sessions per country (Phase 2 target: 5,000 and 500). |
| NFR-18 | Search results shall return within 1 second for a catalogue of 20,000 listings per country. |
| NFR-19 | A posted deal or listing shall appear to buyers within 1 minute. |
| NFR-20 | Seller and platform dashboards shall load within 5 seconds for 24 months of orders. |

## 7.5 Supportability

| ID | Requirement |
|---|---|
| NFR-21 | The production platform shall be available 99.5% of the time, 24 hours a day (Phase 2). |
| NFR-22 | The database shall be backed up daily and kept for 30 days, with recovery within 4 hours and no more than 24 hours of data lost (Phase 2 target: 1 hour of data lost). |
| NFR-23 | Business rules, subscription plans, reference data and roles shall be changed through admin screens, without code changes. |
| NFR-24 | A new country shall be activated by configuration (currency, VAT, time zone, regulators, catalogue, rules), without a schema change. |
| NFR-25 | Automated tests shall cover registration, eligibility, country isolation, reservation, order statuses, payment confirmation and returns, and shall run before every release. |

## 7.6 Security

| ID | Requirement |
|---|---|
| NFR-26 | All traffic shall use HTTPS with TLS 1.2 or higher. |
| NFR-27 | Passwords shall be stored only as salted hashes using a current algorithm (PBKDF2, bcrypt or Argon2). |
| NFR-28 | Verification documents, prescriptions and payment receipts shall be encrypted at rest and served only to the buyer, the shop concerned and the Compliance Officer, with every access logged. |
| NFR-29 | Sessions shall expire after 15 minutes of inactivity for platform staff and 30 minutes for seller staff; buyers may stay signed in on their own device for up to 30 days. |
| NFR-30 | The system shall be protected against the OWASP Top 10 risks and shall limit the rate of login, registration, search and messaging requests. |
| NFR-31 | The audit trail shall be append-only and tamper-evident, so that any change to a past entry is detectable. |
| NFR-32 | Production data shall be hosted in a region that satisfies the data residency rules of each country served (Phase 2 decision with the client). |

## 7.7 Compatibility

| ID | Requirement |
|---|---|
| NFR-33 | The websites shall support the latest two versions of Chrome, Safari, Edge and Firefox; the PWA apps shall install on Android 10+ and iOS 16+. |
| NFR-34 | Reports shall export to Excel (.xlsx) and PDF; stock imports shall accept Excel and CSV in UTF-8. |
| NFR-35 | Phone numbers shall be stored in international format, with the country code of the user's country. |

## 7.8 Legal Compliance

| ID | Requirement |
|---|---|
| NFR-36 | Personal data shall be collected with consent and processed under the law of the user's country: Egypt's Personal Data Protection Law No. 151 of 2020, Saudi Arabia's Personal Data Protection Law, the UAE's Federal Decree-Law No. 45 of 2021, and Kuwait's Data Privacy Protection Regulation. The client's legal adviser confirms the obligations before launch. |
| NFR-37 | Verification documents and prescriptions shall be retained for the period set per country (default 5 years after the account closes or the order completes) and then deleted. |
| NFR-38 | Terms of use shall state that the shop is the seller of record, responsible for the product, its registration, its dispensing against prescriptions, its invoice and its delivery. |

# 8. Use Case Diagram

Exhibit #5 groups the fifty-five use cases by the side of the market
that performs them. It is drawn as a flowchart because the Markdown
renderer has no native use-case notation: each actor on the left
connects to the group of use cases it performs, and the System actor
performs the scheduled and automatic use cases.

```mermaid
flowchart LR
  G([Guest]) --> D
  BB([Business Buyer]) --> A & D & O & P & F
  IB([Individual Buyer]) --> A & D & O & P & F
  SO([Seller Owner]) --> S
  SS([Seller Staff and Responsible Pharmacist]) --> C & O & P & F & I
  PS([Platform Staff]) --> V & M
  SY([System]) --> X

  subgraph A[Accounts and verification]
    UC01[UC-01 to UC-08]
  end
  subgraph S[Seller onboarding]
    UC09[UC-09 to UC-14]
  end
  subgraph C[Catalogue, stock and deals]
    UC15[UC-15 to UC-22]
  end
  subgraph D[Discovery]
    UC23[UC-23 to UC-28]
  end
  subgraph O[Ordering]
    UC29[UC-29 to UC-34]
  end
  subgraph P[Payment]
    UC35[UC-35 to UC-38]
  end
  subgraph F[Fulfilment and after-sales]
    UC39[UC-39 to UC-46]
  end
  subgraph I[Communication and insight]
    UC47[UC-47 to UC-50]
  end
  subgraph V[Verification and moderation]
    UC08b[UC-08, UC-10, UC-12, UC-15, UC-16, UC-45, UC-53]
  end
  subgraph M[Administration]
    UC51[UC-51 to UC-55]
  end
  subgraph X[Scheduled]
    UC20b[UC-20, UC-31, UC-38]
  end
```

*Exhibit #5: Use Case Diagram (grouped)*

As shown in Exhibit #5, buyers and sellers meet only in the ordering,
payment and fulfilment groups. Everything before that point exists to
decide who may meet: verification decides who may buy restricted
products, onboarding decides who may sell, and the catalogue decides
what may be sold in each country.

# 9. Use Cases

The fifty-five use cases below define how every user interacts with the
proposed solution. Every role in Exhibit #2 owns at least one use case,
and every functional requirement in Section 6 traces to at least one
use case. Each specification follows the same structure as the Theis
specification, with no more than two pre-conditions, and main flows
that name the screens, fields and buttons the user works with.

## 9.1 Use Case Summary

| ID | Use Case | Primary Actor | Application |
|---|---|---|---|
| UC-01 | Select Country and Language | Guest, Buyer | Buyer web and app |
| UC-02 | Register Buyer Account | Guest | Buyer web and app |
| UC-03 | Log In | All users | All |
| UC-04 | Reset Password or Unlock Account | All users | All |
| UC-05 | Log Out | All users | All |
| UC-06 | Manage Profile and Addresses | Buyer | Buyer web and app |
| UC-07 | Submit Business Verification Documents | Business Buyer | Buyer web and app |
| UC-08 | Review Buyer Verification | Compliance Officer | Admin console |
| UC-09 | Apply to Open a Shop | Seller Owner | Seller centre and app |
| UC-10 | Review Shop Application | Compliance Officer | Admin console |
| UC-11 | Choose and Pay Subscription | Seller Owner | Seller centre and app |
| UC-12 | Confirm Subscription Payment | Platform Finance Officer | Admin console |
| UC-13 | Manage Shop Team | Seller Owner | Seller centre |
| UC-14 | Manage Shop Profile, Delivery and Payment Settings | Seller Owner | Seller centre |
| UC-15 | Maintain Country Catalogue | Compliance Officer | Admin console |
| UC-16 | Request New Catalogue Product | Seller Sales Staff | Seller centre |
| UC-17 | Create or Edit Listing | Seller Sales Staff | Seller centre and app |
| UC-18 | Record Stock Batch | Seller Warehouse Staff | Seller centre and app |
| UC-19 | Import Stock from Spreadsheet | Seller Sales Staff | Seller centre |
| UC-20 | Run Daily Expiry Scan | System | All |
| UC-21 | Post Near-Expiry Deal | Seller Sales Staff | Seller centre and app |
| UC-22 | Manage Deal | Seller Sales Staff | Seller centre and app |
| UC-23 | Browse Home and Categories | Guest, Buyer | Buyer web and app |
| UC-24 | Search Products and Suppliers | Guest, Buyer | Buyer web and app |
| UC-25 | View Suppliers and Map | Guest, Buyer | Buyer web and app |
| UC-26 | View Product and Offers | Guest, Buyer | Buyer web and app |
| UC-27 | Save Favourites and Deal Alerts | Buyer | Buyer web and app |
| UC-28 | Request Order Suggestion | Buyer | Buyer web and app |
| UC-29 | Manage Cart | Buyer | Buyer web and app |
| UC-30 | Check Out and Place Orders | Buyer | Buyer web and app |
| UC-31 | Reserve Stock | System | All |
| UC-32 | Upload Prescription | Individual Buyer | Buyer web and app |
| UC-33 | Review Prescription | Responsible Pharmacist | Seller centre and app |
| UC-34 | Accept or Decline Order | Seller Sales Staff | Seller centre and app |
| UC-35 | Pay by Bank Transfer | Buyer | Buyer web and app |
| UC-36 | Confirm Bank Transfer | Seller Finance Staff | Seller centre and app |
| UC-37 | Record Cash on Delivery | Seller Warehouse Staff | Seller app |
| UC-38 | Issue Invoice | System | Seller centre |
| UC-39 | Dispatch Order | Seller Warehouse Staff | Seller centre and app |
| UC-40 | Track Orders | Buyer | Buyer web and app |
| UC-41 | Confirm Delivery | Buyer, Seller Warehouse Staff | All |
| UC-42 | Cancel Order | Buyer, Seller Sales Staff | All |
| UC-43 | Request Return | Buyer | Buyer web and app |
| UC-44 | Decide Return | Seller Sales Staff | Seller centre and app |
| UC-45 | Open and Resolve Dispute | Buyer, Support Agent | Buyer apps, admin console |
| UC-46 | Rate and Review | Buyer | Buyer web and app |
| UC-47 | Exchange Messages | Buyer, Seller Staff | All |
| UC-48 | Receive Notifications | All users | All |
| UC-49 | View Seller Dashboard and Reminders | Seller staff | Seller centre and app |
| UC-50 | Export Seller Reports | Seller Finance Staff | Seller centre |
| UC-51 | Manage Platform Staff | Super Administrator | Admin console |
| UC-52 | Configure Country, Rules and Plans | Super Administrator, Country Manager | Admin console |
| UC-53 | Moderate Listings and Accounts | Compliance Officer, Country Manager | Admin console |
| UC-54 | View Platform Dashboard | Country Manager | Admin console |
| UC-55 | Review Audit Trail | Super Administrator | Admin console |

*Exhibit #6: Use Case Summary*

## 9.2 Textual Use Case Specifications

#### UC-01 Select Country and Language

| Field | Detail |
|---|---|
| Primary Actor | Guest, Buyer |
| Trigger | The user opens the platform for the first time, or selects Country and currency in Account. |
| Pre-Conditions | None. |
| Post-Conditions | The country and language are set; only that country's marketplace is shown. |
| Relationships | Precedes UC-23 and UC-02. |
| Related FRs | FR-09, FR-10, FR-11 |

**Main Flow**

1. The system shows the Where do you buy? screen with Egypt, Saudi Arabia, Kuwait and United Arab Emirates, each with its currency, and the English / العربية switch.
2. The user selects a language and a country.
3. The user selects Continue.
4. The system stores the choice on the device and, if signed in, on the account.
5. The system opens the home feed of the selected country (UC-23).

**Alternative Flows**

- A1. The user changes country with items in the cart: the system warns that the cart will be emptied; on confirmation it empties the cart and switches.
- A2. A verified business buyer switches to another country: the system tells it that its verification applies only in its original country and that restricted products need verification in the new one.

#### UC-02 Register Buyer Account

| Field | Detail |
|---|---|
| Primary Actor | Guest |
| Trigger | The guest selects Create account. |
| Pre-Conditions | A country is selected (UC-01). |
| Post-Conditions | A buyer account exists in the selected country; business accounts are Pending Verification. |
| Relationships | «extend» UC-07 for business accounts. |
| Related FRs | FR-01, FR-16 |

**Main Flow**

1. The guest selects Account type: Business or Individual.
2. The guest enters Full name, Email or Mobile number, and Password; a business also selects Business type and enters Business name.
3. The guest ticks the Terms of use and Privacy notice boxes for the country.
4. The system sends a verification code to the email or mobile number.
5. The guest enters the code.
6. The system creates the account and signs the guest in; a business account opens the Verification documents screen (UC-07).

**Alternative Flows**

- A1. The email or mobile number is already registered: the system offers Log in or Reset password.
- A2. The code expires: the guest selects Resend code.

#### UC-03 Log In

| Field | Detail |
|---|---|
| Primary Actor | All users |
| Trigger | The user selects Log in on the buyer, seller or admin entry point. |
| Pre-Conditions | The user has an active account for that entry point. |
| Post-Conditions | The user is signed in with the permissions of its role. |
| Relationships | «include» UC-04 when locked. |
| Related FRs | FR-02, FR-03, FR-04 |

**Main Flow**

1. The user enters Email or Mobile number and Password.
2. The system verifies the credentials.
3. For seller and platform staff, the system sends a one-time code and the user enters it.
4. The system opens the role's home: the buyer home feed, the seller dashboard, or the admin dashboard.

**Alternative Flows**

- A1. Wrong credentials: the system shows a generic error and counts the attempt.
- A2. Fifth failed attempt: the system locks the account and continues with UC-04.
- A3. A buyer account tries the seller or admin entry point: the system refuses the login.
- A4. A seller staff user belongs to several shops: the system asks which shop to open.

#### UC-04 Reset Password or Unlock Account

| Field | Detail |
|---|---|
| Primary Actor | All users |
| Trigger | The user selects Forgot password, or the account is locked. |
| Pre-Conditions | The account exists. |
| Post-Conditions | The password is reset or the account is unlocked. |
| Relationships | Extends UC-03. |
| Related FRs | FR-04, FR-05 |

**Main Flow**

1. The user enters its Email or Mobile number.
2. The system sends a reset link or code valid for 30 minutes.
3. The user opens the link or enters the code and sets a New password.
4. The system resets the password, unlocks the account and records the event.

**Alternative Flows**

- A1. Platform staff account locked: the system tells the user to contact the Super Administrator, who unlocks it in UC-51.
- A2. Link expired: the user requests a new one.

#### UC-05 Log Out

| Field | Detail |
|---|---|
| Primary Actor | All users |
| Trigger | The user selects Log out, or the session times out. |
| Pre-Conditions | The user is signed in. |
| Post-Conditions | The session has ended and its data is cleared. |
| Relationships | None. |
| Related FRs | FR-07 |

**Main Flow**

1. The user selects Log out from the profile menu.
2. The system ends the session, clears session data on the device and opens the login screen.

**Alternative Flows**

- A1. Inactivity timeout: the system ends the session and shows a timeout message at the next action.

#### UC-06 Manage Profile and Addresses

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer opens Account and selects Personal information or Delivery addresses. |
| Pre-Conditions | The buyer is signed in. |
| Post-Conditions | The profile and addresses are updated. |
| Relationships | None. |
| Related FRs | FR-08 |

**Main Flow**

1. The buyer edits First name, Last name, Mobile number and, for a business, Business information.
2. The buyer selects Add address, enters Area (dropdown), Street, Building and Notes, and pins the location on the map.
3. The buyer selects Save.
4. The system validates and saves the changes.

**Alternative Flows**

- A1. Changing the mobile number: the system verifies the new number with a code before saving.
- A2. The buyer selects Delete my account: the system confirms, closes open carts, and schedules deletion after open orders complete, keeping records the law requires.

#### UC-07 Submit Business Verification Documents

| Field | Detail |
|---|---|
| Primary Actor | Business Buyer |
| Trigger | The business buyer completes registration or opens Verification documents. |
| Pre-Conditions | A business account exists in the country. |
| Post-Conditions | The documents are submitted and the account is Pending Review. |
| Relationships | Extends UC-02. Followed by UC-08. |
| Related FRs | FR-17, FR-18, FR-20, FR-22 |

**Main Flow**

1. The system lists the documents required for the business type in that country.
2. For each document, the buyer selects Upload, chooses the file, and enters Document number and Expiry date.
3. The buyer confirms whether it can receive cold-chain products.
4. The buyer selects Submit for review.
5. The system stores the files encrypted, sets the account to Pending Review, and tells the buyer that it can buy non-restricted products meanwhile.

**Alternative Flows**

- A1. File larger than 10 MB or of another type: the system rejects it and states the limits.
- A2. A document expires later: the system reminds the buyer 30 days before and withdraws restricted permissions on expiry until a renewal is approved.

#### UC-08 Review Buyer Verification

| Field | Detail |
|---|---|
| Primary Actor | Compliance Officer |
| Trigger | A buyer submits or renews verification documents. |
| Pre-Conditions | The buyer is Pending Review in the officer's country. |
| Post-Conditions | The buyer is Verified with permissions, or Rejected with reasons. |
| Relationships | Follows UC-07. |
| Related FRs | FR-19, FR-21, FR-23 |

**Main Flow**

1. The officer opens Buyers → Verification queue, sorted oldest first.
2. The officer opens a buyer and views each document beside the entered details.
3. For each document the officer selects Approve or Reject and, on rejection, a Reason (dropdown) and Comment.
4. The officer sets Permissions: Prescription-only without prescription, Business-only products, Cold-chain receiving.
5. The officer selects Save decision.
6. The system sets the status, records the decision in the audit trail, and notifies the buyer.

**Alternative Flows**

- A1. Duplicate commercial register number in the country: the system warns the officer, who links or rejects the registration.
- A2. Missing document: the officer selects Request more information and the buyer is notified.

#### UC-09 Apply to Open a Shop

| Field | Detail |
|---|---|
| Primary Actor | Seller Owner |
| Trigger | The user selects Open your seller shop. |
| Pre-Conditions | The user has a verified email and mobile number. |
| Post-Conditions | A shop application is Submitted for one country. |
| Relationships | Followed by UC-10 and UC-11. |
| Related FRs | FR-18, FR-24, FR-26 |

**Main Flow**

1. The user selects Country (dropdown) and enters Shop name, Legal company name, Commercial register number and Tax number.
2. The user uploads Commercial register, Tax registration, Licence to store and sell veterinary products, and Responsible pharmacist or veterinarian licence, each with Expiry date.
3. The user enters the Responsible pharmacist's name and licence number.
4. The user selects Submit application.
5. The system stores the documents encrypted, sets the application to Submitted and notifies the country's Compliance Officers.

**Alternative Flows**

- A1. The company already has a shop in that country: the system refuses a second application and offers to open the existing shop.
- A2. The company wants to sell in another country: the user submits a separate application for that country.

#### UC-10 Review Shop Application

| Field | Detail |
|---|---|
| Primary Actor | Compliance Officer |
| Trigger | A shop application is submitted. |
| Pre-Conditions | The application is Submitted in the officer's country. |
| Post-Conditions | The application is Approved, Rejected or Returned for information. |
| Relationships | Follows UC-09. |
| Related FRs | FR-25 |

**Main Flow**

1. The officer opens Sellers → Applications.
2. The officer reviews each document and checks the licence numbers against the authority's records outside the system.
3. The officer selects Approve, Reject with Reason, or Request information with Comment.
4. The system records the decision, notifies the Seller Owner and, on approval, opens the subscription step (UC-11).

**Alternative Flows**

- A1. The responsible pharmacist's licence is invalid: the officer rejects that document; the shop cannot list prescription-only products until a valid one is approved.

#### UC-11 Choose and Pay Subscription

| Field | Detail |
|---|---|
| Primary Actor | Seller Owner |
| Trigger | The application is approved, or a renewal is due. |
| Pre-Conditions | The shop application is Approved. |
| Post-Conditions | A subscription payment is submitted for confirmation. |
| Relationships | Followed by UC-12. |
| Related FRs | FR-27, FR-28, FR-30 |

**Main Flow**

1. The system shows the country's plans with fee, period and limits.
2. The owner selects a Plan and Monthly or Annual billing.
3. The system shows the platform's bank details, the amount and a Payment reference.
4. The owner makes the transfer outside the system and uploads the Transfer receipt.
5. The system sets the subscription to Awaiting Confirmation and notifies the Platform Finance Officer.

**Alternative Flows**

- A1. Renewal: the system reminds the owner 14, 7 and 1 days before expiry; after expiry the shop enters the grace period, then its listings are hidden until payment is confirmed.
- A2. Plan change: an upgrade applies on confirmation; a downgrade applies at the next renewal and the owner must first reduce listings to the new limit.

#### UC-12 Confirm Subscription Payment

| Field | Detail |
|---|---|
| Primary Actor | Platform Finance Officer |
| Trigger | A subscription receipt is uploaded. |
| Pre-Conditions | The subscription is Awaiting Confirmation. |
| Post-Conditions | The subscription is Active, or the receipt is rejected. |
| Relationships | Follows UC-11. |
| Related FRs | FR-29, FR-30 |

**Main Flow**

1. The officer opens Subscriptions → Payments to confirm.
2. The officer compares the receipt with the platform's bank statement.
3. The officer selects Confirm, or Reject with a Reason.
4. On confirmation, the system activates the subscription with its start and end dates, publishes the shop if it is approved, and notifies the owner.

**Alternative Flows**

- A1. Amount short: the officer rejects with reason Amount mismatch and the owner uploads a new receipt.

#### UC-13 Manage Shop Team

| Field | Detail |
|---|---|
| Primary Actor | Seller Owner |
| Trigger | The owner opens Team and roles. |
| Pre-Conditions | The shop exists. |
| Post-Conditions | The team and its roles are updated. |
| Relationships | None. |
| Related FRs | FR-26, FR-31, FR-32 |

**Main Flow**

1. The owner selects Invite member and enters Name and Email.
2. The owner ticks Roles: Sales, Warehouse, Finance, Responsible Pharmacist.
3. The system sends the invitation; the member accepts it and sets a password.
4. The owner can later change a member's roles or select Remove.

**Alternative Flows**

- A1. The plan's team limit is reached: the system refuses the invitation and shows the upgrade option.
- A2. The invited email already has an account: the shop is added to that account, which can switch between shops.

#### UC-14 Manage Shop Profile, Delivery and Payment Settings

| Field | Detail |
|---|---|
| Primary Actor | Seller Owner |
| Trigger | The owner opens Shop profile. |
| Pre-Conditions | The shop is approved. |
| Post-Conditions | The shop profile, delivery zones and payment settings are saved. |
| Relationships | None. |
| Related FRs | FR-33, FR-34, FR-35 |

**Main Flow**

1. The owner uploads a Logo and enters Description, Address (with map pin) and Working hours.
2. The owner adds Delivery zones: Area (dropdown) or Radius in km, with Delivery fee and Delivery time.
3. The owner sets Minimum order value.
4. The owner adds Bank accounts (bank, account name, IBAN) and ticks Accepted payment methods: Bank transfer, Cash on delivery.
5. The owner ticks Cold-chain delivery if the shop can deliver at 2 °C to 8 °C.
6. The system saves the settings and records changes to bank details in the audit trail.

**Alternative Flows**

- A1. No accepted payment method ticked: the system refuses to save.

#### UC-15 Maintain Country Catalogue

| Field | Detail |
|---|---|
| Primary Actor | Compliance Officer |
| Trigger | A product is registered, changed or withdrawn in the country, or a seller requests one (UC-16). |
| Pre-Conditions | The officer is assigned to the country. |
| Post-Conditions | The catalogue product is created, updated or withdrawn. |
| Relationships | None. |
| Related FRs | FR-36, FR-38 |

**Main Flow**

1. The officer opens Catalogue and selects Add product or an existing product.
2. The officer enters names in Arabic and English, Active ingredients, Form, Strength, Pack size, Species, Category, Manufacturer, Registration number, Registration expiry, Storage condition, and ticks Prescription-only and Business-only as registered.
3. The officer uploads product photos and selects Save.
4. The system saves the product and records the change.

**Alternative Flows**

- A1. Registration withdrawn or expired: the officer sets Status Withdrawn; the system hides all listings of the product and notifies their sellers.

#### UC-16 Request New Catalogue Product

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | The seller cannot find a product it wants to list. |
| Pre-Conditions | The shop is active. |
| Post-Conditions | A catalogue request is submitted. |
| Relationships | Followed by UC-15. |
| Related FRs | FR-37 |

**Main Flow**

1. The staff member selects Request a product and enters the product details.
2. The staff member uploads the Registration certificate for the country.
3. The system submits the request to the Compliance Officer.
4. On approval, the system adds the product to the catalogue and notifies the seller, which can list it (UC-17).

**Alternative Flows**

- A1. The product already exists under another name: the officer links the request to it and the seller is told.

#### UC-17 Create or Edit Listing

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | The staff member selects Add product or opens a listing. |
| Pre-Conditions | The shop is active. |
| Post-Conditions | The listing is saved and, if active with stock, visible to buyers. |
| Relationships | Uses stock from UC-18. |
| Related FRs | FR-31, FR-35, FR-39, FR-40 |

**Main Flow**

1. The staff member searches the country catalogue and selects the product.
2. The staff member enters Seller SKU, Price, Minimum order quantity and Maximum order quantity.
3. The staff member selects Active.
4. The system saves the listing and shows its available quantity from the shop's batches.

**Alternative Flows**

- A1. Plan listing limit reached: the system saves the listing as Inactive and shows the upgrade option.
- A2. Cold-chain product and the shop has not declared cold-chain delivery: the system refuses to activate it.
- A3. No sellable batch: the listing is saved but shown to buyers as Out of stock.

#### UC-18 Record Stock Batch

| Field | Detail |
|---|---|
| Primary Actor | Seller Warehouse Staff |
| Trigger | Stock arrives or is counted. |
| Pre-Conditions | The listing exists. |
| Post-Conditions | The batch is recorded and its quantity is available to sell. |
| Relationships | None. |
| Related FRs | FR-41, FR-42, FR-43, FR-45 |

**Main Flow**

1. The staff member opens the listing and selects Add batch, or scans the box barcode in the seller app.
2. The staff member enters Lot number, Manufacture date, Expiry date, Quantity and Storage location.
3. The system validates the dates and saves the batch as a separate record.
4. The system adds the quantity to the listing's available stock.

**Alternative Flows**

- A1. Expiry date before manufacture date or already past: the system refuses the batch.
- A2. Remaining shelf life below the minimum sellable shelf life: the system saves the batch as Not sellable.
- A3. Quantity correction: the staff member selects Adjust, enters New quantity and Reason (dropdown); the system records the old and new values.

#### UC-19 Import Stock from Spreadsheet

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | The seller has many products or batches to load. |
| Pre-Conditions | The shop is active. |
| Post-Conditions | Listings and batches are created or updated, or nothing changes. |
| Relationships | None. |
| Related FRs | FR-44 |

**Main Flow**

1. The staff member downloads the Excel template.
2. The staff member fills Registration number, SKU, Price, Lot, Manufacture date, Expiry date and Quantity, and uploads the file.
3. The system validates every row and shows a preview with counts of new, updated and rejected rows.
4. If every row is valid, the staff member selects Confirm import and the system writes all rows in one transaction.

**Alternative Flows**

- A1. Some rows have errors: the system lists each error by row and column and writes nothing until a corrected file is uploaded.

#### UC-20 Run Daily Expiry Scan

| Field | Detail |
|---|---|
| Primary Actor | System |
| Trigger | The scheduled time each night in each country. |
| Pre-Conditions | None. |
| Post-Conditions | Near-expiry batches are flagged, expired batches withdrawn, windows enforced, and sellers reminded. |
| Relationships | Feeds UC-21 and UC-49. |
| Related FRs | FR-51, FR-52, FR-55, FR-59, FR-121 |

**Main Flow**

1. The system calculates the remaining shelf life of every batch.
2. The system flags batches that have entered the near-expiry window.
3. The system ends deals whose batch has fallen below the minimum sellable shelf life, and marks batches past their expiry date as Expired.
4. The system expires orders whose acceptance or payment window has passed and releases their stock.
5. The system checks document and subscription expiry dates.
6. The system creates reminders for each shop and records the run.

**Alternative Flows**

- A1. The job fails: the system retries it and notifies the Super Administrator if it fails again.

#### UC-21 Post Near-Expiry Deal

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | The seller opens a near-expiry reminder or selects Post a near-expiry deal. |
| Pre-Conditions | The batch is flagged near-expiry and sellable. |
| Post-Conditions | A deal is live for the batch. |
| Relationships | Follows UC-20. |
| Related FRs | FR-31, FR-53, FR-54 |

**Main Flow**

1. The staff member selects the batch, or scans its barcode in the seller app.
2. The system shows the lot, expiry date, quantity on hand and regular price.
3. The staff member enters Deal quantity and Deal price; the system shows the discount.
4. The staff member selects Post deal.
5. The system validates the price against the maximum deal ratio, publishes the deal within one minute, and notifies buyers who saved the shop or the product.

**Alternative Flows**

- A1. Deal price above the allowed ratio: the system refuses and shows the highest price allowed.
- A2. Plan deal limit reached: the system refuses and shows the upgrade option.

#### UC-22 Manage Deal

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | The staff member opens Near-expiry deals. |
| Pre-Conditions | The deal is live. |
| Post-Conditions | The deal is repriced, resized or withdrawn. |
| Relationships | None. |
| Related FRs | FR-55, FR-56 |

**Main Flow**

1. The staff member opens a deal and sees its sales, remaining quantity and expiry.
2. The staff member changes Deal price or Deal quantity, or selects Withdraw.
3. The system validates and saves the change and records it in the audit trail.

**Alternative Flows**

- A1. Quantity reduced below what is reserved: the system refuses and shows the reserved quantity.

#### UC-23 Browse Home and Categories

| Field | Detail |
|---|---|
| Primary Actor | Guest, Buyer |
| Trigger | The user opens the home screen. |
| Pre-Conditions | A country is selected. |
| Post-Conditions | The user sees the country's feed for its delivery location. |
| Relationships | Leads to UC-26. |
| Related FRs | FR-10, FR-49, FR-57, FR-60, FR-65, FR-66 |

**Main Flow**

1. The system shows the delivery location pill, the category chips and the order assistant banner.
2. The system shows the sections Save before it expires, Recommended for you, Trending, and Fast delivery near you, limited to shops that deliver to the location.
3. The user selects a category chip; the system filters the feed.
4. The user selects a product card and the system opens it (UC-26).

**Alternative Flows**

- A1. No location set: the system asks for the location or offers to use the device's current location.
- A2. No shop delivers to the location: the system says so and shows shops that deliver nearest to it.

#### UC-24 Search Products and Suppliers

| Field | Detail |
|---|---|
| Primary Actor | Guest, Buyer |
| Trigger | The user types in the search bar. |
| Pre-Conditions | A country is selected. |
| Post-Conditions | Matching listings and shops of the country are shown. |
| Relationships | Leads to UC-26 or UC-25. |
| Related FRs | FR-10, FR-61, FR-62 |

**Main Flow**

1. The user enters a product name, active ingredient, brand, species or shop name in Arabic or English.
2. The system shows suggestions as the user types.
3. The user submits; the system shows results with Filters: Category, Species, Price, Delivery time, Deals only, In stock, Prescription status, Seller rating.
4. The user applies filters and sorts by Relevance, Price, Expiry or Delivery time.

**Alternative Flows**

- A1. No results: the system suggests close spellings and related categories.

#### UC-25 View Suppliers and Map

| Field | Detail |
|---|---|
| Primary Actor | Guest, Buyer |
| Trigger | The user selects Suppliers or Explore. |
| Pre-Conditions | A country is selected. |
| Post-Conditions | The user sees the shops that deliver to it. |
| Relationships | None. |
| Related FRs | FR-63, FR-64, FR-105 |

**Main Flow**

1. The system shows the supplier grid with logos and names, and the count of verified suppliers that deliver to the location.
2. The user switches between List and Map, and filters by shop type.
3. The user opens a shop page with rating, acceptance and on-time rates, delivery zones and listings.

**Alternative Flows**

- A1. Location permission refused: the map centres on the saved delivery address.

#### UC-26 View Product and Offers

| Field | Detail |
|---|---|
| Primary Actor | Guest, Buyer |
| Trigger | The user opens a product card. |
| Pre-Conditions | The listing is active in the user's country. |
| Post-Conditions | The user sees the product, the batch it will receive and every offer. |
| Relationships | Leads to UC-29. |
| Related FRs | FR-12, FR-13, FR-46, FR-47, FR-48, FR-49, FR-54, FR-66 |

**Main Flow**

1. The system shows the product photo, seller, rating, distance, delivery time, badges (Rx, Cold chain, category), lot, expiry date, pack size and registration.
2. For a deal, the system shows the near-expiry notice with the expiry date, months remaining and discount.
3. The system shows Other sellers of this product with price, expiry date, delivery time and rating.
4. The system shows how to pay: bank transfer or cash on delivery, to the seller.
5. The user sets Quantity and selects Add to cart (UC-29).

**Alternative Flows**

- A1. Restricted product and the user is a guest or individual buyer without permission: the system shows what is required (verification or prescription) instead of blocking the view.

#### UC-27 Save Favourites and Deal Alerts

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer taps the heart on a product or shop. |
| Pre-Conditions | The buyer is signed in. |
| Post-Conditions | The item is saved and alerts are set. |
| Relationships | None. |
| Related FRs | FR-67 |

**Main Flow**

1. The buyer taps the heart; the system saves the item to Saved.
2. The buyer opens Account → Deal alerts and chooses Frequency (instant, twice a day, daily).
3. The system notifies the buyer when a saved shop posts a deal or a saved product's price drops.

**Alternative Flows**

- A1. Saved product discontinued: the system marks it Unavailable in Saved.

#### UC-28 Request Order Suggestion

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer selects Suggest an order. |
| Pre-Conditions | The buyer is signed in. |
| Post-Conditions | A suggested basket is shown and optionally added to the cart. |
| Relationships | «extend» UC-29. |
| Related FRs | FR-68, FR-69 |

**Main Flow**

1. The buyer selects Species, enters Number of animals and Purpose (for example, broiler cycle, vaccination programme, monthly pet care), by typing or by voice.
2. The system builds a basket from in-stock listings in the country, preferring deals and nearby shops.
3. The system shows each suggested line with its reason and the note that the suggestion is advice and does not replace a veterinarian.
4. The buyer edits quantities, removes lines, and selects Add to cart.

**Alternative Flows**

- A1. A suggested line is prescription-only and the buyer has no permission: the line is marked Prescription needed and is added only if the buyer confirms it will upload one (UC-32).
- A2. AI service unavailable: the system uses rule-based suggestions.

#### UC-29 Manage Cart

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer adds a product or opens the Cart. |
| Pre-Conditions | A country is selected. |
| Post-Conditions | The cart holds valid lines grouped by shop. |
| Relationships | Leads to UC-30. |
| Related FRs | FR-70, FR-71 |

**Main Flow**

1. The system groups the cart lines by shop and shows each shop's subtotal, delivery fee and minimum order value.
2. The buyer changes quantities or removes lines.
3. The system rechecks availability and prices.
4. The buyer selects Checkout (UC-30).

**Alternative Flows**

- A1. A line exceeds available quantity: the system reduces it and tells the buyer.
- A2. A shop group is below its minimum order value: the system shows the shortfall and blocks checkout for that shop.

#### UC-30 Check Out and Place Orders

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer selects Checkout. |
| Pre-Conditions | The buyer is signed in. The cart holds at least one valid line. |
| Post-Conditions | One order per shop is Placed (or in Prescription Review), and its stock is reserved. |
| Relationships | «include» UC-31 at step 6. «extend» UC-32 at step 4. |
| Related FRs | FR-12, FR-13, FR-20, FR-58, FR-65, FR-72, FR-73, FR-75, FR-83, FR-88 |

**Main Flow**

1. The buyer confirms the Delivery address.
2. For each shop, the system shows items, delivery fee, delivery time and the Pay with options the shop accepts: Bank transfer, Cash on delivery.
3. The buyer selects a payment method for each shop.
4. The system checks eligibility of every line (prescription-only, business-only, cold chain) and asks for a prescription where needed (UC-32).
5. The buyer acknowledges the expiry date of every deal line and selects Place orders.
6. The system reserves the stock (UC-31) and creates one order per shop.
7. The system shows the order references and notifies each shop.

**Alternative Flows**

- A1. A line is restricted and the buyer is not eligible: the system removes the line or asks for a prescription.
- A2. Cash on delivery not allowed (above the maximum value or withdrawn from the buyer): the system offers bank transfer only.
- A3. Stock reserved by another buyer first: the system reduces the line and asks the buyer to confirm.

#### UC-31 Reserve Stock

| Field | Detail |
|---|---|
| Primary Actor | System |
| Trigger | The buyer places orders (UC-30). |
| Pre-Conditions | The listing is active with available quantity. |
| Post-Conditions | The ordered quantity is reserved against specific batches. |
| Relationships | Included by UC-30. |
| Related FRs | FR-40, FR-74 |

**Main Flow**

1. The system locks the listing's batch records.
2. The system confirms that available quantity covers each line.
3. The system reserves the quantity against batches in FEFO order (a deal line reserves its own batch), reduces available quantity, and releases the lock.
4. The system starts the acceptance window.

**Alternative Flows**

- A1. Insufficient quantity: the system reserves what remains and returns the shortfall to UC-30.
- A2. The order is declined, cancelled or expires: the system releases the reservation.

#### UC-32 Upload Prescription

| Field | Detail |
|---|---|
| Primary Actor | Individual Buyer |
| Trigger | The cart contains a prescription-only product and the buyer lacks the permission. |
| Pre-Conditions | The buyer is at checkout (UC-30). |
| Post-Conditions | A prescription is attached to the order. |
| Relationships | Extends UC-30. Followed by UC-33. |
| Related FRs | FR-18, FR-75, FR-76 |

**Main Flow**

1. The system asks for the prescription for the listed products.
2. The buyer uploads a photo or PDF and enters Veterinarian name, Veterinarian licence number, Date and Animal or herd.
3. The system stores the file encrypted and attaches it to the order.

**Alternative Flows**

- A1. The buyer has a saved prescription still valid for the same product: the buyer selects it instead.

#### UC-33 Review Prescription

| Field | Detail |
|---|---|
| Primary Actor | Responsible Pharmacist |
| Trigger | An order with a prescription arrives. |
| Pre-Conditions | The order is in Prescription Review. |
| Post-Conditions | The prescription is approved and the order goes to acceptance, or the prescription lines are cancelled. |
| Relationships | Follows UC-32. Precedes UC-34. |
| Related FRs | FR-77 |

**Main Flow**

1. The pharmacist opens Orders → Prescriptions to review.
2. The pharmacist views the prescription beside the order lines.
3. The pharmacist selects Approve, or Reject with a Reason.
4. The system records the decision and the pharmacist's name, and moves the order to Placed for acceptance.

**Alternative Flows**

- A1. Rejected: the system cancels the prescription lines, releases their stock, keeps the other lines, and notifies the buyer.

#### UC-34 Accept or Decline Order

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | An order is Placed. |
| Pre-Conditions | Any prescription is approved. |
| Post-Conditions | The order is Accepted (Awaiting Payment or ready to dispatch) or Declined. |
| Relationships | Precedes UC-35 or UC-39. |
| Related FRs | FR-78, FR-79 |

**Main Flow**

1. The staff member opens New orders and sees the buyer, its type and verification, the lines, the payment method and the time left to respond.
2. The staff member selects Accept.
3. The system moves a bank transfer order to Awaiting Payment and shows the buyer the shop's bank details (UC-35); it moves a cash-on-delivery order to the dispatch queue (UC-39).

**Alternative Flows**

- A1. Decline: the staff member selects a Reason; the system releases the stock and notifies the buyer.
- A2. Partial acceptance: the staff member reduces quantities; the system releases the difference and notifies the buyer.
- A3. The window passes: the system expires the order and counts it against the shop's acceptance rate.

#### UC-35 Pay by Bank Transfer

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | A bank transfer order is accepted. |
| Pre-Conditions | The order is Awaiting Payment. |
| Post-Conditions | A transfer receipt is uploaded. |
| Relationships | Followed by UC-36. |
| Related FRs | FR-84, FR-85 |

**Main Flow**

1. The system shows the shop's Bank, Account name, IBAN, the Amount and the Order reference, and the deadline.
2. The buyer makes the transfer outside the platform.
3. The buyer selects Upload transfer receipt and chooses the file.
4. The system attaches the receipt and notifies the shop's finance staff.

**Alternative Flows**

- A1. The deadline approaches: the system reminds the buyer.
- A2. The deadline passes without a receipt: the system expires the order, releases the stock and notifies both sides.

#### UC-36 Confirm Bank Transfer

| Field | Detail |
|---|---|
| Primary Actor | Seller Finance Staff |
| Trigger | A receipt is uploaded. |
| Pre-Conditions | The order has a receipt awaiting confirmation. |
| Post-Conditions | The order is Paid, or the receipt is rejected. |
| Relationships | Follows UC-35. «include» UC-38. |
| Related FRs | FR-86 |

**Main Flow**

1. The staff member opens Payments to confirm.
2. The staff member checks the shop's bank account for the amount and reference.
3. The staff member selects Confirm payment.
4. The system sets the order to Paid, issues the invoice (UC-38), adds the order to the dispatch queue and notifies the buyer.

**Alternative Flows**

- A1. Not received or wrong amount: the staff member selects Reject with a Reason; the buyer may upload a corrected receipt once.

#### UC-37 Record Cash on Delivery

| Field | Detail |
|---|---|
| Primary Actor | Seller Warehouse Staff |
| Trigger | The driver hands over a cash-on-delivery order. |
| Pre-Conditions | The order is Dispatched with payment method Cash on delivery. |
| Post-Conditions | The cash collected is recorded and the order is Paid and Delivered. |
| Relationships | «include» UC-38, UC-41. |
| Related FRs | FR-87, FR-88 |

**Main Flow**

1. The staff member opens the order in the seller app.
2. The staff member enters Cash collected and the buyer's Delivery code.
3. The system records the payment and the delivery, issues the invoice (UC-38) and notifies the buyer.

**Alternative Flows**

- A1. Amount differs from the total: the system flags the difference for the shop's finance staff.
- A2. The buyer refuses the delivery: the staff member selects Refused; the system cancels the order, returns the stock to the batch and counts the refusal against the buyer.

#### UC-38 Issue Invoice

| Field | Detail |
|---|---|
| Primary Actor | System |
| Trigger | A bank transfer is confirmed or cash is collected. |
| Pre-Conditions | The order is Paid. |
| Post-Conditions | An invoice exists in the shop's name and is available to both sides. |
| Relationships | Included by UC-36 and UC-37. |
| Related FRs | FR-13, FR-89 |

**Main Flow**

1. The system numbers the invoice in the shop's sequence.
2. The system fills the shop's legal name and tax number, the buyer, the lines with lot numbers, the VAT breakdown where applicable, and the payment method.
3. The system makes the invoice available as PDF in the buyer's order and the seller centre.

**Alternative Flows**

- A1. Kuwait order: the invoice carries no VAT lines.

#### UC-39 Dispatch Order

| Field | Detail |
|---|---|
| Primary Actor | Seller Warehouse Staff |
| Trigger | The order enters the dispatch queue. |
| Pre-Conditions | The order is Paid (bank transfer) or Accepted (cash on delivery). |
| Post-Conditions | The order is Dispatched and the stock is deducted. |
| Relationships | None. |
| Related FRs | FR-92, FR-93, FR-94, FR-95 |

**Main Flow**

1. The staff member opens Dispatch and selects the oldest order.
2. The system shows the pick list with the FEFO batch and location of each line.
3. The staff member picks each line and confirms its Lot number by typing or scanning.
4. For cold-chain lines, the staff member ticks Packed in cold chain.
5. The staff member enters Driver or courier and Tracking reference, and selects Dispatch.
6. The system deducts the stock from the batches, sets the order to Dispatched and notifies the buyer.

**Alternative Flows**

- A1. Scanned lot differs from the allocated lot: the system refuses unless the scanned batch has the same or later expiry and enough stock, in which case it reallocates and records the change.

#### UC-40 Track Orders

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer opens Profile → Current orders or Past orders. |
| Pre-Conditions | The buyer is signed in. |
| Post-Conditions | The buyer sees each order's status and next step. |
| Relationships | Leads to UC-35, UC-41, UC-42, UC-43. |
| Related FRs | FR-80, FR-82, FR-96, FR-111 |

**Main Flow**

1. The system shows the savings summary and the Current orders and Past orders tabs.
2. Each order card shows the shop, reference, total, a progress bar (Placed, Seller accepted, Payment, Delivered) and the next step.
3. The buyer opens an order to see lines, lots, payment, invoice, delivery estimate and messages.

**Alternative Flows**

- A1. Past order: the buyer selects Reorder; the system adds the still-available lines to the cart.

#### UC-41 Confirm Delivery

| Field | Detail |
|---|---|
| Primary Actor | Buyer, Seller Warehouse Staff |
| Trigger | The order arrives. |
| Pre-Conditions | The order is Dispatched. |
| Post-Conditions | The order is Delivered. |
| Relationships | Included by UC-37. |
| Related FRs | FR-97, FR-98 |

**Main Flow**

1. The buyer selects Confirm delivery, or gives the driver its Delivery code.
2. The system sets the order to Delivered and starts the return window.
3. After 3 days with no return or dispute, the system sets the order to Completed and invites a review (UC-46).

**Alternative Flows**

- A1. The buyer did not receive the order but it is marked delivered: the buyer opens a dispute (UC-45).

#### UC-42 Cancel Order

| Field | Detail |
|---|---|
| Primary Actor | Buyer, Seller Sales Staff |
| Trigger | Either side selects Cancel order. |
| Pre-Conditions | The order is not yet Dispatched. |
| Post-Conditions | The order or its lines are Cancelled and the stock is released. |
| Relationships | None. |
| Related FRs | FR-90, FR-99, FR-100 |

**Main Flow**

1. The buyer selects Cancel order before the shop accepts it.
2. The system cancels the order, releases the stock and notifies the shop.

**Alternative Flows**

- A1. After acceptance: the buyer selects Request cancellation; the shop approves or refuses it.
- A2. The shop cancels: the staff member selects a Reason; the system cancels, releases the stock and counts it in the cancellation rate.
- A3. Already paid by bank transfer: the system issues a credit note and asks the shop's finance staff to record the refund reference.

#### UC-43 Request Return

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The buyer selects Request return on a delivered order. |
| Pre-Conditions | The order is Delivered and within the return window. |
| Post-Conditions | A return request is open. |
| Relationships | Followed by UC-44. |
| Related FRs | FR-101 |

**Main Flow**

1. The buyer selects the lines and quantities to return.
2. The buyer selects a Reason (wrong item, damaged, defective, expired on arrival, no longer needed) and uploads Photos.
3. The buyer selects Refund or Replacement.
4. The system opens the return and notifies the shop.

**Alternative Flows**

- A1. Prescription-only or cold-chain line with reason No longer needed: the system refuses the line and explains the rule.

#### UC-44 Decide Return

| Field | Detail |
|---|---|
| Primary Actor | Seller Sales Staff |
| Trigger | A return request arrives. |
| Pre-Conditions | The return is open. |
| Post-Conditions | The return is Approved (refund or replacement) or Rejected. |
| Relationships | May lead to UC-45. |
| Related FRs | FR-90, FR-102 |

**Main Flow**

1. The staff member reviews the lines, reason and photos.
2. The staff member selects Approve with Refund or Replacement and arranges collection, or Reject with a Reason.
3. On a refund, the system issues a credit note and the finance staff records the Refund reference.
4. The system notifies the buyer.

**Alternative Flows**

- A1. No decision within 48 hours: the buyer may open a dispute (UC-45).
- A2. Returned goods received: the warehouse staff records whether each unit returns to its batch or is written off.

#### UC-45 Open and Resolve Dispute

| Field | Detail |
|---|---|
| Primary Actor | Buyer, Support Agent |
| Trigger | A return is rejected, a shop does not respond, or a delivery is disputed. |
| Pre-Conditions | The order is within 30 days of delivery. |
| Post-Conditions | The dispute is resolved with a recorded outcome. |
| Relationships | Follows UC-44 or UC-41. |
| Related FRs | FR-103 |

**Main Flow**

1. The buyer selects Open dispute and describes the problem with evidence.
2. The system notifies the shop and assigns the dispute to a Support Agent of the country.
3. The agent reviews the order, messages and evidence and asks both sides for information in the dispute thread.
4. The agent records the Outcome (in favour of buyer, in favour of shop, shared) and the agreed action.
5. The system notifies both sides and, where the shop is at fault, records a warning on the shop.

**Alternative Flows**

- A1. The shop does not respond within 48 hours: the agent decides on the evidence available.

#### UC-46 Rate and Review

| Field | Detail |
|---|---|
| Primary Actor | Buyer |
| Trigger | The order is Completed. |
| Pre-Conditions | The buyer has not reviewed this order. |
| Post-Conditions | The rating and review are published after moderation. |
| Relationships | None. |
| Related FRs | FR-104 |

**Main Flow**

1. The buyer rates the shop and each product from 1 to 5 stars and writes an optional Review.
2. The system publishes the review and updates the averages.
3. The shop may reply once.

**Alternative Flows**

- A1. The review contains abusive or personal content: the Compliance Officer hides it.

#### UC-47 Exchange Messages

| Field | Detail |
|---|---|
| Primary Actor | Buyer, Seller Staff |
| Trigger | A user selects Message seller or replies to a message. |
| Pre-Conditions | Both parties are in the same country marketplace. |
| Post-Conditions | The message is delivered and kept on the record. |
| Relationships | None. |
| Related FRs | FR-106 |

**Main Flow**

1. The buyer selects Message seller on a product or an order.
2. The buyer writes the message and may attach a file.
3. The system delivers it to the shop and notifies its sales staff.
4. The staff member replies in the same thread.

**Alternative Flows**

- A1. Abuse reported: the system flags the thread for the Support Agent.

#### UC-48 Receive Notifications

| Field | Detail |
|---|---|
| Primary Actor | All users |
| Trigger | An event the user follows occurs. |
| Pre-Conditions | The user has an account. |
| Post-Conditions | The user is notified by its chosen channels. |
| Relationships | Triggered by most use cases. |
| Related FRs | FR-81, FR-107 |

**Main Flow**

1. The system creates the notification with a link to the record.
2. The system sends it in the app, by email and, on an installed app, as a push message, according to the user's preferences.
3. The user opens it and the system marks it read.

**Alternative Flows**

- A1. The user turned a channel off: the system uses the remaining channels; order and payment notifications always appear in the app.

#### UC-49 View Seller Dashboard and Reminders

| Field | Detail |
|---|---|
| Primary Actor | Seller staff |
| Trigger | The staff member opens the seller centre or the seller app. |
| Pre-Conditions | The staff member is signed in to a shop. |
| Post-Conditions | The staff member sees the shop's work and performance. |
| Relationships | Leads to UC-21, UC-34, UC-36, UC-39. |
| Related FRs | FR-52, FR-105, FR-108, FR-109 |

**Main Flow**

1. The system shows tiles for Orders to accept, Transfers to confirm, Batches expiring within the near-expiry window, and Sales.
2. The system shows Orders needing action and Expiring soon, not on deal, each with its action button.
3. The system shows reminders with what the data shows and what to do, filtered to the staff member's roles.
4. The staff member selects an item and the system opens the record.

**Alternative Flows**

- A1. The staff member selects Remind me later or Mark as done on a reminder.

#### UC-50 Export Seller Reports

| Field | Detail |
|---|---|
| Primary Actor | Seller Finance Staff |
| Trigger | The staff member opens Reports. |
| Pre-Conditions | The shop has at least one order. |
| Post-Conditions | The report is downloaded. |
| Relationships | None. |
| Related FRs | FR-110 |

**Main Flow**

1. The staff member selects a Report (sales by product, deal sales, orders, payments received, stock by expiry) and a Date range.
2. The staff member selects PDF or Excel.
3. The system generates the file in the shop's currency and language.

**Alternative Flows**

- A1. No data in the range: the system says so and generates nothing.

#### UC-51 Manage Platform Staff

| Field | Detail |
|---|---|
| Primary Actor | Super Administrator |
| Trigger | A staff member joins, changes role or leaves. |
| Pre-Conditions | The Super Administrator is signed in. |
| Post-Conditions | The staff account is created, changed, unlocked or deactivated. |
| Relationships | None. |
| Related FRs | FR-112 |

**Main Flow**

1. The administrator opens Staff and selects Add or an existing account.
2. The administrator enters Name, Email and Mobile, and selects Roles and Countries.
3. The administrator selects Save; the system sends the invitation and records the change.

**Alternative Flows**

- A1. Deactivate: the system ends the account's sessions and keeps its history.
- A2. Unlock: the administrator selects Unlock on a locked account.

#### UC-52 Configure Country, Rules and Plans

| Field | Detail |
|---|---|
| Primary Actor | Super Administrator, Country Manager |
| Trigger | A country, rule, plan or reference list needs to change. |
| Pre-Conditions | The user holds the role for that country. |
| Post-Conditions | The configuration is changed and recorded. |
| Relationships | None. |
| Related FRs | FR-113, FR-114, FR-115, FR-116 |

**Main Flow**

1. The Super Administrator opens Countries and edits Currency, Decimal places, VAT rate, Time zone, Languages, Regulators and Required documents.
2. The Super Administrator opens Business rules, changes a value and enters a Reason.
3. The Country Manager approves the rule change; the system applies it and records both users.
4. The Super Administrator maintains Plans (name, fee, period, limits) and Reference data (categories, species, areas, reason codes, banners).

**Alternative Flows**

- A1. The Country Manager rejects a rule change: the old value stays.

#### UC-53 Moderate Listings and Accounts

| Field | Detail |
|---|---|
| Primary Actor | Compliance Officer, Country Manager |
| Trigger | A listing, shop or buyer breaks the rules, or is reported. |
| Pre-Conditions | The officer is assigned to the country. |
| Post-Conditions | The listing is hidden, or the account is suspended, with reasons recorded. |
| Relationships | None. |
| Related FRs | FR-50, FR-117, FR-118 |

**Main Flow**

1. The officer opens the reported listing, shop or buyer.
2. For a listing, the officer selects Hide with a Reason; the seller is notified.
3. For a shop, the officer selects Propose suspension with a Reason; the Country Manager approves it and chooses whether open orders are cancelled or completed.
4. For a buyer, the officer selects Suspend with a Reason.
5. The system applies the action, notifies the affected users and records it.

**Alternative Flows**

- A1. Reinstate: the officer selects Reinstate with a comment once the issue is fixed.

#### UC-54 View Platform Dashboard

| Field | Detail |
|---|---|
| Primary Actor | Country Manager |
| Trigger | The manager opens the admin console. |
| Pre-Conditions | The manager is signed in. |
| Post-Conditions | The manager sees the country's marketplace health. |
| Relationships | None. |
| Related FRs | FR-119 |

**Main Flow**

1. The system shows, for the country and period selected: orders and order value recorded, active shops and buyers, live deals and deal sales, verification backlog by age, subscription revenue, and open disputes by age.
2. The manager selects a figure and the system opens the list behind it.

**Alternative Flows**

- A1. The Super Administrator selects All countries: the system shows each country side by side in its own currency.

#### UC-55 Review Audit Trail

| Field | Detail |
|---|---|
| Primary Actor | Super Administrator |
| Trigger | An investigation or review is needed. |
| Pre-Conditions | The user is signed in. |
| Post-Conditions | The relevant audit entries are shown or exported. |
| Relationships | None. |
| Related FRs | FR-120 |

**Main Flow**

1. The administrator opens Audit trail.
2. The administrator filters by Country, User, Action, Record and Date range.
3. The system shows each entry with user, action, record, old value, new value and time.
4. The administrator selects Export.

**Alternative Flows**

- A1. The integrity check finds a modified entry: the system marks the break and alerts the administrator.

# 10. Activity Diagrams

The four activity diagrams below follow the paths that carry the most
risk: who may sell, how an order turns into money and delivery, how
short-dated stock reaches a buyer, and how a sale that goes wrong is
corrected.

## 10.1 Seller Onboarding

```mermaid
flowchart TD
  A[Supplier applies to open a shop in one country] --> B[Uploads licences and responsible pharmacist licence]
  B --> C{Compliance Officer review}
  C -- Information missing --> B
  C -- Rejected --> R[Applicant notified with reasons]
  C -- Approved --> D[Owner chooses subscription plan]
  D --> E[Owner transfers fee and uploads receipt]
  E --> F{Platform Finance confirms?}
  F -- No --> E
  F -- Yes --> G[Shop published]
  G --> H[Owner sets delivery zones, bank details, team]
  H --> I[Staff list products and record batches]
```

*Exhibit #7: Seller Onboarding*

As shown in Exhibit #7, a shop becomes visible only after two separate
checks: the Compliance Officer confirms that it may sell, and the
Platform Finance Officer confirms that it has paid. Neither check can be
skipped, because a shop that buyers can see is a shop the platform has
vouched for.

## 10.2 Order, Payment and Delivery

```mermaid
flowchart TD
  A[Buyer checks out a multi-seller cart] --> B[System splits cart into one order per shop]
  B --> C{Eligible for every line?}
  C -- Prescription needed --> P[Buyer uploads prescription]
  P --> Q{Responsible Pharmacist approves?}
  Q -- No --> X[Prescription lines cancelled]
  Q -- Yes --> D
  C -- Yes --> D[Stock reserved by FEFO]
  D --> E{Shop accepts within 24 h?}
  E -- No / Declined --> Z[Order ends, stock released]
  E -- Yes --> F{Payment method}
  F -- Bank transfer --> G[Buyer transfers and uploads receipt within 48 h]
  G --> H{Shop confirms transfer?}
  H -- No receipt --> Z
  H -- Yes --> I[Invoice issued, order Paid]
  F -- Cash on delivery --> J[Order released for dispatch]
  I --> K[Shop dispatches FEFO batch]
  J --> K
  K --> L[Delivered; cash recorded for COD]
  L --> M[Completed after 3 days]
```

*Exhibit #8: Order, Payment and Delivery*

As shown in Exhibit #8, the platform never touches the money, yet it
controls every point at which a reservation could be held without
payment. The acceptance window and the payment window together cap that
hold at about three days, after which the stock returns to the market.

## 10.3 Near-Expiry Deal

```mermaid
flowchart TD
  A[Daily scan of every batch] --> B{Within near-expiry window?}
  B -- No --> A
  B -- Yes --> C[Seller reminded with quantity and value]
  C --> D{Seller posts deal?}
  D -- No --> E[Reminder repeats; batch keeps regular price]
  D -- Yes --> F{Price within max deal ratio?}
  F -- No --> D
  F -- Yes --> G[Deal live in Save before it expires]
  G --> H[Buyers who saved shop or product alerted]
  H --> I{Sold out before minimum shelf life?}
  I -- Yes --> J[Deal ends: value recovered]
  I -- No --> K[Deal ends; batch expires and is withdrawn]
```

*Exhibit #9: Near-Expiry Deal*

As shown in Exhibit #9, the decision to discount stays with the seller,
but the system makes sure the seller is asked early and repeatedly. The
loss is no longer recognized only once it is irreversible.

## 10.4 Returns and Disputes

```mermaid
flowchart TD
  A[Buyer requests return within 7 days] --> B{Rx or cold-chain line?}
  B -- Yes, reason not a defect --> R[Line refused under return rule]
  B -- No, or defect --> C{Shop decides within 48 h}
  C -- Approve refund --> D[Credit note issued; shop records refund]
  C -- Approve replacement --> E[Replacement dispatched]
  C -- Reject or no answer --> F[Buyer may open dispute]
  F --> G[Support Agent mediates]
  G --> H[Outcome recorded; warning to shop if at fault]
```

*Exhibit #10: Returns and Disputes*

As shown in Exhibit #10, every correction is attached to the original
order and invoice, so a refund never becomes a second, unrelated
transaction, and the platform's role in a dispute is to record and
mediate rather than to pay.

# 11. Data Models

## 11.1 Data Flow Diagram

```mermaid
flowchart LR
  BUY([Buyer]) -- registration, documents, orders, receipts, prescriptions --> P1((Zoovita platform))
  P1 -- catalogue, deals, order status, invoices --> BUY
  SEL([Seller shop]) -- listings, batches, deals, acceptances, confirmations --> P1
  P1 -- orders, prescriptions, receipts, reminders --> SEL
  ADM([Platform staff]) -- verification decisions, rules, plans, moderation --> P1
  P1 -- queues, dashboards, audit trail --> ADM
  REG([National regulators]) -. registration lists, checked outside the system .-> ADM
  BANK([Banks]) -. transfers between buyer and seller, outside the system .-> BUY
  BANK -. confirms receipt to .-> SEL
```

*Exhibit #11: Context Data Flow Diagram*

As shown in Exhibit #11, the platform sits between buyers and sellers
for information but not for money or goods. Transfers move from the
buyer's bank to the seller's bank, and goods move from the seller's
warehouse to the buyer, outside the system. What the platform holds is
the record that both sides rely on: what was offered, what was ordered,
what was confirmed and what was delivered. National regulators remain
outside the system in Phase 1; their registration lists reach the
platform through the Compliance Officer.

## 11.2 Entity Relationship Diagram

```mermaid
erDiagram
  COUNTRY ||--o{ SHOP : hosts
  COUNTRY ||--o{ BUYER : hosts
  COUNTRY ||--o{ CATALOGUE_PRODUCT : registers
  COUNTRY ||--o{ BUSINESS_RULE : configures
  COUNTRY ||--o{ SUBSCRIPTION_PLAN : offers
  USER ||--o{ SHOP_MEMBER : "belongs to"
  SHOP ||--o{ SHOP_MEMBER : employs
  SHOP ||--o{ SHOP_DOCUMENT : submits
  SHOP ||--o{ SUBSCRIPTION : pays
  SUBSCRIPTION_PLAN ||--o{ SUBSCRIPTION : "is chosen in"
  SHOP ||--o{ DELIVERY_ZONE : serves
  SHOP ||--o{ LISTING : offers
  CATALOGUE_PRODUCT ||--o{ LISTING : "is listed as"
  LISTING ||--o{ BATCH : "is stocked by"
  BATCH ||--o| DEAL : "may be sold as"
  USER ||--o| BUYER : "acts as"
  BUYER ||--o{ BUYER_DOCUMENT : submits
  BUYER ||--o{ ADDRESS : has
  BUYER ||--o{ CART_LINE : holds
  BUYER ||--o{ ORDER : places
  SHOP ||--o{ ORDER : receives
  ORDER ||--|{ ORDER_LINE : contains
  ORDER_LINE }o--|| LISTING : for
  ORDER_LINE ||--|{ RESERVATION : "is allocated by"
  RESERVATION }o--|| BATCH : draws
  ORDER ||--o| PRESCRIPTION : "is supported by"
  ORDER ||--o{ PAYMENT : "is paid by"
  ORDER ||--o| INVOICE : "is billed by"
  INVOICE ||--o{ CREDIT_NOTE : "is corrected by"
  ORDER ||--o{ RETURN_REQUEST : "may have"
  ORDER ||--o| DISPUTE : "may have"
  ORDER ||--o| REVIEW : "may have"
  ORDER ||--o{ MESSAGE : discusses
  USER ||--o{ AUDIT_LOG : "is recorded in"
```

*Exhibit #12: Entity Relationship Diagram*

As shown in Exhibit #12, COUNTRY sits at the root of every branch, which
is what makes country isolation a property of the data rather than a
filter that a screen might forget. SHOP and BUYER each belong to one
country, and an ORDER joins one buyer to one shop, so an order can never
cross a border. RESERVATION links each order line to the specific
batches it draws from, which is what allows the system to prove that no
unit was sold twice and to show the buyer the lot it will receive.

| Entity | Purpose | Key Attributes | Related FRs |
|---|---|---|---|
| COUNTRY | A country marketplace | Country_ID, Name, Currency, Decimal_Places, VAT_Rate, Time_Zone, Is_Active | FR-09 to FR-15, FR-113 |
| USER | Any login | User_ID, Email, Mobile, Password_Hash, Language, Is_Locked, Two_Step_Enabled | FR-01 to FR-08 |
| BUYER | A buyer account in one country | Buyer_ID, User_ID, Country_ID, Type (Business/Individual), Business_Type, Commercial_Register_No, Status, Rx_Permission, Business_Only_Permission, Cold_Chain_Receiving, COD_Allowed, Consent_Date | FR-16 to FR-23, FR-88 |
| BUYER_DOCUMENT | A verification document | Document_ID, Buyer_ID, Type, Number, File_Ref (encrypted), Expiry_Date, Review_Status, Reviewed_By | FR-17 to FR-22 |
| ADDRESS | A delivery address | Address_ID, Buyer_ID, Area_ID, Street, Building, Latitude, Longitude | FR-08, FR-65 |
| SHOP | One seller in one country | Shop_ID, Country_ID, Legal_Name, Commercial_Register_No, Tax_No, Status, Cold_Chain_Delivery, Accepts_Bank_Transfer, Accepts_COD, Min_Order_Value, Rating | FR-24 to FR-35 |
| SHOP_MEMBER | A user's roles in a shop | Shop_ID, User_ID, Roles, Is_Responsible_Pharmacist | FR-26, FR-32 |
| SHOP_DOCUMENT | A seller licence or registration | Document_ID, Shop_ID, Type, Number, File_Ref (encrypted), Expiry_Date, Review_Status | FR-24, FR-25 |
| DELIVERY_ZONE | Where and how a shop delivers | Zone_ID, Shop_ID, Area_ID or Radius_Km, Fee, Delivery_Time | FR-33, FR-65 |
| SUBSCRIPTION_PLAN | A plan offered in a country | Plan_ID, Country_ID, Name, Fee, Period, Listing_Limit, Deal_Limit, Team_Limit | FR-27, FR-115 |
| SUBSCRIPTION | A shop's paid plan | Subscription_ID, Shop_ID, Plan_ID, Start_Date, End_Date, Status, Receipt_Ref, Confirmed_By | FR-28 to FR-31 |
| CATALOGUE_PRODUCT | A registered product in a country | Product_ID, Country_ID, Name_EN, Name_AR, Active_Ingredients, Form, Strength, Pack_Size, Species, Category_ID, Registration_No, Registration_Expiry, Rx_Only, Business_Only, Storage_Condition, Status | FR-36 to FR-38 |
| LISTING | A shop's offer of a product | Listing_ID, Shop_ID, Product_ID, SKU, Price, Min_Qty, Max_Qty, Is_Active | FR-39, FR-40, FR-50 |
| BATCH | Stock of one lot | Batch_ID, Listing_ID, Lot_No, Manufacture_Date, Expiry_Date, Qty_On_Hand, Qty_Reserved, Location, Status | FR-41 to FR-46, FR-51, FR-59 |
| DEAL | A near-expiry batch on offer | Deal_ID, Batch_ID, Deal_Qty, Deal_Price, Status, Posted_By, Posted_Date | FR-53 to FR-58 |
| CART_LINE | A line in a buyer's cart | Cart_Line_ID, Buyer_ID, Listing_ID, Deal_ID, Qty | FR-70, FR-71 |
| ORDER | One order to one shop | Order_ID, Reference, Buyer_ID, Shop_ID, Country_ID, Status, Payment_Method, Subtotal, Delivery_Fee, VAT, Total, Accept_By, Pay_By, Address_ID | FR-72 to FR-82 |
| ORDER_LINE | One product in an order | Order_Line_ID, Order_ID, Listing_ID, Deal_ID, Qty, Unit_Price, Cancelled_Qty | FR-73, FR-79 |
| RESERVATION | Allocation of a line to a batch | Reservation_ID, Order_Line_ID, Batch_ID, Qty, Status | FR-74, FR-93 |
| PRESCRIPTION | A prescription supporting an order | Prescription_ID, Buyer_ID, Order_ID, File_Ref (encrypted), Vet_Name, Vet_Licence_No, Issue_Date, Animal, Decision, Reviewed_By | FR-76, FR-77 |
| PAYMENT | A bank transfer or cash collection | Payment_ID, Order_ID, Method, Amount, Receipt_Ref, Status, Confirmed_By, Confirmed_Date | FR-83 to FR-88 |
| INVOICE | The shop's invoice to the buyer | Invoice_ID, Order_ID, Shop_ID, Number, VAT_Amount, Total, Issued_Date, Credited_Amount | FR-89 |
| CREDIT_NOTE | A credit against an invoice | Credit_Note_ID, Invoice_ID, Amount, Reason, Refund_Reference, Issued_By | FR-90 |
| RETURN_REQUEST | A buyer's return | Return_ID, Order_ID, Reason, Resolution, Status, Decided_By | FR-101, FR-102 |
| DISPUTE | A mediated disagreement | Dispute_ID, Order_ID, Opened_By, Agent_ID, Outcome, Action, Closed_Date | FR-103 |
| REVIEW | A rating of a shop and products | Review_ID, Order_ID, Shop_Rating, Text, Shop_Reply, Is_Hidden | FR-104, FR-105 |
| MESSAGE | A buyer-shop message | Message_ID, Thread_ID, Sender_ID, Order_ID or Listing_ID, Body, Attachment_Ref | FR-106 |
| NOTIFICATION | A notification to a user | Notification_ID, User_ID, Type, Record_Ref, Channels, Read_Date | FR-107 |
| REMINDER | A data-based reminder for a shop | Reminder_ID, Shop_ID, Kind, Record_Ref, Status, Snoozed_Until | FR-52, FR-109 |
| BUSINESS_RULE | A configurable rule and its history | Rule_ID, Country_ID, Name, Value, Changed_By, Approved_By, Changed_Date | FR-114 |
| AUDIT_LOG | Tamper-evident record of actions | Log_ID, User_ID, Country_ID, Action, Record_Ref, Old_Value, New_Value, Timestamp, Hash | FR-120 |

*Exhibit #13: Entities of the Proposed System*

As shown in Exhibit #13, most entities sit on the path from
CATALOGUE_PRODUCT to ORDER. LISTING, BATCH, DEAL, RESERVATION and
ORDER_LINE form a chain that records every decision a unit of stock
passes through between its registration and its sale, and PAYMENT,
INVOICE, CREDIT_NOTE, RETURN_REQUEST and DISPUTE extend the chain past
the sale. The data model therefore captures not only what was sold, but
by whom, from which lot, under which permission, and how it was paid.

# 12. Phase 2: Future Plans

Phase 1 proves that the marketplace works. Phase 2 makes it a business
that can launch, country by country, with real money moving through
real accounts. The items below are planned, not committed: each one
needs the client's approval, and the payment items need the approval of
payment providers and, in some countries, regulators.

| Area | Phase 2 Plan | Why it waits for Phase 2 |
|---|---|---|
| Local payment methods | Card payments (Visa, Mastercard), mada (Saudi Arabia), KNET (Kuwait), Apple Pay, InstaPay and Fawry (Egypt), and wallet options, through a payment provider that settles directly into each seller's account | Requires client approval first. Each method changes who touches the money and may require licensing, provider contracts and PCI DSS scope |
| Native mobile apps | Native iOS and Android apps for buyers and sellers, with push notifications, camera barcode scanning and offline browsing of the catalogue | The PWA proves the screens; native apps follow once the flows are stable |
| Production platform | PostgreSQL with replicas, object storage for documents, cloud hosting in the region, CDN, monitoring, automated backups, load testing to NFR-17 Phase 2 targets | Prototype runs on one machine with SQLite |
| Data residency and compliance | Hosting and data transfer arrangements per country; security penetration test; privacy impact assessment | Depends on the hosting decision and legal advice per country |
| Tax e-invoicing | Integration with national e-invoicing systems where sellers require it (for example, ZATCA in Saudi Arabia and the Egyptian Tax Authority's e-invoice system) | Each integration is country-specific and seller-specific |
| Seller ERP integration | Import and sync of catalogue, stock and orders with sellers' ERPs (for example, Odoo) through APIs | Phase 1 uses spreadsheet import |
| Regulator data | Automatic checks of product registrations and licences against regulator data where an API or published list is available | Phase 1 checks are manual by the Compliance Officer |
| Delivery partners | Integration with courier companies for booking, tracking and cash collection | Phase 1 sellers deliver with their own drivers |
| Messaging channels | SMS and WhatsApp notifications and one-time codes | Phase 1 uses email and in-app |
| Order assistant | AI-assisted suggestions with usage limits and monitoring | Phase 1 is rule-based with optional AI |
| Seller growth tools | Sponsored listings, promotions, coupons, loyalty stamps and referral rewards | Revenue options beyond subscriptions need client approval |
| Seller analytics | Demand insight and purchase planning from marketplace sales, building on the Theis forecasting module | Needs Phase 1 sales history |
| New countries | Bahrain, Oman, Qatar or others, activated by configuration (NFR-24) | Each needs its regulators, documents, VAT and catalogue |

*Exhibit #14: Phase 2 Roadmap*

As shown in Exhibit #14, the largest Phase 2 decision is the payment
model. Phase 1 deliberately keeps the platform outside the flow of
money, which keeps it simple to launch and free of payment licensing.
Adding cards and local methods is the single change that most improves
the buyer's experience, but it also changes the platform's legal
position. It is therefore placed behind an explicit client approval
rather than assumed.

# 13. Conclusion

This specification defines a marketplace for a market that already has
the stock and the buyers but lacks the place where they meet. Suppliers
in Egypt, Saudi Arabia, Kuwait and the United Arab Emirates each sell
into the customers they already reach, and the stock those customers do
not need ages in the warehouse until it is destroyed. Buyers, from
clinics and farms to individual pet owners, see only the suppliers they
already know. The proposed solution supplies the meeting point.

Zoovita turns that meeting point into a controlled market at three
levels. At the level of the country, it isolates each marketplace so
that a buyer sees only products registered and sold where it lives, in
its own currency. At the level of the participant, it verifies every
seller and every business buyer, and it limits prescription-only and
business-only products to those entitled to buy them. At the level of
the unit of stock, it records every batch with its lot and expiry date,
reserves it so it cannot be sold twice, and offers it as a deal while it
still has value. The buyer pays the seller directly, by bank transfer
or cash on delivery, and the platform earns from subscriptions rather
than from holding anyone's money.

The specification is deliberately bounded. It covers fifty-five use
cases for thirteen user roles, one hundred and twenty-one functional
requirements and thirty-eight non-functional requirements, across a
website and an app for each side of the market. It stops short of card
payments, delivery operations, cross-border trade and tax e-invoicing,
each of which is placed in Phase 2 with the reason it waits.

Theis showed that one importer pays three times for the same inventory
error. Zoovita extends the same answer to the whole market: surplus is
seen before it expires, offered to buyers who can use it, and sold
rather than destroyed. The requirements in this document are therefore
complete enough to proceed, once the client approves them, to the
design and build of the Phase 1 prototype.
