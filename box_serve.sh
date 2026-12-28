#!/usr/bin/env bash
# Chạy trang công khai từ box: máy chủ tĩnh (127.0.0.1:8780) + Cloudflare Quick Tunnel (không cần tài khoản)
# + vòng lặp cập nhật mỗi giờ. Chạy lại script này sau khi box khởi động lại (địa chỉ sẽ ĐỔI).
APP=/workspace/kienluong-map; SITE=/workspace/kienluong-site; LOG=/workspace/kienluong-logs; CF=/workspace/bin/cloudflared
mkdir -p "$SITE" "$LOG"
bash "$APP/box_publish.sh" >> "$LOG/update.log" 2>&1
pgrep -f "http.server 8780" >/dev/null || nohup python3 -m http.server 8780 --bind 127.0.0.1 --directory "$SITE" >> "$LOG/http.log" 2>&1 &
# Đường hầm Cloudflare (tùy chọn, TUNNEL=1): mạng box hiện chặn cổng 7844 nên không dùng được.
if [ "${TUNNEL:-0}" = "1" ] && ! pgrep -f "cloudflared tunnel --url http://127.0.0.1:8780" >/dev/null; then
  : > "$LOG/tunnel.log"
  nohup "$CF" tunnel --no-autoupdate --url http://127.0.0.1:8780 >> "$LOG/tunnel.log" 2>&1 &
fi
if ! pgrep -f "kienluong-hourly-loop" >/dev/null; then
  nohup bash -c 'exec -a kienluong-hourly-loop bash -c "while true; do sleep \$((3600 - \$(date +%s) % 3600 + 600)); bash '"$APP"'/box_publish.sh; done"' >> "$LOG/update.log" 2>&1 &
fi
[ "${TUNNEL:-0}" = "1" ] && for i in $(seq 1 30); do URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG/tunnel.log" | tail -1); [ -n "$URL" ] && break; sleep 2; done
[ "${TUNNEL:-0}" = "1" ] && echo "${URL:-chưa có địa chỉ – xem $LOG/tunnel.log}" | tee "$APP/PUBLIC_URL.txt" || echo "Trang nội bộ: http://127.0.0.1:8780 (cập nhật số đo mỗi giờ)"
