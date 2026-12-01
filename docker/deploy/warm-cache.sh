#!/usr/bin/env bash
# Warms the storefront's caches after a frontend deploy: the swapped .next starts empty, so the first visitor -- often
# Googlebot / Bingbot -- of every page waited 1.5-2.5 s while it rendered. Walks sitemap.xml (every page, every
# language) one request at a time at low priority, landing pages first, products last. Run in the background by
# deploy.sh; safe to run by hand: `nohup bash docker/deploy/warm-cache.sh > /root/warm-cache.log 2>&1 &`.
set -uo pipefail
SITE="${SITE_URL:-https://nutrizone.uz}"
PAUSE="${WARM_PAUSE:-0.15}"
urls=$(curl -fsS --max-time 120 "$SITE/sitemap.xml" | grep -o '<loc>[^<]*</loc>' | sed 's/<[^>]*>//g') || { echo "sitemap unavailable"; exit 0; }
ordered=$( { grep -v '/products/' <<<"$urls"; grep '/products/' <<<"$urls"; } )
n=0; slow=0; start=$(date +%s)
while read -r u; do
  [ -z "$u" ] && continue
  t=$(curl -s -o /dev/null -A "NutriZone-warmup" -H "Accept-Encoding: gzip" --max-time 30 -w "%{time_total}" "$u" || echo 30)
  n=$((n + 1))
  awk -v t="$t" 'BEGIN{exit !(t > 1.5)}' && slow=$((slow + 1))
  sleep "$PAUSE"
done <<<"$ordered"
echo "warmed $n pages in $(( $(date +%s) - start )) s ($slow took over 1.5 s cold)"
