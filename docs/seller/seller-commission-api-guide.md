# Seller Commission API Guide

A seller's own read-only view of their commission: the wallet balance, the rate that actually applies to them per
catalog type, and their own commission ledger. For the plain-language version, see
[`../Egoola_Commission_Guide.md`](../Egoola_Commission_Guide.md). For how an admin settles a seller's wallet
(which a seller cannot do themselves), see
[`../admin/admin-commission-api-guide.md`](../admin/admin-commission-api-guide.md).

Base URL: `/api/v1/seller/...`. Seller token only (401 with none, 403 with an admin/buyer token). **Everything
in this guide is read-only** — a seller never creates a Withdrawal or Commission Payment themselves; an admin
does that against the seller's own events.

---

## Table of contents

- [1. My wallet — `GET /seller/wallet/`](#1-my-wallet-get-sellerwallet)
- [2. My rate — `GET /seller/commission-rate/`](#2-my-rate-get-sellercommission-rate)
- [3. My ledger — `GET /seller/commission-events/`](#3-my-ledger-get-sellercommission-events)
- [4. Errors](#4-errors)

---

## 1. My wallet — `GET /seller/wallet/`

A plain object, not paginated — there's only ever one.

```json
GET /seller/wallet/
{
  "total_earning": "1500.00", "total_returned": "0.00", "total_platform_commission": "150.00",
  "due_to_platform": "50.00", "platform_due": "900.00",
  "total_settled_to_platform": "0.00", "total_paid_out_by_platform": "0.00",
  "last_settled_at": null, "last_paid_out_at": null, "updated_at": "..."
}
```

| Field | Meaning |
|---|---|
| `due_to_platform` | Commission currently owed **by this seller**, from COD orders. An admin will record a Commission Payment against it eventually; this seller can't do it themselves. |
| `platform_due` | Money currently owed **to this seller**, from orders paid through a real gateway. An admin pays this out as a Withdrawal. |
| `total_earning` / `total_platform_commission` | Cumulative, every delivered/completed order, regardless of how it was paid. |
| `total_settled_to_platform` / `total_paid_out_by_platform` | Cumulative, ever actually paid, in each direction. |

A seller with no orders yet still gets a wallet row — it's created automatically, all zeroes, the first time
anything asks for it.

## 2. My rate — `GET /seller/commission-rate/`

A plain array, not paginated — always exactly 3 rows, one per catalog type.

```json
GET /seller/commission-rate/
[
  { "catalog_type": "product", "rate_type": "percentage", "rate_value": "8.00", "cap_amount": null, "source": "seller" },
  { "catalog_type": "service", "rate_type": "percentage", "rate_value": "15.00", "cap_amount": "500.00", "source": "platform" },
  { "catalog_type": "job", "rate_type": "percentage", "rate_value": "12.00", "cap_amount": null, "source": "platform" }
]
```

`source: "seller"` means an admin set this seller their own rate for that type; `"platform"` means they're on
the platform-wide default. `catalog_type: "service"` is a gig (same wire value used across the whole API, see
[`listing-complete-guide.md`](../listing-complete-guide.md)).

## 3. My ledger — `GET /seller/commission-events/`

Every commission event this seller has ever earned, cursor-paginated, newest first.

```json
GET /seller/commission-events/
{
  "next": null, "previous": null,
  "results": [
    { "id": 91, "order": 863, "order_number": 863, "catalog_type": "product", "payment_type": "cod",
      "event_type": "earned", "settlement_kind": "settled", "order_payable": "500.00",
      "rate_type": "percentage", "rate_value": "10.00", "cap_amount": null,
      "commission_amount": "50.00", "seller_net_amount": null,
      "eligible_at": "2026-12-12T10:00:00Z", "status": "earned", "created_at": "2026-12-02T10:00:00Z" }
  ]
}
```

Same shape and filters as the admin ledger (`../admin/admin-commission-api-guide.md` §5), already scoped to
`request.user` — there's no `seller` filter here (it would be redundant). `settlement_kind: "settled"` = this
seller owes the platform for this order; `"paid_out"` = the platform owes this seller. `status: "included"`
means an admin has already settled/paid out this one (shown in a Withdrawal or Commission Payment this seller
can't see directly — only their own wallet totals and this ledger).

## 4. Errors

| Case | Status |
|---|---|
| No token | `401` |
| Admin or buyer token | `403` |
