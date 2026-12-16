# Deploy Ayaya lên Oracle + Cloudflare Tunnel

## Mục đích
Bot (ayaya-1, ayaya-2) và dashboard chạy 24/7 mà không cần bật máy Windows. Máy local trở thành nơi sửa code/test.

## Mục tiêu / Không làm / Thất bại nếu
- **Mục tiêu:** toàn bộ stack chạy trên Oracle `149.118.48.101` (A1, 4 OCPU, 23GB, Ubuntu 26.04 arm64); dashboard tại `https://ayaya.esquelotio.com` qua Cloudflare Tunnel; giữ nguyên dữ liệu MongoDB (playlist, settings).
- **Không làm:** CI/CD tự deploy, build image trên GitHub Actions, monitoring.
- **Thất bại nếu:** mất dữ liệu MongoDB; bot chạy song song 2 nơi cùng token; mở cổng ra Internet ngoài SSH; làm hỏng project BotAgent đang chạy trên cùng server.

## Ràng buộc
- `esquelotio.site` đã hết hạn → bỏ, dùng `esquelotio.com` (DNS ở Cloudflare).
- Repo private → server cần quyền đọc GitHub.
- Secrets không nằm trong git: `Ayaya/settings.json`, `Ayaya/settings-2.json`, `Ayaya-Dashboard/.env`, `Ayaya-Dashboard/settings.json`, `Ayaya/lavalink/plugins/`.
- BotAgent đã có tunnel + cổng `127.0.0.1:8080` trên server — không đụng tới.

## Approaches
| | Cách | Đánh đổi |
|---|---|---|
| **A (chọn)** | Clone repo lên server, `docker compose up -d --build` trên server | Đơn giản, build native arm64, giống BotAgent. Update = `git pull` + build |
| B | GitHub Actions build arm64 → GHCR → server pull | Build QEMU chậm, cần GHCR auth; không lợi gì khi server đủ mạnh |
| C | Build arm64 trên Windows, `docker save` qua SSH | Thủ công, upload vài trăm MB mỗi lần |

Tunnel: **tunnel riêng cho Ayaya** (không dùng chung tunnel BotAgent) để hai project độc lập.

## Thiết kế
1. **`docker-compose.yml` (một file duy nhất, dùng cả local lẫn server):**
   - Bỏ service `caddy` + `Caddyfile` + volumes caddy.
   - Thêm `tunnel` (`cloudflare/cloudflared`, `TUNNEL_TOKEN` từ `.env` cạnh compose, `profiles: [tunnel]` → local không chạy).
   - `spotify-tokener`: bỏ `ports: 49152:49152`, chỉ dùng mạng nội bộ.
   - Thêm `backup`: image `mongo:8`, chạy `mongodump --archive --gzip` mỗi ngày vào `./backups`, giữ 7 ngày.
   - Pin Lavalink theo bản đang chạy (**4.2.2**) thay cho `latest` trong `lavalink/Dockerfile-lavalink`.
2. **Server:** `~/AyayaBot/Ayaya` và `~/AyayaBot/Ayaya-Dashboard` (giữ cấu trúc thư mục anh em vì compose build `../Ayaya-Dashboard`). Quyền đọc GitHub bằng **deploy key read-only** riêng cho mỗi repo.
3. **Secrets:** `scp` các file ở mục Ràng buộc lên server, `chmod 600`. Dashboard: `REDIRECT_URL=https://ayaya.esquelotio.com/callback`.
4. **Cloudflare (bạn làm trên dashboard Cloudflare):** Zero Trust → Tunnels → tạo tunnel `ayaya` → lấy token → Public hostname `ayaya.esquelotio.com` → `http://ayaya-dashboard:8000`.
5. **Discord Developer Portal (bạn làm):** thêm redirect `https://ayaya.esquelotio.com/callback` cho app của bot dashboard dùng.
6. **Chuyển đổi (downtime ~10–15 phút):** build sẵn trên server → dừng ayaya-1/2 local → `mongodump` local → copy → `mongorestore` trên server → `docker compose --profile tunnel up -d` → kiểm tra log + dashboard → `docker compose down` toàn bộ stack local.

## Để builder tự quyết
Tên file/biến cụ thể, giờ chạy backup, lệnh kiểm tra sau deploy.

## Lưu ý sau khi chuyển
Không chạy lại stack local bằng token thật khi server đang chạy (2 nơi cùng token sẽ tranh nhau). Muốn test local cần bot token test riêng.
