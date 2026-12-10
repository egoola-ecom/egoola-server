# Admin Commission API Guide

Admin management of **Commission and Wallet**: the platform-wide and per-seller commission rates (product, gig,
job), every seller's running wallet, the commission-event ledger an order's delivery writes to, and the two
money-movement actions against it — a **Withdrawal** (platform hands money to a seller) and a **Commission
Payment** (a seller hands commission to the platform). For the plain-language version of the whole flow, see
[`../Egoola_Commission_Guide.md`](../Egoola_Commission_Guide.md). For the seller's own read-only view of the same
data, see [`../seller/seller-commission-api-guide.md`](../seller/seller-commission-api-guide.md).

Base URL: `/api/v1/commission/...`. Admin token only (401 with none, 403 with a seller/buyer token) on every
endpoint in this guide.

**Nothing here is triggered by hand for a single order.** A commission event is written automatically, by the
backend itself, the moment an order (product, gig or job) reaches `delivered`/`completed` — see the Commission
Guide §2. This guide only covers the screens an admin actually uses: setting rates, and recording the two kinds
of settlement.

---

## Table of contents

- [1. Platform settings — `GET`/`PATCH /commission/settings/`](#1-platform-settings-getpatch-commissionsettings)
- [2. Per-seller rate — `GET`/`POST /commission/rates/`](#2-per-seller-rate-getpost-commissionrates)
- [3. Rate history — `GET /commission/rates/history/`](#3-rate-history-get-commissionrateshistory)
- [4. Wallets — `GET /commission/wallets/`](#4-wallets-get-commissionwallets)
- [5. Commission events (the ledger) — `GET /commission/events/`](#5-commission-events-the-ledger-get-commissionevents)
- [6. Withdrawal (platform → seller) — `POST /commission/withdrawals/create/`](#6-withdrawal-platform--seller-post-commissionwithdrawalscreate)
- [7. Commission Payment (seller → platform) — `POST /commission/commission-payments/create/`](#7-commission-payment-seller--platform-post-commissioncommission-paymentscreate)
- [8. Payout requests — `GET /commission/payout-requests/`, `.../approve/`, `.../reject/`](#8-payout-requests-get-commissionpayout-requests-approve-reject)
- [9. Errors](#9-errors)

---

## 1. Platform settings — `GET`/`PATCH /commission/settings/`

One row, always. A platform-wide default rate for each of the three catalog types (`product`, `service` meaning
gig, `job`), plus the return-protection window (days).

```json
GET /commission/settings/
{
  "id": 1,
  "product_commission_type": "percentage", "product_commission_rate": "10.00", "product_commission_cap": null,
  "gig_commission_type": "percentage", "gig_commission_rate": "15.00", "gig_commission_cap": "500.00",
  "job_commission_type": "percentage", "job_commission_rate": "12.00", "job_commission_cap": null,
  "return_window_days": 10,
  "updated_at": "2026-12-02T10:00:00Z"
}
```

| Field | Type | Notes |
|---|---|---|
| `{product,gig,job}_commission_type` | `"percentage"` \| `"fixed"` | |
| `{product,gig,job}_commission_rate` | decimal string | A % (0–100) if `_type` is `percentage`, else a flat amount. |
| `{product,gig,job}_commission_cap` | decimal string, nullable | The most this catalog type's commission can ever be on one order, regardless of rate. `null` = no cap. |
| `return_window_days` | integer | See [the Commission Guide §4](../Egoola_Commission_Guide.md#4-the-return-protection-window). |

Change one or more rates, and/or the window, in one call:

```json
PATCH /commission/settings/
{
  "changes": [
    { "catalog_type": "product", "rate_type": "percentage", "rate_value": "10.00", "cap_amount": null, "note": "Q1 pricing review" }
  ],
  "return_window_days": 14
}
```

Both keys are optional, but at least one must be present. `changes` is a list — send one entry per catalog type
you're changing, each the full new rate for that type (not a partial patch of it). Every change here is
journaled — see §3. Returns the full updated settings row, `200`.

## 2. Per-seller rate — `GET`/`POST /commission/rates/`

A seller's own override for one catalog type, taking priority over the platform default for every order of that
type from that seller onward. A seller with no row here (the common case) simply uses the platform rate.

```json
GET /commission/rates/?seller=1331
{
  "count": 1, "next": null, "previous": null,
  "results": [
    { "id": 7, "seller": 1331, "seller_name": "Demo Seller", "catalog_type": "product",
      "rate_type": "percentage", "rate_value": "8.00", "cap_amount": null, "updated_at": "..." }
  ]
}
```

Standard limit/offset pagination. `?seller=` and `?catalog_type=` both filter exactly.

Create or change (upsert on `seller` + `catalog_type` — sending the same pair again just updates the existing
row rather than erroring):

```json
POST /commission/rates/
{ "seller": 1331, "catalog_type": "product", "rate_type": "percentage", "rate_value": "8.00", "cap_amount": null, "note": "Negotiated rate" }
```
→ `201`, the row (or `200`-shaped body even on an update — status is always `201` from this endpoint, by design:
it's "set this seller's rate", not "create a new one every time"). Sending the exact same rate again is a no-op
(no new history row — see §3).

There is no `DELETE` here yet — to put a seller back on the platform default, this needs a product change (not
built). Set the seller's own rate equal to the current platform default instead, for now, if that's needed.

## 3. Rate history — `GET /commission/rates/history/`

Every change to every rate, platform-wide or per-seller, newest first. Cursor-paginated.

```json
GET /commission/rates/history/?seller=1331
{
  "next": null, "previous": null,
  "results": [
    { "id": 22, "scope": "seller", "seller": 1331, "seller_name": "Demo Seller", "catalog_type": "product",
      "prev_rate_type": null, "prev_rate_value": null, "prev_cap_amount": null,
      "new_rate_type": "percentage", "new_rate_value": "8.00", "new_cap_amount": null,
      "note": "Negotiated rate", "creator_name": "Test Admin", "created_at": "..." }
  ]
}
```

`scope`: `"platform"` (seller `null`) or `"seller"`. `prev_*` fields are `null` on the very first rate a
seller/platform-rate-slot ever got. Filters: `scope`, `seller`, `catalog_type`.

## 4. Wallets — `GET /commission/wallets/`

Every seller's running wallet. Cursor-paginated, `search` by seller name/email/phone, `?status=due` (something
owed either way) / `?status=clear` (nothing owed).

```json
GET /commission/wallets/?status=due
{
  "next": null, "previous": null,
  "results": [
    { "id": 4, "seller": 1331, "seller_name": "Demo Seller", "seller_phone": "+8801700099500",
      "total_earning": "1500.00", "total_returned": "0.00", "total_platform_commission": "150.00",
      "due_to_platform": "50.00", "platform_due": "900.00",
      "total_settled_to_platform": "0.00", "total_paid_out_by_platform": "0.00",
      "last_settled_at": null, "last_paid_out_at": null, "updated_at": "..." }
  ]
}
```

`GET /commission/wallets/{seller_id}/` — looked up by **seller id**, not wallet id (that's what every other admin
screen already links by). See the Commission Guide §3 for what each field means.

## 5. Commission events (the ledger) — `GET /commission/events/`

One row per order's commission being earned. Cursor-paginated.

```json
GET /commission/events/?seller=1331&settlement_kind=settled&selectable=true
{
  "next": null, "previous": null,
  "results": [
    { "id": 91, "seller": 1331, "seller_name": "Demo Seller", "order": 863, "order_number": 863,
      "catalog_type": "product", "payment_type": "cod", "event_type": "earned", "settlement_kind": "settled",
      "order_payable": "500.00", "rate_type": "percentage", "rate_value": "10.00", "cap_amount": null,
      "commission_amount": "50.00", "seller_net_amount": null,
      "eligible_at": "2026-12-12T10:00:00Z", "status": "earned", "created_at": "2026-12-02T10:00:00Z" }
  ]
}
```

| Filter | What it does |
|---|---|
| `seller` | Exact seller id. |
| `order` | Exact order id. |
| `catalog_type` | `product` / `service` / `job`. |
| `settlement_kind` | `settled` (seller owes the platform — COD) / `paid_out` (platform owes the seller — a real gateway). |
| `status` | `earned` (still pending) / `included` (already in a Withdrawal or Commission Payment). |
| `selectable` | `true` — only rows a Withdrawal/Commission Payment screen should show: `status=earned` **and** `eligible_at` has passed. `false` — the opposite. |

`seller_net_amount` is only ever set on a `paid_out` row (what the platform owes, after its own commission cut);
it's `null` on a `settled` row, where the whole `commission_amount` is what the seller owes instead.

## 6. Withdrawal (platform → seller) — `POST /commission/withdrawals/create/`

Pick one or more `paid_out`, `selectable` commission events for one seller and record that the platform has paid
them out.

```
POST /commission/withdrawals/create/
Content-Type: multipart/form-data   (or application/json if no attachment)

seller: 1331
commission_events: [91, 94]
notes: "Paid via bank transfer, ref #4471"
meta_data: {"bank_ref": "4471"}
attachment: <file, optional>
```

→ `201`:
```json
{
  "id": 12, "seller": 1331, "seller_name": "Demo Seller", "amount": "1700.00",
  "notes": "Paid via bank transfer, ref #4471", "meta_data": {"bank_ref": "4471"},
  "attachment_path": "commission/....jpg", "attachment_url": "https://.../commission/....jpg",
  "commission_event_ids": [91, 94], "creator_name": "Test Admin", "created_at": "..."
}
```

`amount` is computed server-side — the sum of the selected events' `seller_net_amount`, never sent by the
client. Debits `SellerWallet.platform_due` by that amount, credits `total_paid_out_by_platform`, and every
included event flips to `status: "included"` (never selectable again).

`GET /commission/withdrawals/` (cursor, `?seller=`) and `GET /commission/withdrawals/{id}/` — the history, same
shape as the create response.

## 7. Commission Payment (seller → platform) — `POST /commission/commission-payments/create/`

The mirror image: pick one or more `settled`, `selectable` events for one seller and record that the seller has
handed their owed commission over.

```
POST /commission/commission-payments/create/

seller: 1331
commission_events: [91]
notes: "Paid in cash at the office"
```

→ `201`, same field shape as a Withdrawal (`amount` here is the sum of `commission_amount`). Debits
`SellerWallet.due_to_platform`, credits `total_settled_to_platform`, included events flip to `"included"`.

`GET /commission/commission-payments/` (cursor, `?seller=`) and `GET /commission/commission-payments/{id}/`.

## 8. Payout requests — `GET /commission/payout-requests/`, `.../approve/`, `.../reject/`

A seller can ask to be paid out (web seller wallet page or the seller app's Wallet screen — see
[`../seller/seller-commission-api-guide.md`](../seller/seller-commission-api-guide.md) §4), which creates a
`PayoutRequest` (`status: "pending"`), with an optional attachment and notes. It doesn't move any money by
itself — this is where that request gets turned into (or turned down from) a real Withdrawal.

```json
GET /commission/payout-requests/?status=pending
{ "next": null, "previous": null,
  "results": [
    { "id": 12, "seller": 1331, "seller_name": "Demo Seller", "amount": "900.00",
      "notes": "Please pay to my bKash 017XXXXXXXX", "attachment_path": "...", "attachment_url": "...",
      "status": "pending", "decision_note": null, "withdrawal": null,
      "creator_name": "Demo Seller", "created_at": "...", "updated_at": "..." }
  ] }
```

Cursor-paginated, `?status=` (`pending`/`approved`/`rejected`) and `?seller=` filters. `creator_name` is the
seller (it's their own request).

**Approve** — same shape as §6's Withdrawal create, just reached through the request instead of directly:
pick the actual `paid_out`, `selectable` CommissionEvents for this seller that cover the requested amount.

```
POST /commission/payout-requests/12/approve/
{ "commission_events": [91, 94], "notes": "optional — overrides the request's own notes on the Withdrawal" }

→ 200
{ "id": 12, ..., "status": "approved", "withdrawal": 7, ... }
```

This runs the exact same `create_withdrawal` as §6 (same validation: events must be `paid_out`, `selectable`,
belong to this seller) and links the result back as `withdrawal`. `amount` on the request is what the seller
*asked* for — it is **not** enforced to match the sum of the picked events; an admin can pay out more or less
than asked, same as creating a Withdrawal directly. Already-decided (`approved`/`rejected`) → `400`.

**Reject**:

```
POST /commission/payout-requests/12/reject/
{ "decision_note": "Wrong bank details, please resend" }     // optional

→ 200
{ "id": 12, ..., "status": "rejected", "decision_note": "Wrong bank details, please resend", "withdrawal": null }
```

No money moves, nothing on the wallet changes. Already-decided → `400`.

## 9. Errors

| Case | Status |
|---|---|
| No token | `401` |
| Seller or buyer token | `403` |
| `PATCH /commission/settings/` with neither `changes` nor `return_window_days` | `400` |
| A `commission_events` id that doesn't exist, or belongs to another seller | `400`, names the id |
| An event that isn't the right `settlement_kind` for this action | `400`, names the id |
| An event already `included` in an earlier Withdrawal/Commission Payment | `400`, names the id |
| An event still inside its return-protection window (`eligible_at` in the future) | `400`, names the id and the date |
| `commission_events` empty or missing | `400` |
| Approving/rejecting a payout request that's already `approved`/`rejected` | `400` |

Every one of the above is checked, and every valid event in the batch is applied, **inside one transaction** — a
single bad id in a batch of ten refuses the whole call; nothing is partially applied.
