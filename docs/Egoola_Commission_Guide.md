# Egoola Commission Guide

**One guide for everyone.** This explains, in simple words, how Egoola keeps track of money between the
platform and a seller: how much commission the platform earns on every sale, who owes whom, and how that gets
settled. It covers products, gigs **and** jobs — all three work the same way. You do not need any technical
knowledge to read it.

For technical details (API addresses, request/response shapes), see
[`admin/admin-commission-api-guide.md`](admin/admin-commission-api-guide.md) and
[`seller/seller-commission-api-guide.md`](seller/seller-commission-api-guide.md). For how an order itself moves
through its statuses, see [`Egoola_Order_Guide.md`](Egoola_Order_Guide.md) — this guide picks up exactly where
that one leaves off, at the moment an order is **delivered** (or, for a job, **completed**).

---

## 1. The one idea that explains everything

**Whoever actually holds the buyer's money owes the other side a cut.**

An order can be paid for in one of two ways, and that decides everything that follows:

- **Cash on Delivery (COD)** — the buyer pays the seller directly, in cash, when the parcel arrives. The
  **seller** is holding the money, so the **seller owes the platform** its commission.
- **A real payment gateway** (bKash, a card, anything that isn't COD) — the buyer pays into the **platform's
  own** account at checkout. The **platform** is holding the money, so the **platform owes the seller** their
  share, after taking its commission.

Every seller has one **wallet** that tracks both of these at once — what they owe the platform, and what the
platform owes them — because a seller might sell some things COD and others through a gateway, all at the same
time.

## 2. When does this happen?

The moment an order becomes **delivered** (a product or a gig) or **completed** (a job) — whether that's the
seller moving it there one step at a time, or an admin overriding its status directly — the backend
automatically:

1. Works out the commission for that order (see §5).
2. Writes one entry in the seller's **commission ledger** (a permanent record — see §6).
3. Updates the seller's wallet: either "you now owe the platform a bit more" (COD) or "the platform now owes you
   a bit more" (gateway).

Nothing about this needs anyone to click a button — it just happens, every time, as part of delivering the
order. A job today is always treated like COD for this purpose, because a job has no payment/escrow step of its
own yet — the buyer and seller settle up outside the app, same as cash on delivery.

If the same order is somehow marked delivered a second time (an admin jumping it around, say), nothing happens
the second time — an order only ever earns its commission once.

## 3. The seller's wallet, in plain words

| What it shows | Meaning |
|---|---|
| **Due to platform** | Right now, how much commission this seller owes the platform (from their COD sales). This goes **down** when an admin records that the seller has paid it. |
| **Platform due** | Right now, how much the platform owes this seller (from their gateway sales, net of commission). This goes **down** when an admin records a payout to the seller. |
| Total earning | Every delivered/completed order's full sale amount, added up, forever. A return later does **not** reduce this — see §7. |
| Total platform commission | Every bit of commission the platform has ever earned from this seller, added up, forever. |
| Total settled to platform | How much this seller has, in total, ever actually paid the platform. |
| Total paid out by platform | How much the platform has, in total, ever actually paid this seller. |

Think of "Due to platform" and "Platform due" as the two numbers that change day to day; the four "Total..."
numbers only ever go up, and exist so anyone can check the running totals add up correctly.

## 4. The return-protection window

A commission isn't settled the instant it's earned — there's a waiting period first (how many days is a setting
an admin controls, 10 by default). Only once that many days have passed since the order was delivered/completed
can an admin actually settle it (either direction). This gives a buyer time to return a faulty product or
dispute a gig/job before any money changes hands over its commission.

(A return/refund feature that would claw the commission back automatically isn't built yet — until it is, the
waiting period is the only protection in place.)

## 5. How much commission is it?

Each of the three kinds of listing — **product**, **gig**, **job** — has its own commission rate, set by an
admin:

- A **platform-wide default** rate for each kind (e.g. "10% on every product sale").
- Optionally, **one seller's own rate** for one kind, which overrides the platform default just for them (e.g.
  "this particular seller only pays 8% on products, because of a special deal").

A rate is either a **percentage** (a % of the sale) or a **fixed amount** (a flat fee, same regardless of the
sale price), and can also have a **cap** — the most it will ever charge on one order, no matter how large the
sale is. The commission can never be more than the sale itself, so a seller's own share is never pushed below
zero.

## 6. The commission ledger

Every single commission event — one order earning its commission — is written down permanently and never
changed or deleted afterwards. This is the ledger an admin (and the seller themselves, for their own orders)
can look through: which order, how much, which rate was used, which way the money flows, and when it became
eligible to be settled.

Once an event has actually been settled (see §8), it's marked as "included" and can never be picked again —
there's no way to accidentally pay the same commission twice.

## 7. Returns (not fully built yet)

If an order is later returned or refunded, the plan is: the sale amount stays counted in "Total earning" (it
did happen), but gets added to a separate "Total returned" number, and any commission not yet settled gets
reversed. The actual return/refund flow this depends on isn't built yet (see the Order Guide's "not built yet"
section) — the wallet already has the field ready for when it is.

## 8. Settling the wallet — what an admin does

A seller can't pay themselves, or pay the platform, through the app — an admin records both sides:

- **Commission Payment** (seller → platform): the seller has handed over cash/a transfer for commission they
  owed. An admin picks one or more of that seller's pending "owed by seller" ledger entries (only the ones past
  their return-protection window), adds a note and optionally a receipt photo, and submits. "Due to platform"
  drops by exactly that amount.
- **Withdrawal** (platform → seller): the platform is paying a seller what it owes them. Same idea, the other
  direction — admin picks one or more "owed to seller" entries, records it, "Platform due" drops by that amount.

Both of these are themselves permanent records (with the list of exactly which ledger entries they covered), so
there's always a full paper trail: every commission ever earned, and every payment ever made, in either
direction.

### Payout requests — a seller asking to be paid

A seller still can't pay themselves, but they *can* ask — on the web seller wallet page or in the seller app's
Wallet screen, a "Request payout" button lets them type an amount (up to what's currently owed to them) and
attach proof (bank details, whatever helps), which shows up for an admin as a pending request. The admin then
either **approves** it — which is exactly the Withdrawal step above, just started from the seller's ask instead
of from scratch — or **rejects** it with a short note the seller can see. Nothing about money changes until an
admin acts: the request by itself is just a signal, not a settlement.

That phone or computer screen never holds a password, bank login, or any payment credential — it only sends the
amount, a note, and an optional picture/PDF to the platform, which a human then acts on.

## 9. Quick rules (one page)

- Every order earns commission exactly once, automatically, the moment it's delivered/completed.
- COD → seller owes platform. Gateway → platform owes seller. A job is COD-like until jobs get their own
  payment flow.
- Commission rate: platform default per kind (product/gig/job), optionally overridden per seller, per kind.
- A rate can be a % or a flat fee, and can have a cap.
- Nothing can be settled until the return-protection window (default 10 days) has passed.
- Settling is always an admin action, never something a seller does to themselves — a seller can *ask* for a
  payout, but an admin always decides.
- Every commission earned and every payment made is a permanent, unchangeable record.

## 10. Questions we often get (for support and operations)

**Why does a seller owe the platform money, instead of the platform just taking its cut up front?**
Because for a COD sale, the seller is the one who physically collects the cash from the buyer — the platform
never touches it, so there's nothing to deduct from. The seller owes the platform its share after the fact
instead.

**Why can't I see "Due to platform" change the instant an order is delivered?**
It does change instantly — but it won't show up as something settleable for an admin to act on until the
return-protection window has passed (§4). The number itself updates right away.

**A seller has a special deal — lower commission on products only. Where does an admin set that?**
Admin Commission → Sellers → open that seller → "This seller's own rate" → Product → Override. It only affects
that one catalog type for that one seller; gigs and jobs for the same seller stay on the platform default
unless separately overridden.

**Can a seller request a withdrawal themselves, like a bank app?**
Not yet — today an admin initiates and records every Withdrawal and Commission Payment. A seller can see their
own wallet and ledger, but not act on it.
