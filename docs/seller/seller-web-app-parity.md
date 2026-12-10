# Seller Web ↔ Seller App Parity

> **Last confirmed in sync:** 2026-12-10
> **Scope:** Egoola Seller Web (`egoola-web`, `src/app/(seller)/seller/**`) vs.
> Egoola Seller App (`egoola-seller`, Flutter, `lib/features/**`).
> **Verified by:** route-by-route diff + two independent screen-level audits
> (fields, filters, actions — not just "does a screen exist"), plus live checks
> against this server's real endpoints. UI obviously differs between a web
> page and a native app; this document tracks *functional* parity only.

This file exists so a later audit can tell, at a glance, whether web and app
have drifted apart again — what was true as of the date above, what gaps were
found, and how each was closed. When you next compare the two clients, update
the "Last confirmed in sync" date and append a new dated entry under
[History](#history) rather than editing the sections above it away.

## How to re-run this audit

1. Diff every page under `egoola-web/src/app/(seller)/seller/**/page.tsx`
   against every `GoRoute` in `egoola-seller/lib/core/router/app_router.dart`.
   A missing route is an instant gap.
2. For every route that exists on both sides, read the actual screen source
   on both sides (not just route presence) and compare: every filter/search
   field, every displayed data field, every user action (create/edit/delete/
   submit/cancel/retry/status-transition), empty states, error states, and
   any web-only bulk action or secondary dialog.
3. Verify field names and shapes against this server's real JSON responses
   (`curl` the endpoint with a seller JWT) rather than trusting either
   client's type definitions alone — they can both drift from the server.

## Features confirmed at parity (2026-12-10)

| Feature | Seller Web | Seller App | Notes |
|---|---|---|---|
| Dashboard / Home | `/seller` | `/home` | Overview stats, wallet tiles, recent orders, shortcuts — see [History](#history), item 5 |
| Listings (products) | `/seller/listings`, `/[id]`, `/[id]/edit`, `/new` | `/listings` + same | Full create/edit form, SKU editor, price tiers, specs, resubmit-on-rejection flow |
| Gigs | `/seller/gigs`, `/[id]`, `/[id]/edit`, `/new` | `/gigs` + same | Packages editor (5 price types), discount handling, resubmit flow |
| Job board & bidding | `/seller/jobs`, `/[id]`, `/[id]/bid`, `/mine`; `/seller/bids`, `/[id]`, `/[id]/edit` | `/jobs` + same; `/bids` + same | App adds job→bids cross-link and a My-bids search/filter that web doesn't have (app-only extra, not a gap) |
| Orders | `/seller/orders`, `/[id]`, `/gigs` | `/orders` + same | Status moves (accept/reject/ship/deliver, reason on reject), full payment-attempt history, "Mark as paid" |
| Payments | `/seller/payments`, `/[id]` | `/payments`, `/payments/:id` | List filters (status chips, search, date range) and detail layout (payment info, order summary, status history) match field-for-field |
| Wallet & payouts | `/seller/wallet` | `/wallet` | Tiles, commission rate, payout request (amount/notes/attachment), commission ledger |
| Profile & password | `/seller/profile`, `/seller/password` | `/profile`, `/profile/password` | Document rules (NID always-one, verified-lock, replace semantics), resubmit flow |
| Reviews | `/seller/reviews` | `/reviews` | Catalog-type tag, reply-status tag, order #, tappable listing link, reply form |
| Seller Guide | `/seller/guide`, `/[slug]` | `/guide`, `/guide/:slug` | 7 bilingual (EN/বাংলা) topics; in-reader topic switcher + Previous/Next on app (web's equivalent is a persistent left sub-nav) |
| Messages / Chat | `/seller/messages`, `/[roomId]` | `/messages`, `/messages/:roomId` | Inbox, room (text/image/file/video), cursor pagination, socket live updates, seller-only reply restriction |

## Gaps found and how they were closed

All of the following were found during the 2026-12-10 audit and fixed the same
day, before the "in sync" date above was set.

| # | Gap | Fix |
|---|---|---|
| 1 | Seller App had no Payments section at all | Added `lib/features/payments/{domain,data,presentation}/**` — list + detail screens mirroring `src/app/(seller)/seller/payments/**`, wired into the router and nav drawer |
| 2 | Seller App's order detail had no "Mark as paid" action | Added `canMarkPaid()` (mirrors web's `canMarkPaid`/`RETRYABLE_PAYMENT_STATUSES`) and `OrdersRepository.setPaid()` → `POST /seller/orders/{id}/payment-status/`, plus the button + inline error in `order_detail_screen.dart` |
| 3 | Seller App's order detail showed only the current/latest payment, not every attempt | Added `SellerOrder.payments` (the full array) to `order.dart`; `order_detail_screen.dart` now renders one card per payment attempt, each with its own status and history timeline |
| 4 | Seller App's review cards were missing the Gig/Product tag, the "You replied"/"Needs your reply" tag, the order number, and a tappable link to the listing | Added `Review.listingCatalogType`/`isGig`/`answeredBySeller` to `review.dart`; `review_card.dart` now renders all four |
| 5 | Seller App's dashboard had no wallet figures and no recent-orders list (web shows both) | Added `dashboardWalletProvider` / `recentOrdersProvider` to `dashboard_controller.dart`; `home_screen.dart` now shows wallet tiles and a recent-orders list |
| 6 | Seller App's Guide had no way to switch topics or move prev/next while reading (web keeps a persistent sub-nav visible) | Added a horizontal topic-switcher row and Previous/Next buttons to `guide_topic_screen.dart` |

Everything in this table was verified with `flutter analyze` (clean on
`lib/`) and against this server's live endpoints. It was **not** verified by
running the Seller App on a simulator/emulator — this development machine's
Xcode/Android toolchain was incomplete at the time, so the fix was confirmed
at the code and API-contract level, not by visually operating the running
app. Re-verify on a device if that matters for your change.

## History

- **2026-12-10** — Full parity audit (route-level + two screen-level
  sub-audits). Found and closed gaps #1–6 above. Confirmed in sync.
