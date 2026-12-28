#!/usr/bin/env bash
# Cập nhật số đo VNDMS rồi chép các tệp CÔNG KHAI sang thư mục phục vụ web (không chép script/ảnh test).
set -uo pipefail
APP=/workspace/kienluong-map; SITE=/workspace/kienluong-site
cd "$APP"
python3 update_data.py || echo "$(date '+%F %T') update_data.py lỗi – giữ dữ liệu cũ"
mkdir -p "$SITE/icons.tmp"
cp index.html official.json manifest.webmanifest sw.js "$SITE/" && cp icons/*.png "$SITE/icons.tmp/" && rm -rf "$SITE/icons" && mv "$SITE/icons.tmp" "$SITE/icons"
echo "$(date '+%F %T') đã xuất bản: $(python3 -c 'import json;print(json.load(open("official.json"))["fetched_at"])')"
