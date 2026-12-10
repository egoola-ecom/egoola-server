# Buyer Web ↔ Buyer App Parity

> **Last confirmed in sync:** 2026-12-10
> **Scope:** Egoola Buyer Web (`egoola-web`, `src/app/(buyer)/buyer/**`) vs.
> Egoola Buyer App (`egoola-app`, Flutter, `lib/features/**`).
> **Verified by:** route-by-route diff + two independent screen-level audits
> (fields, filters, actions — not just "does a screen exist"), plus live checks
> against this server's real endpoints. UI obviously differs between a web
> page and a native app; this document tracks *functional* parity only.

This file exists so a later audit can tell, at a glance, whether web and app
have drifted apart again — what was true as of the date above, what gaps were
found, and how each was closed (or deliberately deferred). When you next
compare the two clients, update the "Last confirmed in sync" date and append a
new dated entry under [History](#history) rather than editing the sections
above it away.

## How to re-run this audit

1. Diff every page under `egoola-web/src/app/(buyer)/buyer/**/page.tsx`
   against every `GoRoute` in `egoola-app/lib/core/router/app_router.dart`.
   A missing route is an instant gap.
2. For every route that exists on both sides, read the actual screen source
   on both sides (not just route presence) and compare: every filter/search
   field, every displayed data field, every user action (add-to-cart/hire/
   bid/review/cancel/retry-payment/etc.), empty states, error states, and any
   web-only or app-only extra.
3. Verify field/query-param names and shapes against this server's real JSON
   responses (`curl` the endpoint with a buyer JWT) rather than trusting
   either client's type definitions alone — they can both drift from the
   server.

## Features confirmed at parity (2026-12-10)

| Feature | Buyer Web | Buyer App | Notes |
|---|---|---|---|
| Home / landing | `/buyer` | `/` (home) | District/thana filter, banner carousel, quick product-type links, search, category grid, Top Seller/Buyer strips, gig feed — all present both sides |
| Categories & browsing | `/buyer/categories`, `/category/[id]`, `/products`, `/products/[type]`, `/services` | `category/:categoryId`, `category-nav/:categoryId`, `products/:sectionId`, `search` | Full filter/sort/geo parity — see [History](#history), item 1 |
| Product / Gig detail | `/buyer/product/[id]`, `/buyer/service/[id]` | `listing/:listingId`, `service/:listingId` | Gallery, variant/package selection, price tiers, specs, favourite toggle, seller link, real Share — see item 5 |
| Seller public profile | `/buyer/seller/[id]` | `seller/:sellerId` | App additionally shows an inline products/gigs tab (superset, not a gap) |
| Cart & Checkout | `/buyer/cart`, `/buyer/checkout` | `/cart`, `checkout` | Per-(type,seller) carts, stepper, clear-cart, address selection, payment-gateway selection + redirect handling — see item 2 |
| Addresses | `/buyer/addresses` | `/addresses` | Full Country→State→City→Thana cascade (any country) — see item 3 |
| Favourites / wishlist | `/buyer/favourites` | `favourites` | All/Products/Services split, app additionally has an explicit per-row delete (superset, not a gap) |
| Static / info pages | `/buyer/{about-us,privacy-policy,refund-policy,terms,help,get-service,sell-service,create-account}` | 8 screens under `lib/features/static_pages/**` | Real content both sides — see item 4 |
| Orders | `/buyer/orders`, `/[id]` | `/orders/:orderId` | List filters, detail fields, payment block, status timeline, cancel-with-reason, write-once review prompt, Pay-now/retry — see item 2 |
| Jobs & Hiring | `/buyer/jobs`, `/new`, `/[id]`, `/[id]/edit` | `/jobs`, `post`, `:jobId`, `:jobId/edit`, `form`, `view` | Job post/edit, budget builder, status filters, bid viewing/accepting, lifecycle actions — all at parity |
| Messaging | `/buyer/messages`, `/[roomId]` | `/messages`, `:roomId` | Inbox, message types (text/image/file/video), live socket updates, unread badge (both sides now — see item 6) |
| Reviews | inline on order detail | inline on order detail (`_ReviewBlock`) | Write-once review from a delivered order, "already reviewed" state, seller/admin reply display — identical both sides |
| Profile & Auth | `/buyer/profile`, `/buyer/create-account`, sign-in/up | `profile`, `profile/sign-in`, `sign-in`, `sign-up`, `forgot-password`, `change-password` | Profile fields, avatar upload, password change, sign-in at parity; sign-up fields now match — see item 7 |
| Notifications | — (app-only) | `notifications` | App-only feature, backed by mock data (not a parity gap — see [Deferred](#deferred-not-fixed-this-pass)) |

## Gaps found and how they were closed

All of the following were found during the 2026-12-10 audit and fixed the
same day, before the "in sync" date above was set.

| # | Gap | Fix |
|---|---|---|
| 1 | Buyer App's catalog browsing (category, product-type, search) had only a 3-way client-side sort and "Load more" — no price range, stock filter, gig rate-type/delivery/urgent filters, or geo filter, unlike web's full filter sidebar + 5-way server-side ordering | Extended `ProductQuery`/`GigQuery` (`lib/features/catalog/domain/*.dart`) with `inStock`/`priceMin`/`priceMax`/`country`/`state`/`city`/`thana`/`ordering`/`priceType`/`deliveryDaysMax`/`urgent`; added `CatalogFilterBar`/`_FilterSheet` (`lib/features/catalog/presentation/widgets/catalog_filter_sheet.dart`) wired into `category_listing_screen.dart`, `product_section_screen.dart`, `search_screen.dart`. Pagination stays "Load more" (infinite scroll) rather than a numbered pager — a deliberate UI choice, not a functional gap (same server pages consumed) |
| 2 | Buyer App's checkout always used `gateways.first` silently (no selection UI, no `redirect_url` handling for online gateways); and had no way to retry payment on a due/failed order (web has both) | Added gateway radio list + `redirect_url` launch (via `url_launcher`) to `checkout_screen.dart`; added `Order.canPayNow`, `OrdersRepository.payOrder()` → `POST /buyer/orders/{id}/pay/`, a shared `pay_now_dialog.dart`, and a "Pay now" action on both `order_detail_screen.dart` and `orders_screen.dart` |
| 3 | Buyer App's address form was Bangladesh-only (district/thana), unlike web's full Country→State→City→Thana cascade | Added `FullGeographyRepository` + `GeoCascadeSelect` (`lib/features/address/**`); `address_form_screen.dart` now sends real `country`/`state`/`city`/`thana` ids from an independent cascade |
| 4 | Buyer App's footer linked all 8 static/info pages (About Us, Privacy Policy, Refund Policy, Terms, Help, Get Service, Sell Service, Create Account) to a "coming soon" stub — none existed | Added 8 real screens under `lib/features/static_pages/presentation/**` (shared `info_page_scaffold.dart`; Get Service/Sell Service/Create Account open web's embedded video externally via `url_launcher`, since Flutter has no first-party inline YouTube embed), registered as public routes, footer rewired |
| 5 | Buyer App's Share buttons (listing card + detail) only showed a "coming soon" SnackBar | Added `share_plus` dependency; `_share()` in `listing_card.dart` and `listing_detail_screen.dart` now opens the native OS share sheet with the listing's title + its real web URL (`{buyerWebBaseUrl}/buyer/product/{id}` or `/buyer/service/{id}`) |
| 6 | Buyer Web defined `getMyUnreadCount` but never rendered an unread-message badge (app already had one) | Added `useUnreadMessageCount()` (`src/lib/buyer/store/chat-badge.ts`, polls + refetches on focus) wired into `shop-shell.tsx`'s Messages nav entries (desktop + mobile) |
| 7 | Buyer App's sign-up required confirm-password + a terms checkbox that web's sign-up lacked | Added both fields (client-side match validation, required terms checkbox linking to `/buyer/terms`) to `register-form.tsx` |
| 8 | "Hire the Seller" direct flow was broken on both sides, differently: app had a real hire+pay screen (`lib/features/hiring/presentation/hire_screen.dart`) never wired to a real order-creation endpoint, and web's own gig feed card linked to `/buyer/hire/{id}`, which didn't exist (404). A gig is already a normal catalog item orderable via Add to Cart → Checkout on both sides — that flow was already at parity | Removed the dead/duplicate flow instead of finishing it: deleted `lib/features/hiring/**`, the `/hire/:listingId` and `/hire/:listingId/success` routes, and the unused `order_success_screen.dart`; `service_detail_screen.dart`'s "Service Order" button (redundant with "Add To Cart") and `favourites_screen.dart`'s service "Order" button now just open the detail page; web's gig card "Order" link now points at the real gig detail page (`SHOP.gig(...)`) instead of the dead `/buyer/hire/:id` |

## Deferred, not fixed this pass

These were found during the audit but intentionally **not** fixed now — each
needs a backend/product decision, not just a client-side change:

- **Notifications** — web's bell icon links to a page that doesn't exist
  (dead link); app has a full notifications screen but it's backed by mock
  data only (`mock_notification_repository.dart`), no real API. Needs a real
  backend notifications app (comparable to `apps/seller_guide`) plus a web
  page.
- **Forgot password** — non-functional on both: web's "Forget Password?" link
  points at a route that doesn't exist; app has a 3-step OTP UI that's a local
  mock with no backend reset endpoint (`mock_verification_service.dart`).
  Needs a real password-reset endpoint before either client is done.
- Two product-wide gaps, not a web-vs-app discrepancy: no rating/stars or
  photo attachment on reviews (either side, not yet built), and no way to
  start a brand-new chat from a listing (either side — only replying in
  existing rooms is supported).

Everything in the "Gaps found" table above was verified with `flutter
analyze` (clean on `lib/`), `npx tsc --noEmit` + `eslint` (clean on changed
web files), and against this server's live endpoints (geo cascade and
checkout/pay-now response shapes curled directly against
`apps/catalog/public/listings.py` and `apps/orders/buyer/views.py`). It was
**not** verified by running the Buyer App on a simulator/emulator — this
development machine's Xcode/Android toolchain was incomplete at the time, so
the fix was confirmed at the code and API-contract level, not by visually
operating the running app. Re-verify on a device if that matters for your
change.

## History

- **2026-12-10** — Full parity audit (route-level + two screen-level
  sub-audits). Found and closed gaps #1–8 above, including removing the
  dead/duplicate "Hire the Seller" flow in favor of the Add-to-Cart path
  already at parity on both sides. Deferred Notifications and Forgot-password
  (both need backend/product decisions) — see
  [Deferred](#deferred-not-fixed-this-pass). Confirmed in sync for everything
  else.
