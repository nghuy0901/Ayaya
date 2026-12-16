# Oracle Deploy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Chạy toàn bộ stack Ayaya 24/7 trên Oracle `149.118.48.101`, dashboard tại `https://ayaya.esquelotio.com` qua Cloudflare Tunnel.

**Architecture:** Một `docker-compose.yml` dùng chung local/server; tunnel nằm trong profile `tunnel`. Server clone 2 repo vào `~/AyayaBot/`, build native arm64. Dữ liệu Mongo chuyển bằng `mongodump`/`mongorestore`.

**Tech Stack:** Docker Compose, cloudflared, mongo:8, Lavalink 4.2.2, GitHub deploy keys.

**Spec:** `docs/superpowers/specs/2026-12-16-oracle-deploy-design.md`

## Global Constraints
- SSH: `ssh -i C:/Users/Esquelotio/Downloads/ssh-key-2026-12-11.key ubuntu@149.118.48.101`
- Server dir: `/home/ubuntu/AyayaBot/{Ayaya,Ayaya-Dashboard}`
- Hostname: `ayaya.esquelotio.com` → `http://ayaya-dashboard:8000`; `REDIRECT_URL=https://ayaya.esquelotio.com/callback`
- Lavalink pin: `4.2.2`
- Không publish cổng nào ra `0.0.0.0` trên server; không đụng project `~/BotAgent` / container `botagent-*`.
- Không bao giờ chạy bot ở 2 nơi cùng lúc.

## Review Focus
1. Restore Mongo thiếu dữ liệu → so số document từng collection local vs server (Task 4 Step 4).
2. Tunnel không resolve được `ayaya-dashboard` → tunnel phải ở network `ayaya-net` (Task 1 config check).
3. Server reboot → mọi service `restart: unless-stopped`, docker enabled (Task 2 Step 5).
4. Lỡ mở cổng public → `ss -tlnp` trên server không có cổng mới ngoài 22/111 (Task 4 Step 6).
5. Secrets lọt vào git → `.env`, `backups/` nằm trong `.gitignore` (Task 1 Step 3).

---

### Task 1: Compose cho production

**Files:**
- Modify: `docker-compose.yml`, `lavalink/Dockerfile-lavalink`, `.gitignore`
- Delete: `Caddyfile`

**Interfaces:** Produces: service `tunnel` (profile `tunnel`, env `TUNNEL_TOKEN` từ `.env` cùng thư mục), service `backup` ghi `./backups/ayaya-YYYY-MM-DD.archive.gz`.

- [x] Step 1: Bỏ service `caddy`, volumes `caddy_data`/`caddy_config`, xóa `Caddyfile`; bỏ `ports` của `spotify-tokener`.
- [x] Step 2: Thêm `tunnel` (`cloudflare/cloudflared:latest`, `command: tunnel --no-autoupdate run`, `environment: TUNNEL_TOKEN: ${TUNNEL_TOKEN}`, network `ayaya-net`, `depends_on: ayaya-dashboard healthy`, `profiles: [tunnel]`) và `backup` (`mongo:8`, loop: `mongodump --uri mongodb://admin:admin@ayaya-db:27017 --authenticationDatabase admin --archive=/backups/ayaya-$(date +%F).archive.gz --gzip`, xóa file > 7 ngày, `sleep 86400`; mount `./backups:/backups`; network `ayaya-net`; depends_on `ayaya-db` healthy).
- [x] Step 3: `.gitignore` thêm `.env`, `backups/`; Lavalink `ADD` đổi sang `https://github.com/lavalink-devs/Lavalink/releases/download/4.2.2/Lavalink.jar`.
- [x] Step 4: Verify: `TUNNEL_TOKEN=x docker compose --profile tunnel config -q` → exit 0; `docker compose config --services` không có `caddy`, không có `tunnel` (profile tắt).
- [x] Step 5: Commit + push `main`.

### Task 2: Chuẩn bị server (không chạy bot)

**Interfaces:** Consumes Task 1 đã push. Produces: images build sẵn trên server, secrets tại chỗ.

- [x] Step 1: Trên server `ssh-keygen -t ed25519 -N '' -f ~/.ssh/ayaya_deploy` và `~/.ssh/ayaya_dash_deploy`; từ Windows `gh repo deploy-key add <pub> -R nghuy0901/Ayaya` / `-R nghuy0901/AyayaDashboard` (read-only); `~/.ssh/config` host alias `gh-ayaya`, `gh-ayaya-dash`.
- [x] Step 2: Clone vào `~/AyayaBot/Ayaya`, `~/AyayaBot/Ayaya-Dashboard`.
- [x] Step 3: `scp` `settings.json`, `settings-2.json`, `lavalink/plugins/*`, dashboard `.env` + `settings.json`; `chmod 600` các file secret; sửa `REDIRECT_URL` trong dashboard `.env`.
- [x] Step 4: `docker compose build` → Expected: tất cả service build thành công (arm64). Không `up`.
- [x] Step 5: `systemctl is-enabled docker` → `enabled`.

### Task 3: Việc của người dùng (chặn)
- [x] Cloudflare Zero Trust → Networks → Tunnels → tạo `ayaya` (cloudflared) → copy token → Public hostname `ayaya.esquelotio.com`, service `HTTP`, URL `ayaya-dashboard:8000`.
- [x] Discord Developer Portal → app bot `1026709396715221034` → OAuth2 → Redirects thêm `https://ayaya.esquelotio.com/callback`.
- [x] Ghi token vào server `~/AyayaBot/Ayaya/.env` (`TUNNEL_TOKEN=...`, `chmod 600`).

### Task 4: Cutover

- [x] Step 1: Local: `docker compose stop ayaya-1 ayaya-2`.
- [x] Step 2: Local: `mongodump` (từ container `ayaya-db`, auth admin) → `--archive --gzip` → `scp` lên server.
- [x] Step 3: Server: `docker compose up -d ayaya-db` → `mongorestore --drop --archive --gzip`.
- [x] Step 4: So `countDocuments` mọi collection mọi DB local vs server → Expected: bằng nhau.
- [x] Step 5: Server: `docker compose --profile tunnel up -d` → log ayaya-1/2 có `Logging As`, `Node [DEFAULT] is connected`, `Connected to dashboard!`; `curl https://ayaya.esquelotio.com/health` → 200; `ls backups/` có file hôm nay.
- [x] Step 6: Server `ss -tlnp` không có cổng mới public; `botagent-*` vẫn Up.
- [x] Step 7: Local: `docker compose down` (giữ `data/` local làm bản sao lưu).
