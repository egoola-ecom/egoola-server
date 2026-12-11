# Adding egoola-chat-service to an existing VPS

This guide adds **egoola-chat-service** (NestJS + socket.io + MongoDB + Redis) to a VPS that is
**already** running egoola-server and egoola-web per [`vps-setup-guide.md`](vps-setup-guide.md). It
does not repeat that guide's steps 1–10 (user, firewall, swap, SSH, Node, pm2, GitHub deploy
keys) — do those first if this is a brand-new server.

The chat service gets its **own subdomain**, not a path under `dev.egoola.com`. Two reasons:

- Its REST routes are bare paths — `/buyer/chats/*`, `/seller/chats/*` — with no `/api/` prefix.
  Put on the same origin as egoola-web, they'd collide with egoola-web's own `/buyer/...` and
  `/seller/...` app pages.
- The client code already expects a separate base URL: egoola-web's `NEXT_PUBLIC_CHAT_API_URL`
  (`src/lib/env.ts`) is distinct from `NEXT_PUBLIC_API_URL`, and the chat service has its own
  `CORS_ORIGINS` setting — it was designed to be called cross-origin, not same-origin.

The result:

```
browser -> Cloudflare DNS -> Nginx (80/443, HTTPS)
  dev.egoola.com       -> (unchanged: Django :8000 / Next.js :3000, see vps-setup-guide.md)
  chat.dev.egoola.com  -> NestJS :3100 (pm2) -> MongoDB :27017, Redis :6379 (same server, localhost only)
```

---

## 0. Values used in this guide

| Name | Value we used for dev | What it is |
|---|---|---|
| `VPS_IP` | same as `dev.egoola.com`'s | The same server — nothing new to provision |
| `CHAT_DOMAIN` | `chat.dev.egoola.com` | The chat service's own subdomain |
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
PUBLIC_BASE_URL=https://chat.dev.egoola.com
```

| Key | Why |
|---|---|
| `DJANGO_JWT_SECRET` | Must be **character-for-character** the same as egoola-server's `DJANGO_SECRET_KEY` (check `~/var/www/backend/egoola-server/.env`). The chat service verifies Django's access tokens locally with this secret — it never calls Django to check a token, so a mismatch fails every request with an auth error, not a clear "wrong secret" message. |
| `DJANGO_API_BASE_URL` | `127.0.0.1`, not the public domain — Django and the chat service are on the same machine, so skip Nginx and the internet round-trip for the chat service's own server-to-server calls (resolving a seller/listing/gig/order). |
| `CORS_ORIGINS` | Only `https://dev.egoola.com` needs to call this cross-origin from a browser. Add egoola-seller's web origin too if it's ever served from a browser; native apps (egoola-app, the Flutter Seller App) aren't affected by CORS at all. |
| `CHAT_ENV=local` | Saves attachments to `UPLOAD_DIR` on this VPS's own disk instead of S3 — same switch as egoola-server's `DJANGO_ENV`. Fine until real traffic needs S3; swap in the `AWS_*` keys and change this to anything else when that day comes. |
| `PUBLIC_BASE_URL` | Must be this service's own public HTTPS URL — a locally-saved attachment's link is built from this, so it must resolve for whoever the file was shared with. |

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

`pm2 status` shows `chat` as `online`. The `curl` should answer with a `401` (unauthenticated,
not a connection error) — that's correct, it means the service is up and its auth guard is
working.

If not: `pm2 logs chat`.

---

## 6. Point the subdomain at this server (Cloudflare DNS)

Same domain, one more record — no new purchase needed.

Cloudflare → **egoola.com** → **DNS** → **Records** → **Add record**:

| Field | Value |
|---|---|
| Type | `A` |
| Name | `chat.dev` |
| IPv4 address | `VPS_IP` (the same IP `dev.egoola.com` already points at) |
| Proxy status | **DNS only** (grey cloud) — for now, so Certbot can reach the server directly |
| TTL | Auto |

### ✅ Check

```bash
dig chat.dev.egoola.com +short
```

Prints `VPS_IP` (can take a few minutes to propagate).

---

## 7. Configure Nginx and get the HTTPS certificate

```bash
sudo nano /etc/nginx/sites-available/egoola-chat-dev
```

```nginx
server {
    listen 80;
    server_name chat.dev.egoola.com;

    add_header X-Robots-Tag "noindex, nofollow" always;

    # Chat attachments saved to disk, while CHAT_ENV=local
    location /uploads/ {
        alias /home/egoola/var/www/chat/uploads/;
    }

    location / {
        proxy_pass http://127.0.0.1:3100;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

The `Upgrade` / `Connection "upgrade"` pair is the one line that matters most here — without it,
Nginx terminates the long-lived socket.io connection as a normal HTTP request and every buyer↔
seller chat silently falls back to REST polling instead of live updates.

```bash
sudo ln -s /etc/nginx/sites-available/egoola-chat-dev /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d chat.dev.egoola.com
```

Certbot edits this file itself (adds `listen 443 ssl` and the redirect) — same as it did for
`dev.egoola.com` in `vps-setup-guide.md` step 16.

### ✅ Check

```bash
curl -I https://chat.dev.egoola.com/buyer/chats
```

`401`, over HTTPS, no certificate warning.

---

## 8. Point the clients at the new service

- **egoola-web** (`~/var/www/frontend/egoola-web`, same server):

  ```bash
  echo 'NEXT_PUBLIC_CHAT_API_URL=https://chat.dev.egoola.com' >> .env.production
  npm run build
  pm2 restart frontend
  ```

  `NEXT_PUBLIC_*` values are baked in at build time (same as `NEXT_PUBLIC_API_URL`) — restarting
  without rebuilding does nothing.

- **egoola-seller** (Seller Web, part of egoola-web) picks up the same `.env.production` value —
  no separate step.

- **egoola-app** / **egoola-seller** (the Flutter apps): point whichever build-time constant or
  `--dart-define` they use for the chat base URL at `https://chat.dev.egoola.com` in the release
  build. (Check each app's `lib/core/constants/env.dart` for the exact flag name.)

---

## 9. Final checks

| Address | Expected |
|---|---|
| `https://chat.dev.egoola.com/buyer/chats` | `401` (needs a real token — that's correct) |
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
| Chat connects but messages don't arrive live, only after refresh | Nginx dropped the WebSocket upgrade | Confirm the `Upgrade`/`Connection "upgrade"` lines are in the chat server block, `sudo nginx -t && sudo systemctl reload nginx` |
| Every request gets `401`, even with a fresh login token | `DJANGO_JWT_SECRET` ≠ egoola-server's `DJANGO_SECRET_KEY` | Compare both `.env` files character-for-character |
| Browser console shows a CORS error calling `chat.dev.egoola.com` | Origin missing from `CORS_ORIGINS` | Add it to the chat service's `.env`, `pm2 restart chat` |
| `pm2 logs chat` shows a Mongo/Redis connection error | `mongod`/`redis-server` not running, or wrong `MONGODB_URI`/`REDIS_URL` | `sudo systemctl status mongod redis-server`; both should be `localhost`, no auth needed for this setup |
| Uploaded chat attachment link 404s | `PUBLIC_BASE_URL` wrong, or Nginx `alias` path ≠ `UPLOAD_DIR` | Make sure both are the exact same full path, and `PUBLIC_BASE_URL` is the real public HTTPS URL |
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
| `/etc/nginx/sites-available/egoola-chat-dev` | `chat.dev.egoola.com` routing, HTTPS (edited by Certbot) |
| `~/.ssh/config` | Adds the `github-chat` entry alongside `github-server`/`github-web` |

To ship new code to the chat service later, the pattern mirrors
[`update-guide.md`](update-guide.md) for egoola-server/egoola-web: `git pull`, `npm ci`,
`npm run build`, `pm2 restart chat`.
