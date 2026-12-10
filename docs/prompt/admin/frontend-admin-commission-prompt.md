# Brief for the Egoola Web session — admin Commission & Wallet (new backend feature)

> **Status: done**, including a later addition — a **Payout Requests** screen (`/admin/commission/payout-requests`,
> in the Commission nav group) where a seller's own payout ask gets approved (into a real Withdrawal, same flow
> as below) or rejected. Contract: `admin-commission-api-guide.md` §8. This file is kept as the historical
> brief/spec for the original rates/wallet/ledger/Withdrawal/Commission-Payment build, not a to-do list.

Backend done and tested in `egoola-server`: platform/per-seller commission rates, every seller's wallet, the
commission-event ledger, and the admin Withdrawal/Commission Payment actions. Read this file top to bottom, then
build it in **Admin Web** (`egoola-web`). Do not push; commit locally only if asked.

Read first: `egoola-server/docs/admin/admin-commission-api-guide.md` (the technical contract below is a copy of
it), `egoola-server/docs/Egoola_Commission_Guide.md` (plain-language version — read this one first if anything
below is unclear conceptually). Run the backend with `uv run manage.py runserver 8000`; accounts in
`docs/test-accounts.md` (admin: `test.admin@egoola.com` / `Test@12345`).

Needs an admin token (`Authorization: Bearer <access>`). No token: `401`. A seller or buyer token: `403`.

---

## 1. What this is

**This has already been built once** (in a prior session of this same project) — this document exists so the
same spec can be re-run, extended, or handed to someone who wasn't there. If the screens described below already
exist in the current `egoola-web` checkout, treat this as a cross-check / regression brief rather than a build
from scratch: verify each screen still matches, don't duplicate it.

Four screens, under a new **Commission** nav group:

1. **Settings** — the platform-wide commission rate per catalog type (product/gig/job), plus the
   return-protection window.
2. **Sellers** — every seller's wallet (list + search + due/clear filter); opening one shows their wallet
   numbers, lets an admin override their rate per catalog type, and lets an admin pick ledger events and submit
   a Commission Payment or a Withdrawal against them.
3. **Withdrawals** — history of every payout the platform has made to a seller.
4. **Commission Payments** — history of every commission payment a seller has made to the platform.

## 2. The contract

| Call | What it does |
|---|---|
| `GET /commission/settings/` | the one platform-settings row |
| `PATCH /commission/settings/` | `{"changes": [{catalog_type, rate_type, rate_value, cap_amount, note}], "return_window_days": N}` — either key optional, at least one required |
| `GET /commission/rates/?seller=` | a seller's own rate overrides |
| `POST /commission/rates/` | `{seller, catalog_type, rate_type, rate_value, cap_amount, note}` — upsert |
| `GET /commission/rates/history/?seller=` | every rate change, platform or seller, cursor-paginated |
| `GET /commission/wallets/` | every seller's wallet, cursor-paginated, `search=`, `status=due\|clear` |
| `GET /commission/wallets/{seller_id}/` | one seller's wallet (by **seller** id) |
| `GET /commission/events/?seller=&settlement_kind=&selectable=true` | the ledger; `selectable=true` = only rows a Withdrawal/Commission Payment could include right now |
| `POST /commission/withdrawals/create/` | `{seller, commission_events: [id,...], notes, meta_data}` + optional `attachment` file (multipart) |
| `GET /commission/withdrawals/?seller=` / `/{id}/` | withdrawal history |
| `POST /commission/commission-payments/create/` | same shape as withdrawals, for the other direction |
| `GET /commission/commission-payments/?seller=` / `/{id}/` | commission-payment history |

Full field shapes, examples and every error case: `admin-commission-api-guide.md` §§1–8.

### Key UI behaviors to get right

- The Sellers detail screen has **two separate pickers**: one for `settlement_kind=settled` events (seller owes
  platform → submits a Commission Payment) and one for `settlement_kind=paid_out` events (platform owes seller →
  submits a Withdrawal). Always filter both with `selectable=true` — never show an event that's still inside its
  return-protection window or already `included`.
- `amount` on a Withdrawal/Commission Payment is **always server-computed** from the selected events — never let
  the UI compute or send it.
- A rate override form per catalog type (product/gig/job), each independently either "using the platform
  default" (no row exists) or "this seller's own rate" (a row exists) — three separate upsert calls, not one
  combined form.
- After a successful Withdrawal/Commission Payment submit, refresh the seller's wallet numbers and both event
  pickers (the submitted events must disappear from their picker).

## 3. Tasks

1. **API client** (`admin-commission-api.ts`): typed wrappers for every call in §2, following this project's
   existing `admin-*-api.ts` conventions (`authFetch`, `CursorResponse`/`PaginatedResponse` from
   `accounts-api.ts`).
2. **Settings screen**: three rate rows (type/rate/cap) + the return-window field, one Save button, PATCHes all
   three catalog types' changes in one call.
3. **Sellers list**: cursor-paginated table (seller name/phone, due to platform, platform due), search, the
   due/clear filter, row click → detail.
4. **Seller detail**: wallet summary card (all 7 numbers from the wallet shape), the 3-row rate-override form,
   and the two event pickers described above (checkboxes, a running "N selected — total X" line, a notes field,
   submit button).
5. **Withdrawals / Commission Payments history screens**: cursor-paginated tables (seller, amount, event count,
   notes, who recorded it, when), linking back to the seller's detail page.
6. Entry point: a **Commission** nav group (Settings / Sellers / Withdrawals / Commission Payments), near
   Reviews or Payment Gateways.

## 4. Verify (browser, admin role; record results)

| # | Case | Expected |
|---|---|---|
| 1 | Open Settings on a fresh dev DB | All rates show `0.00`, window shows `10` |
| 2 | Change the product rate to 10% and save | Persists; re-fetching Settings shows `10.00` |
| 3 | Open Sellers with no wallets yet | "No sellers found" |
| 4 | Deliver a COD test order for a seller (admin can jump an order's status directly) | That seller now appears in Sellers, "Due to platform" > 0 |
| 5 | Open that seller, their ledger shows the event **not** selectable (inside the return window) | Both pickers show "Nothing selectable right now." |
| 6 | Temporarily set `return_window_days` to `0` (restore it after) | The event becomes selectable in the "COD commission" picker |
| 7 | Select it, add a note, submit "Record Commission Payment" | `201`; wallet's "Due to platform" drops to `0.00`; event disappears from the picker |
| 8 | Try to select the same event again on a fresh page load | It's gone — already `included` |
| 9 | Override that seller's product rate to a different % | `POST /commission/rates/` succeeds; the seller detail page now shows "your own rate" instead of "platform default" |
| 10 | A non-admin token | handled the same way other admin screens reject it |

Clean up any test fixtures (seller, order, wallet rows) you create, and restore any shared setting
(`return_window_days`, a platform rate) you changed for testing back to what it was.

Report which cases pass, what you changed, and anything in the backend docs that looked wrong or unclear.
