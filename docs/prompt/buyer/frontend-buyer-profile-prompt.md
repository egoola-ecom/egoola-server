# Brief for the Egoola Web session — buyer profile, avatar and password

Backend done and tested in `egoola-server`: the buyer's own profile (view/edit), avatar upload/replace/remove,
and change password. Read this file top to bottom, then build the profile screen in **Buyer Web**. Do not
push; commit locally only if asked.

There's already a nav link pointing at this screen (`SHOP.profile` = `/buyer/profile` in
`src/components/shop/shop-links.ts`, used in `shop-shell.tsx`'s "My Profile" menu item) — it's currently a
dead link, no page exists at that route yet. This is a from-scratch build, not a wire-up.

Read first: `egoola-server/docs/buyer/buyer-api-guide.md` §6 (the technical contract below is a copy of it).
Postman: `Egoola-BuyerApp` → **Profile, avatar and password**. Run the backend with `uv run manage.py
runserver 8000`; buyer account in `docs/test-accounts.md` (`test.buyer@egoola.com` / `Test@12345`).

Needs a buyer token (`Authorization: Bearer <access>`). No token: `401`. Admin/seller token: `403`.

---

## 1. What this is

Three separate concerns, three separate endpoints — don't fold them into one form submit:

| Call | What it does |
|---|---|
| `GET /buyer/me/` | Read the profile |
| `PATCH /buyer/me/` | Edit it (JSON — text/location/free-form fields only, no file) |
| `POST`/`PUT` `/buyer/me/avatar/` (multipart `image`) | Set or replace the avatar |
| `DELETE /buyer/me/avatar/` | Remove the avatar |
| `POST /buyer/me/change-password/` | Change the password |

Unlike a seller, there's **no "profile-only" or "locked" tier here** — a buyer either has a working token
(and every one of these works) or doesn't (suspended buyers can't log in at all, section 2 of the auth
prompt). No tier logic to build on this screen.

`email` and `phone` are **not editable** — both are login identifiers (a buyer logs in with either one, see
`frontend-buyer-auth-prompt.md`). Sending the same value back is fine; sending a different one is `400`.
Render them read-only on the form, don't just rely on the server rejecting a change.

### Read — `GET /buyer/me/`

```json
{
  "id": 14, "name": "Mahin Rahman", "email": "mahin@example.com", "phone": "+8801711000111",
  "profile_pic_url": null, "description": null, "address_line": null,
  "country": null, "state": null, "city": null, "thana": null,
  "skills": null, "experiences": null, "interests": null, "educations": null,
  "email_verified_at": null, "phone_verified_at": null,
  "wallet_balance": "0.00", "status": "active", "created_at": "2026-10-27T10:09:33.618916+06:00"
}
```

### Edit — `PATCH /buyer/me/`

Send only the fields that change: `name`, `description`, `address_line`, `country`/`state`/`city`/`thana`
(one branch of the geography tree — same picker as sign-up, see `../public-api-guide.md` §2 for the
dropdowns), `skills`/`experiences`/`interests`/`educations` (free-form — render as tag inputs or textareas,
whatever the sign-up form already does for these, if it exists). `name` cannot be blank. `200` returns the
full profile again.

### Avatar — `/buyer/me/avatar/`

```
POST /api/v1/buyer/me/avatar/        (multipart/form-data)
image: <file>
```
`200`, `profile_pic_url` now set (or changed, if replacing). `DELETE` clears it, `200`, `profile_pic_url:
null` — safe to call even when there's already no avatar. A non-image file is `400 {"image": [...]}`.

### Change password — `POST /buyer/me/change-password/`

```json
{ "current_password": "Buy@12345", "new_password": "Better@2468" }
```
`200 {"detail": "Password changed."}` — current token keeps working, no re-login needed. `400` for a wrong
current password, a weak new one, or sending the same password as both fields.

## 2. Tasks

1. **API client** (`buyer-profile-api.ts`): `getProfile`, `updateProfile`, `setAvatar` (multipart), `removeAvatar`,
   `changePassword`.
2. **Profile screen** at `/buyer/profile` (the dead link already points here): a form pre-filled from
   `GET /buyer/me/`, with `email`/`phone` shown read-only (not disabled inputs that still submit — just don't
   send them), everything else editable, a Save button that `PATCH`s only the changed fields (or the whole
   form, since unchanged values round-trip fine — your call).
3. **Avatar**: a picture/placeholder with an upload control and a "Remove" action (only shown when there is
   one). Reuse whatever avatar-cropper/preview pattern the seller or admin profile screens already use, if
   any exists in this codebase — don't invent a new one.
4. **Change password**: a separate small form/section (current password, new password, confirm) — not part
   of the main Save button. Clear the fields on success; on `400`, surface the field error under the right
   input.
5. **Location picker**: country → state → city → thana, cascading, same as the registration form already
   does (reuse that component rather than rebuilding it).

## 3. Verify (browser, buyer token; record results)

| # | Case | Expected |
|---|---|---|
| 1 | Open `/buyer/profile` | loads the real profile, no more dead link |
| 2 | Edit name/description, Save | `200`, form reflects the saved value |
| 3 | Try to edit email or phone | not sent, or sent-but-unchanged — never a visible error for simply loading the form |
| 4 | Upload an avatar | shows immediately, persists on reload |
| 5 | Replace the avatar | new one shows, old one gone (nothing to check client-side, just confirm visually) |
| 6 | Remove the avatar | back to placeholder |
| 7 | Change password with the wrong current password | inline error, not a raw dump |
| 8 | Change password correctly | success message, still logged in (no forced re-login) |
| 9 | No token (if testable) | `401` handled the same as elsewhere |

Report which cases pass, what you changed, and anything in the backend docs that looked wrong or unclear
once you tried it against the real API.
