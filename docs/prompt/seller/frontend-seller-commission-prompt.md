# Brief for the Seller session(s) — seller-facing Commission & Wallet (new backend feature)

> **Status: done**, on both Seller Web and the Seller App, including the payout-request addition in §5. This
> file is kept as the historical brief/spec, not a to-do list.

Backend done and tested in `egoola-server`: a seller's own wallet, the rate that applies to them per catalog
type, and their own commission ledger — all **read-only** for a seller, plus one write: asking for a payout
(§5). Covers **both** places a seller sees this: **Seller Web** (`egoola-web`, the `(seller)` route group) and
the **Seller App** (`egoola-seller`, Flutter). Read this file top to bottom before starting either one. Do not
push; commit locally only if asked.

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

A seller never creates a Withdrawal or Commission Payment themselves — an admin does that against this seller's
events, on Admin Web. The one action a seller does have is **asking** for a payout (§5, a `PayoutRequest`) —
everything else on this screen stays informational.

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

## 5. Payout requests (both platforms)

A seller can ask to be paid out some of `platform_due`, with an optional attachment. Full contract:
`seller-commission-api-guide.md` §4; the admin side that turns a request into a real Withdrawal (or rejects
it): `admin-commission-api-guide.md` §8.

- `GET /seller/payout-requests/` (cursor-paginated) — this seller's own requests: `{id, amount, notes,
  attachment_path, attachment_url, status, decision_note, withdrawal, created_at, updated_at}`.
- `POST /seller/payout-requests/` (**multipart**, not JSON, because of the optional file): `amount` (required,
  can't exceed `platform_due` — `400` with a field error on `amount` otherwise), `notes` (optional), `attachment`
  (optional file field).

On Seller Web (`egoola-web`): a "Request payout" button on the wallet page's "Owed to you" tile (only shown
when `platform_due > 0`), opening a small form (amount, notes, file input) that posts via `FormData`; below it,
a table of this seller's own past requests with their status.

On the Seller App (`egoola-seller`, Flutter): same idea on the `/wallet` screen — an `OutlinedButton` under
"Platform owes you (online)" when `platformDue > 0`, opening an `AlertDialog` (amount field, notes field, an
attach-file button using the existing `pickOneFile`/`fileProblem` helpers from `lib/core/seller/seller_files.dart`
with `documentExtensions`), submitting through `WalletRepository.requestPayout` (`FormData` + `MultipartFile`,
same pattern as `ProfileRepository`'s document upload). A `_PayoutRequestRow` list below the rates card, same
shape as the existing `_CommissionEventRow`.

## 6. Verify (record results)

| # | Case | Expected |
|---|---|---|
| 1 | Sign in as a seller with no commission history | Wallet shows all zeroes; rate table shows "platform default" for all three types; ledger shows "nothing yet" |
| 2 | Admin delivers a COD test order for this seller | Reloading the wallet shows `due_to_platform` > 0, and the new event in the ledger with `status: earned` |
| 3 | Admin records a Commission Payment against that event (Admin Web / API) | Reloading the wallet shows `due_to_platform` back to `0.00`; the ledger row's `status` is now `included` |
| 4 | Admin overrides this seller's product rate | Reloading `/seller/commission-rate/`'s product row now shows `source: "seller"` |
| 5 | Scroll/Load More on a seller with many events | Pages correctly, no duplicate or skipped rows |
| 6 | An admin or buyer token against any of these three endpoints (if testable from the UI) | `403`, handled the same way other seller screens reject it |
| 7 | Seller with `platform_due = 0` | "Request payout" button hidden |
| 8 | Seller requests more than `platform_due` | `400`, field error on `amount`, shown inline |
| 9 | Seller requests a valid amount, with an attachment | `201`, appears in the requests list as `pending`, `attachment_url` set |
| 10 | Admin approves the request (web admin, picking the right events) | Seller's requests list shows `approved`, `withdrawal` set, `platform_due` reloads to reflect it |
| 11 | Admin rejects a different request with a note | Seller's requests list shows `rejected` with that note |

Clean up any test fixtures (orders, events, wallet rows) you create for verification.

Report which cases pass, what you changed, and anything in the backend docs that looked wrong or unclear.
