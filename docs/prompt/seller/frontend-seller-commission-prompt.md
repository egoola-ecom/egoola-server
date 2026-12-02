# Brief for the Seller session(s) — seller-facing Commission & Wallet (new backend feature)

Backend done and tested in `egoola-server`: a seller's own wallet, the rate that applies to them per catalog
type, and their own commission ledger — all **read-only** for a seller. Covers **both** places a seller sees
this: **Seller Web** (`egoola-web`, the `(seller)` route group) and the **Seller App** (`egoola-seller`, Flutter).
Read this file top to bottom before starting either one. Do not push; commit locally only if asked.

Read first: `egoola-server/docs/seller/seller-commission-api-guide.md` (the technical contract below is a copy
of it), `egoola-server/docs/Egoola_Commission_Guide.md` (plain-language version — read this first if anything
below is unclear conceptually). Run the backend with `uv run manage.py runserver 8000`; accounts in
`docs/test-accounts.md`.

Needs a seller token. No token: `401`. An admin or buyer token: `403`.

---

## 1. What this is

A single **Wallet** screen, read-only:

1. **Wallet balance** — what this seller owes the platform (COD commission), what the platform owes them
   (gateway earnings), plus the running totals.
2. **My rate** — the commission rate that actually applies to this seller for each of product/gig/job (their own
   override if the admin set one, otherwise the platform default — and which one it is).
3. **Ledger** — every commission event this seller has ever earned, cursor-paginated, newest first.

**There is nothing to submit here.** A seller never creates a Withdrawal or Commission Payment themselves — an
admin does that against this seller's events, on Admin Web. Don't build any action buttons beyond maybe a
"Refresh" — this screen is purely informational.

**Already built once, on Seller Web**, in a prior session of this same project — if those screens already exist
in the current `egoola-web` checkout, that part of this brief is a cross-check, not a build from scratch. The
**Seller App (Flutter)** side may or may not exist yet depending on when this is read — check
`egoola-seller/lib/features/` for a `wallet/` folder first.

## 2. The contract

| Call | Shape |
|---|---|
| `GET /seller/wallet/` | plain object (not paginated): `{total_earning, total_returned, total_platform_commission, due_to_platform, platform_due, total_settled_to_platform, total_paid_out_by_platform, last_settled_at, last_paid_out_at, updated_at}` — money fields are decimal strings |
| `GET /seller/commission-rate/` | plain array (not paginated), always 3 rows: `{catalog_type, rate_type, rate_value, cap_amount, source: "seller"\|"platform"}` |
| `GET /seller/commission-events/` | cursor-paginated (`{results, next}`): `{id, order, order_number, catalog_type, payment_type, event_type, settlement_kind, order_payable, rate_type, rate_value, cap_amount, commission_amount, seller_net_amount, eligible_at, status, created_at}` |

Full field meanings and examples: `seller-commission-api-guide.md` §§1–4. In particular:
- `due_to_platform` = this seller currently owes the platform (COD). `platform_due` = the platform currently
  owes this seller (gateway).
- `settlement_kind: "settled"` on a ledger row = this seller owes the platform for that order; `"paid_out"` =
  the platform owes them.
- `status: "included"` = an admin has already settled/paid this one out; `"earned"` = still pending.

## 3. Tasks — Seller Web (`egoola-web`)

1. **API client** (`seller-commission-api.ts`): `getMyWallet`, `getMyRate`, `listMyCommissionEvents`, following
   this project's existing `seller-*-api.ts` conventions (`authFetch`, `CursorResponse`).
2. **Wallet page** (`/seller/wallet`): wallet summary (the 7 numbers + last-settled/paid-out dates if set), the
   3-row rate table (value + whether it's "your own rate" or "platform default"), and the ledger as a
   cursor-paginated list (reuse the `useCursorList` hook + Load More pattern already used elsewhere in this
   project, e.g. the Reviews or Payments panels).
3. Entry point: add **Wallet** to the seller nav, near Payments or Reviews.

## 4. Tasks — Seller App (`egoola-seller`, Flutter)

1. **`lib/features/wallet/`**: domain models (`MyWallet`, `MyRate`, `CommissionEvent`), a repository calling the
   three endpoints above through this app's existing Dio/auth client — mirror the `_call`/`mapDioError` pattern
   already used in `lib/features/orders/data/orders_repository.dart` / `lib/features/listings/data/listings_repository.dart`
   exactly, and reuse `CursorPage` from `lib/features/bidding/data/bidding_repository.dart` for the ledger.
2. **A `/wallet` screen**: the same three sections as the web page — balance summary, rate table, ledger (reuse
   `CursorList` / `LoadMore` from `lib/features/bidding/presentation/cursor_list.dart` and
   `widgets/bidding_widgets.dart`, same pattern used for this app's Reviews feature).
3. Wire into the router (`lib/core/router/app_router.dart`) and the home drawer nav
   (`lib/features/home/presentation/home_screen.dart`, `_HomeDrawer`, a `_DrawerItem` next to Reviews).

## 5. Verify (record results)

| # | Case | Expected |
|---|---|---|
| 1 | Sign in as a seller with no commission history | Wallet shows all zeroes; rate table shows "platform default" for all three types; ledger shows "nothing yet" |
| 2 | Admin delivers a COD test order for this seller | Reloading the wallet shows `due_to_platform` > 0, and the new event in the ledger with `status: earned` |
| 3 | Admin records a Commission Payment against that event (Admin Web / API) | Reloading the wallet shows `due_to_platform` back to `0.00`; the ledger row's `status` is now `included` |
| 4 | Admin overrides this seller's product rate | Reloading `/seller/commission-rate/`'s product row now shows `source: "seller"` |
| 5 | Scroll/Load More on a seller with many events | Pages correctly, no duplicate or skipped rows |
| 6 | An admin or buyer token against any of these three endpoints (if testable from the UI) | `403`, handled the same way other seller screens reject it |

Clean up any test fixtures (orders, events, wallet rows) you create for verification.

Report which cases pass, what you changed, and anything in the backend docs that looked wrong or unclear.
