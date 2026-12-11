# Adding egoola-chat-service to an existing VPS

This guide adds **egoola-chat-service** (NestJS + socket.io + MongoDB + Redis) to a VPS that is
**already** running egoola-server and egoola-web per [`vps-setup-guide.md`](vps-setup-guide.md). It
does not repeat that guide's steps 1–10 (user, firewall, swap, SSH, Node, pm2, GitHub deploy
keys) — do those first if this is a brand-new server.

The chat service is reachable at **`https://dev.egoola.com/ct`** — a path under the existing
domain, not its own subdomain. (`/ct`, not `/chat` — egoola-web's own buyer/seller pages already
use `/chat`-ish routes for their inbox UI, so a distinct prefix avoids any confusion between
"the page" and "the API path".) Nginx strips the `/ct` prefix before proxying, so:

- Its REST routes stay bare on the backend (`/buyer/chats/*`, `/seller/chats/*`, no `/api/`
  prefix) — Nginx is what makes them appear at `/ct/buyer/chats/*` etc. to the browser, so they
  never collide with egoola-web's own `/buyer/...`/`/seller/...` app pages, which Nginx still
  sends to Next.js untouched.
- No new DNS record and no new TLS certificate — `dev.egoola.com`'s existing certificate already
  covers any path under it. This also makes the chat API same-origin with the frontend, so the
  browser calls it with no CORS preflight at all (`CORS_ORIGINS` in the chat service's own `.env`
  still matters for non-browser callers, so it's still set).
- socket.io's HTTP path and its logical namespace are two different things. The gateway's
  namespace stays `/chat` (`ChatGateway`'s `@WebSocketGateway({ namespace: '/chat' })` is
  unchanged, and unrelated to this URL prefix); what moves is the **engine.io HTTP path** the
  client polls/upgrades on, which becomes `/ct/socket.io` instead of the default `/socket.io` —
  egoola-web's `connectChatSocket()` (`src/lib/chat-socket.ts`) derives this from
  `CHAT_API_BASE_URL`'s own path automatically, so it keeps working whether that URL is a bare
  domain or carries a path.

The result:

```
browser -> Cloudflare DNS -> Nginx (80/443, HTTPS)
  dev.egoola.com                -> (unchanged) /api/ /admin/ /static/ -> Django :8000
                                    /media/                            -> files on disk
  dev.egoola.com/ct/socket.io   -> NestJS :3100 engine.io (pm2)
  dev.egoola.com/ct/            -> NestJS :3100 REST + uploads (pm2) -> MongoDB :27017, Redis :6379
  dev.egoola.com (everything else) -> Next.js :3000 (pm2, unchanged)
```

---

## 0. Values used in this guide

| Name | Value we used for dev | What it is |
|---|---|---|
| `VPS_IP` | same as `dev.egoola.com`'s | The same server — nothing new to provision |
| `CHAT_PATH` | `/ct` | Path under `dev.egoola.com` the chat service answers on — no new domain |
| `CHAT_DIR` | `/home/egoola/var/www/chat` | Where the repo is cloned |
| `CHAT_PORT` | `3100` | Only reachable from inside the server; Nginx proxies to it |

---

## 1. Install MongoDB and Redis

**What:** The two databases the chat service needs — MongoDB for chats/messages, Redis for
presence and socket.io's cross-instance adapter.

**Why not Docker:** `docker-compose.yml` in the repo is explicitly for local development only
(`docker compose up -d` + `npm run start:dev`). On a VPS we install them as regular system
services, the same way Postgres was installed for egoola-server — one less moving part, and they
start at boot without a separate `docker compose up`.

```bash
# Check your Ubuntu codename first — Mongo's apt repo only ships a few of them
lsb_release -cs

curl -fsSL https://pgp.mongodb.com/server-7.0.asc | sudo gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor
echo "deb [signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg] https://repo.mongodb.org/apt/ubuntu $(lsb_release -cs)/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list
sudo apt update
sudo apt install -y mongodb-org redis-server
sudo systemctl enable --now mongod redis-server
```

> If `lsb_release -cs` prints a codename Mongo's repo doesn't have (check
> [mongodb.com's install docs](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-ubuntu/)
> for the current list), use the newest codename Mongo does support instead of your exact Ubuntu
> version — Mongo's packages are not kernel-specific.

### ✅ Check

```bash
sudo systemctl status mongod redis-server --no-pager
```

Both `active (running)`. Neither should be reachable from outside the server — do **not** open
`27017` or `6379` in the firewall; they default to listening on `127.0.0.1` only.

---

## 2. Give the server a third GitHub deploy key

**Why:** Same reasoning as egoola-server/egoola-web in `vps-setup-guide.md` step 9 — one
read-only key per private repo, nothing shared.

```bash
ssh-keygen -t ed25519 -C "egoola-dev-chat" -f ~/.ssh/egoola_chat -N ""

cat >> ~/.ssh/config <<'EOF'

Host github-chat
    HostName github.com
    User git
    IdentityFile ~/.ssh/egoola_chat
    IdentitiesOnly yes
EOF
chmod 600 ~/.ssh/config

cat ~/.ssh/egoola_chat.pub
```

Paste that into GitHub → **egoola-ecom/egoola-chat-service** → **Settings** → **Deploy keys** →
**Add deploy key** — title `egoola-dev-vps`, **write access OFF**.

### ✅ Check

```bash
ssh -T github-chat
```

→ `Hi egoola-ecom/egoola-chat-service! You've successfully authenticated...`

---

## 3. Clone and build the service

```bash
mkdir -p ~/var/www/chat
cd ~/var/www/chat
git clone git@github-chat:egoola-ecom/egoola-chat-service.git .
npm ci
npm run build
```

`npm run build` runs `nest build`, compiling `src/` to `dist/`. `dist/main.js` is what pm2 will run.

### ✅ Check

```bash
ls dist/main.js
```

---

## 4. Create the `.env` file

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

Set:

```env
DJANGO_JWT_SECRET=<exactly egoola-server's DJANGO_SECRET_KEY on this VPS>
DJANGO_API_BASE_URL=http://127.0.0.1:8000/api/v1

MONGODB_URI=mongodb://localhost:27017/egoola_chat
REDIS_URL=redis://localhost:6379

PORT=3100
CORS_ORIGINS=https://dev.egoola.com

CHAT_ENV=local
UPLOAD_DIR=/home/egoola/var/www/chat/uploads
PUBLIC_BASE_URL=https://dev.egoola.com/ct
```

| Key | Why |
|---|---|
| `DJANGO_JWT_SECRET` | Must be **character-for-character** the same as egoola-server's `DJANGO_SECRET_KEY` (check `~/var/www/backend/egoola-server/.env`). The chat service verifies Django's access tokens locally with this secret — it never calls Django to check a token, so a mismatch fails every request with an auth error, not a clear "wrong secret" message. |
| `DJANGO_API_BASE_URL` | `127.0.0.1`, not the public domain — Django and the chat service are on the same machine, so skip Nginx and the internet round-trip for the chat service's own server-to-server calls (resolving a seller/listing/gig/order). |
| `CORS_ORIGINS` | Only `https://dev.egoola.com` needs to call this cross-origin from a browser. Add egoola-seller's web origin too if it's ever served from a browser; native apps (egoola-app, the Flutter Seller App) aren't affected by CORS at all. |
| `CHAT_ENV=local` | Saves attachments to `UPLOAD_DIR` on this VPS's own disk instead of S3 — same switch as egoola-server's `DJANGO_ENV`. Fine until real traffic needs S3; swap in the `AWS_*` keys and change this to anything else when that day comes. |
| `PUBLIC_BASE_URL` | Must be this service's own public HTTPS URL, path included — a locally-saved attachment's link is built from this, so it must resolve for whoever the file was shared with. |

### ✅ Check

```bash
mkdir -p uploads
cat .env
```

Every value above is filled in, no placeholder text left.

---

## 5. Run it with pm2

**Why pm2 and not systemd:** egoola-web already uses pm2 on this server (`vps-setup-guide.md`
step 13), so there's no new process manager to learn — `chat` just becomes a second pm2 app
alongside `frontend`.

```bash
cd ~/var/www/chat
pm2 start dist/main.js --name chat
pm2 save
```

`pm2 startup systemd` was already run once for `frontend` — it's global to the `egoola` user, so
it doesn't need to be run again for this app.

### ✅ Check

```bash
pm2 status
curl -I http://127.0.0.1:3100/buyer/chats
```

(Still the service's bare root path — `/buyer/chats`, not `/ct/buyer/chats` — this `curl` goes
straight to port 3100, before Nginx adds the `/ct` prefix.)

`pm2 status` shows `chat` as `online`. The `curl` should answer with a `401` (unauthenticated,
not a connection error) — that's correct, it means the service is up and its auth guard is
working.

If not: `pm2 logs chat`.

---

## 6. No new DNS record needed

`dev.egoola.com` already resolves to this server and already has a valid certificate — a path
under it needs neither a new DNS record nor a new Certbot run. Skip straight to step 7.

---

## 7. Add the chat service to the existing Nginx site

**What:** Two new `location` blocks in the **same** site file `vps-setup-guide.md` step 14
already created for `dev.egoola.com` — not a new server block, not a new file.

```bash
sudo nano /etc/nginx/sites-available/egoola-dev
```

Add these two blocks *inside* the existing `server { server_name dev.egoola.com; ... }` block
(order relative to the other `location` blocks doesn't matter — Nginx always picks the longest
matching prefix, and nothing else there starts with `/ct`):

```nginx
    # socket.io's own HTTP path (long-lived, separate from the REST block below —
    # must come first only by convention, Nginx would pick it correctly either way)
    location /ct/socket.io/ {
        proxy_pass http://127.0.0.1:3100/socket.io/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Chat REST API + uploaded attachments ("/ct/uploads/..." -> backend's own "/uploads/...")
    location /ct/ {
        proxy_pass http://127.0.0.1:3100/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
```

The `Upgrade` / `Connection "upgrade"` pair on the `/ct/socket.io/` block is the one line that
matters most — without it, Nginx terminates the long-lived socket.io connection as a normal HTTP
request and every buyer↔seller chat silently falls back to polling instead of live updates. Both
`proxy_pass` targets end in `/` to match their `location`'s trailing `/` — that's what makes
Nginx strip the `/ct` (and `/ct/socket.io`) prefix before forwarding, so the chat service
itself never needs to know about the prefix.

```bash
sudo nginx -t && sudo systemctl reload nginx
```

### ✅ Check

```bash
curl -I https://dev.egoola.com/ct/buyer/chats
```

`401` (unauthenticated, not a connection error — that's correct), over the site's existing
HTTPS, no certificate warning.

---

## 8. Point the clients at the new service

- **egoola-web** (`~/var/www/frontend/egoola-web`, same server):

  ```bash
  echo 'NEXT_PUBLIC_CHAT_API_URL=https://dev.egoola.com/ct' >> .env.production
  npm run build
  pm2 restart frontend
  ```

  `NEXT_PUBLIC_*` values are baked in at build time (same as `NEXT_PUBLIC_API_URL`) — restarting
  without rebuilding does nothing. `src/lib/chat-socket.ts`'s `connectChatSocket()` derives the
  socket.io path from this URL automatically (whether it's a bare domain or carries a path like
  this one), so no extra wiring is needed there.

- **egoola-seller** (Seller Web, part of egoola-web) picks up the same `.env.production` value —
  no separate step.

- **egoola-app** / **egoola-seller** (the Flutter apps): point whichever build-time constant or
  `--dart-define` they use for the chat base URL at `https://dev.egoola.com/ct` in the release
  build. (Check each app's `lib/core/constants/env.dart` for the exact flag name, and make sure
  its own socket.io setup appends `/socket.io` from that URL's path, same reasoning as the web
  client's fix above — not the engine.io default.)

---

## 9. Final checks

| Address | Expected |
|---|---|
| `https://dev.egoola.com/ct/buyer/chats` | `401` (needs a real token — that's correct) |
| Sign in on `https://dev.egoola.com` as a buyer and a seller, open a chat between them | Messages appear live on both sides without a page refresh |
| `pm2 status` | `frontend` and `chat` both `online` |
| `sudo systemctl status mongod redis-server --no-pager` | both `active (running)` |

Reboot test:

```bash
sudo reboot
```

Wait a minute, log back in, then confirm everything came back:

```bash
sudo systemctl status mongod redis-server nginx --no-pager
pm2 status
```

---

## Troubleshooting

| You see | Most likely cause | Fix |
|---|---|---|
| Chat connects but messages don't arrive live, only after refresh | Nginx dropped the WebSocket upgrade on `/ct/socket.io/`, or the client is still requesting the default `/socket.io` path | Confirm the `Upgrade`/`Connection "upgrade"` lines are on the `/ct/socket.io/` block, `sudo nginx -t && sudo systemctl reload nginx`; confirm the client's `path` option matches (`connectChatSocket()` derives it from `CHAT_API_BASE_URL` automatically) |
| Every request gets `401`, even with a fresh login token | `DJANGO_JWT_SECRET` ≠ egoola-server's `DJANGO_SECRET_KEY` | Compare both `.env` files character-for-character |
| Browser console shows a CORS error calling `/ct/...` | Origin missing from `CORS_ORIGINS` (shouldn't happen for same-origin browser calls, but matters for non-browser callers) | Add it to the chat service's `.env`, `pm2 restart chat` |
| `pm2 logs chat` shows a Mongo/Redis connection error | `mongod`/`redis-server` not running, or wrong `MONGODB_URI`/`REDIS_URL` | `sudo systemctl status mongod redis-server`; both should be `localhost`, no auth needed for this setup |
| Uploaded chat attachment link 404s | `PUBLIC_BASE_URL` wrong, or the `/ct/` Nginx block's `proxy_pass` doesn't end in `/` | Make sure `PUBLIC_BASE_URL` is `https://dev.egoola.com/ct` exactly, and both `proxy_pass` lines in the Nginx blocks end with a trailing `/` |
| Frontend still calls `localhost:3100` | `.env.production` missing the chat URL, or not rebuilt | Step 8, then `npm run build` and `pm2 restart frontend` |

---

## Quick reference

```bash
# Restart
pm2 restart chat
sudo systemctl restart mongod redis-server
sudo nginx -t && sudo systemctl reload nginx

# Logs
pm2 logs chat
sudo journalctl -u mongod -n 50 --no-pager
sudo tail -f /var/log/nginx/error.log

# Mongo / Redis console
mongosh egoola_chat
redis-cli
```

| File | Purpose |
|---|---|
| `CHAT_DIR/.env` | Chat service settings and secrets |
| `/etc/nginx/sites-available/egoola-dev` | Same file as `dev.egoola.com`'s own routing — the `/ct/` and `/ct/socket.io/` blocks live here too |
| `~/.ssh/config` | Adds the `github-chat` entry alongside `github-server`/`github-web` |

To ship new code to the chat service later, the pattern mirrors
[`update-guide.md`](update-guide.md) for egoola-server/egoola-web: `git pull`, `npm ci`,
`npm run build`, `pm2 restart chat`.
