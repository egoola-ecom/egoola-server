# Deployment

How to run egoola-server (Django), egoola-web (Next.js), and egoola-chat-service (NestJS) on a
Linux VPS behind Nginx, with PostgreSQL, MongoDB, Redis, and HTTPS. Written from the
`dev.egoola.com` setup on a Hostinger KVM 1 (Ubuntu 26.04).

| Document | Use it when |
|---|---|
| [`vps-setup-guide.md`](vps-setup-guide.md) | You have a **new, empty server** and want egoola-server + egoola-web running: user, firewall, swap, SSH, Postgres, GitHub deploy keys, uv, Gunicorn, pm2, Nginx, Cloudflare DNS, Certbot. |
| [`chat-service-setup-guide.md`](chat-service-setup-guide.md) | egoola-server + egoola-web are already running and you want to **add egoola-chat-service** (MongoDB, Redis, served at `dev.egoola.com/ct`) to the same VPS. |
| [`update-guide.md`](update-guide.md) | The server is **already running** and you want to ship new code, change settings, roll back, restore a backup, or do routine maintenance. |

The setup in one picture:

```
browser -> Cloudflare DNS -> Nginx (80/443, HTTPS)
  dev.egoola.com       |-- /api/ /admin/ /static/ -> Gunicorn :8000 -> Django -> PostgreSQL :5432
                        |-- /media/                -> files on disk (backend/media)
                        |-- /ct/ /ct/socket.io/ -> NestJS :3100 (pm2) -> MongoDB :27017, Redis :6379
                        '-- everything else        -> Next.js :3000 (pm2)
```

No secrets belong in these documents. Passwords, keys and tokens live only in the server's `.env` files and in your
password manager.
