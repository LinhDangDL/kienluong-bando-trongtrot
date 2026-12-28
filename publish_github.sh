#!/usr/bin/env bash
# Xuất bản lần đầu lên GitHub Pages (chạy SAU khi đã: gh auth login -h github.com -p https -w -s workflow)
# Dùng: ./publish_github.sh [tên-repo]   (mặc định kienluong-bando-trongtrot)
set -euo pipefail
REPO="${1:-kienluong-bando-trongtrot}"
cd "$(dirname "$0")"
gh auth status >/dev/null
OWNER="$(gh api user -q .login)"
gh auth setup-git
[ -d .git ] || git init -b main
git add -A
git -c user.name="$OWNER" -c user.email="$OWNER@users.noreply.github.com" commit -m "Bản đồ trồng trọt Kiên Lương – bản tự động" || true
if ! gh repo view "$OWNER/$REPO" >/dev/null 2>&1; then
  gh repo create "$OWNER/$REPO" --public --source=. --remote=origin --description "Bản đồ số trồng trọt Kiên Lương – số đo VNDMS tự cập nhật mỗi giờ"
fi
git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$OWNER/$REPO.git"
git push -u origin main
# Bật GitHub Pages với nguồn = GitHub Actions
gh api -X POST "repos/$OWNER/$REPO/pages" -f build_type=workflow >/dev/null 2>&1 || \
  gh api -X PUT "repos/$OWNER/$REPO/pages" -f build_type=workflow >/dev/null
gh workflow enable update.yml -R "$OWNER/$REPO" || true
sleep 5
gh workflow run update.yml -R "$OWNER/$REPO" --ref main
sleep 10
RUN_ID="$(gh run list -R "$OWNER/$REPO" --workflow update.yml -L 1 --json databaseId -q '.[0].databaseId')"
gh run watch "$RUN_ID" -R "$OWNER/$REPO" --exit-status || echo "Workflow lỗi – xem: gh run view $RUN_ID -R $OWNER/$REPO --log-failed"
URL="https://$OWNER.github.io/$REPO/"
echo "Trang: $URL"
for f in "" official.json manifest.webmanifest sw.js; do
  printf "%-22s %s\n" "/$f" "$(curl -s -o /dev/null -w '%{http_code}' "$URL$f?t=$(date +%s)")"
done
curl -s "${URL}official.json?t=$(date +%s)" | python3 -c 'import json,sys;d=json.load(sys.stdin);print("fetched_at:",d["fetched_at"],"| trạm có số:",sum(1 for s in d["stations"] if s["value"] is not None))'
