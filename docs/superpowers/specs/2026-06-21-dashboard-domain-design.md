# Dashboard Domain Design

## Goal

Run the Ayaya dashboard from Docker and expose it at `https://dashboard.esquelotio.site`.

## Architecture

The dashboard runs as its own Docker Compose service on the existing `ayaya-net` network. The bot containers connect to the dashboard over Docker DNS at `ayaya-dashboard:8000` using the dashboard IPC websocket endpoint. A Caddy container is the only public HTTP entrypoint and reverse proxies `dashboard.esquelotio.site` to the dashboard service while handling HTTPS certificates automatically.

## Components

- `ayaya-dashboard`: builds from `../Ayaya-Dashboard`, runs Hypercorn on `0.0.0.0:8000`, and exposes port `8000` only inside the Docker network.
- `caddy`: publishes host ports `80` and `443`, stores certificate state in Docker volumes, and proxies all dashboard traffic including websocket upgrades.
- `ayaya-1` and `ayaya-2`: keep their current bot runtime but enable IPC and connect to `ayaya-dashboard:8000`.

## Runtime Configuration

The dashboard reads non-secret defaults from `Ayaya-Dashboard/settings.json` and secret/runtime values from `Ayaya-Dashboard/.env`. Both files are ignored by the dashboard repo. The bot IPC password is shared between both bot settings files and the dashboard `.env` value.

Discord OAuth must be configured outside Docker with this redirect URL:

```text
https://dashboard.esquelotio.site/callback
```

## Verification

Verification checks are:

- `docker compose config` parses successfully from `Ayaya/docker-compose.yml`.
- `ayaya-dashboard` becomes healthy on `/health`.
- `caddy` starts and can reach the dashboard service.
- Bot logs show successful dashboard IPC connections after restart.

