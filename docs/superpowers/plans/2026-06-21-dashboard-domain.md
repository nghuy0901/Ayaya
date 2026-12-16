# Dashboard Domain Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run the Ayaya dashboard in Docker and publish it at `https://dashboard.esquelotio.site`.

**Architecture:** Add dashboard and Caddy services to the existing Ayaya Docker Compose stack. Keep bot and dashboard as separate containers on `ayaya-net`; enable bot IPC to connect through Docker DNS.

**Tech Stack:** Docker Compose, Caddy 2, Python Quart dashboard, Ayaya bot IPC websocket.

---

### Task 1: Add Runtime Files

**Files:**
- Create: `Ayaya/Caddyfile`
- Create: `Ayaya-Dashboard/settings.json`
- Create: `Ayaya-Dashboard/.env`

- [ ] **Step 1: Create Caddy reverse proxy config**

Create `Ayaya/Caddyfile` with:

```caddyfile
dashboard.esquelotio.site {
	reverse_proxy ayaya-dashboard:8000
}
```

- [ ] **Step 2: Create dashboard settings defaults**

Create `Ayaya-Dashboard/settings.json` with blank secret fields so `.env` can provide runtime values:

```json
{
    "host": "",
    "port": "",
    "password": "",
    "client_id": "",
    "client_secret_id": "",
    "secret_key": "",
    "redirect_url": "",
    "logging": {
        "file": {
            "path": "./logs",
            "enable": true
        },
        "level": {
            "dashboard": "INFO"
        },
        "max_history": 30
    }
}
```

- [ ] **Step 3: Create dashboard `.env`**

Create `Ayaya-Dashboard/.env` with `HOST=0.0.0.0`, `PORT=8000`, a shared generated `PASSWORD`, the first bot application client id, a generated `SECRET_KEY`, `REDIRECT_URL=https://dashboard.esquelotio.site/callback`, and `CLIENT_SECRET_ID=` left empty for the owner to fill from Discord Developer Portal.

### Task 2: Add Compose Services

**Files:**
- Modify: `Ayaya/docker-compose.yml`

- [ ] **Step 1: Add `ayaya-dashboard` service**

Add a service that builds from `../Ayaya-Dashboard`, uses `../Ayaya-Dashboard/.env`, mounts `../Ayaya-Dashboard/settings.json`, exposes `8000`, joins `ayaya-net`, and healthchecks `http://localhost:8000/health`.

- [ ] **Step 2: Add `caddy` service and volumes**

Add a `caddy:2-alpine` service that publishes `80:80` and `443:443`, mounts `./Caddyfile`, persists `/data` and `/config`, joins `ayaya-net`, and depends on the dashboard healthcheck. Add `caddy_data` and `caddy_config` named volumes.

### Task 3: Enable Bot IPC

**Files:**
- Modify: `Ayaya/settings.json`
- Modify: `Ayaya/settings-2.json`

- [ ] **Step 1: Update both bot settings files**

Set both `ipc_client` blocks to:

```json
{
    "host": "ayaya-dashboard",
    "port": 8000,
    "password": "the exact generated PASSWORD value written to Ayaya-Dashboard/.env",
    "secure": false,
    "enable": true
}
```

### Task 4: Verify Deployment

**Files:**
- No source files.

- [ ] **Step 1: Validate Compose**

Run:

```powershell
docker compose -f Ayaya/docker-compose.yml config
```

Expected: command exits 0.

- [ ] **Step 2: Build and start services**

Run:

```powershell
docker compose -f Ayaya/docker-compose.yml up -d --build ayaya-dashboard caddy ayaya-1 ayaya-2
```

Expected: dashboard, caddy, and both bots start.

- [ ] **Step 3: Check container status**

Run:

```powershell
docker ps --format "table {{.Names}}\t{{.Ports}}\t{{.Status}}"
```

Expected: `ayaya-dashboard` is healthy, `ayaya-caddy` is up, and ports `80` and `443` are published by Caddy.
