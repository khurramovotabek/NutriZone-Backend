#!/usr/bin/env bash
# Warms the storefront's caches: walks sitemap.xml (every page, every language) one request at a time at low priority,
# landing pages first, products last, so crawlers and shoppers never wait for a cold 1.5-5 s render.
# Run in the background by deploy.sh after each frontend deploy and every 6 h by /etc/cron.d/nz-warm-cache
# (docker/deploy/host-nginx-tune.sh). Requests go to this server's own nginx (127.0.0.1) with X-NZ-Warm: 1, which makes
# the page cache render each page afresh and store it ($nz_page_warm) instead of handing back the stored copy.
# Safe to run by hand: `nohup bash docker/deploy/warm-cache.sh > /root/warm-cache.log 2>&1 &`.
set -uo pipefail
exec 9>/run/nz-warm-cache.lock
flock -n 9 || { echo "another warm-up is running"; exit 0; }
SITE="${SITE_URL:-https://nutrizone.uz}"
HOST="${SITE#*://}"; HOST="${HOST%%/*}"
PAUSE="${WARM_PAUSE:-0.15}"
LOCAL=(--resolve "$HOST:443:127.0.0.1" -H "X-NZ-Warm: 1")
# Off the server (or nginx not on 127.0.0.1:443): plain requests still warm Next.js's own data cache.
curl -fsS -o /dev/null --max-time 20 "${LOCAL[@]}" "$SITE/robots.txt" || LOCAL=()
urls=$(curl -fsS --max-time 120 "$SITE/sitemap.xml" | grep -o '<loc>[^<]*</loc>' | sed 's/<[^>]*>//g') || { echo "sitemap unavailable"; exit 0; }
ordered=$( { grep -v '/products/' <<<"$urls"; grep '/products/' <<<"$urls"; } )
n=0; slow=0; start=$(date +%s)
while read -r u; do
  [ -z "$u" ] && continue
  t=$(curl -s -o /dev/null "${LOCAL[@]}" -A "NutriZone-warmup" -H "Accept-Encoding: gzip" --max-time 30 -w "%{time_total}" "$u" || echo 30)
  n=$((n + 1))
  awk -v t="$t" 'BEGIN{exit !(t > 1.5)}' && slow=$((slow + 1))
  sleep "$PAUSE"
done <<<"$ordered"
echo "$(date -Is) warmed $n pages in $(( $(date +%s) - start )) s ($slow took over 1.5 s; local=${#LOCAL[@]})"
