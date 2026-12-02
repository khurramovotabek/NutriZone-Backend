#!/usr/bin/env bash
# Production deploy: ./deploy.sh [backend|frontend|all]   (default: all)
# Backend: pull -> build images -> migrate (old web keeps serving) -> rolling web swap (no 502) -> workers -> health check.
# Frontend: pull -> build in a copy -> swap .next -> pm2 reload of the cluster, one worker at a time (no gap).
set -euo pipefail

ROOT=/opt/nutrizone
TARGET=${1:-all}
log() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }

# Zero-downtime web swap. `up` used to recreate both replicas at once: ~1 min of 502 on every deploy.
# nginx resolves `web` only when (re)loaded, so it is reloaded once the new replicas are up and once the old ones are gone;
# in between, a retiring replica refuses connections and nginx retries the request on another one (proxy_next_upstream).
roll_web() {
  local old new id ok
  old=$($DC ps -q web)
  local count; count=$(echo "$old" | grep -c . || true)
  $DC up -d --no-deps --no-recreate --scale web=$((count > 0 ? count * 2 : 2)) web
  new=$(comm -13 <(echo "$old" | sort) <($DC ps -q web | sort))
  for id in $new; do
    ok=0
    for _ in $(seq 1 60); do
      if docker exec "$id" curl -fsS -o /dev/null http://localhost:8000/health/live 2>/dev/null; then ok=1; break; fi
      sleep 2
    done
    if [ "$ok" != 1 ]; then
      echo "new web replica $id never became live -- removing the new replicas, the old ones keep serving" >&2
      docker logs --tail 40 "$id" >&2 || true
      echo "$new" | xargs -r docker rm -f >/dev/null
      exit 1
    fi
  done
  $DC exec -T nginx nginx -s reload
  sleep 2
  if [ -n "$old" ]; then
    echo "$old" | xargs -r docker stop -t 35 >/dev/null  # gunicorn finishes in-flight requests (graceful_timeout 30 s)
    echo "$old" | xargs -r docker rm >/dev/null
  fi
  $DC exec -T nginx nginx -s reload
}

deploy_backend() {
  log "Backend: git pull"
  cd "$ROOT/backend"
  git pull --ff-only
  DC="docker compose --env-file .env -f docker/compose/docker-compose.prod.yml"
  log "Backend: build"
  $DC build migrate web stt celery_worker_transactional celery_worker_default celery_worker_bulk celery_beat
  log "Backend: migrate + collectstatic"
  # a failing migration stops the deploy here, with the old web replicas still serving
  $DC run --rm -T --no-deps migrate
  log "Backend: speech service (voice messages) -- before web, so the new replicas find it"
  $DC up -d --no-deps stt
  log "Backend: web (rolling -- new replicas next to the old ones, then the old ones retire)"
  roll_web
  log "Backend: workers, beat, the rest"
  $DC up -d --no-deps --remove-orphans celery_worker_transactional celery_worker_default celery_worker_bulk celery_beat
  $DC up -d --no-deps db redis db_backup nginx
  bash "$ROOT/backend/docker/deploy/host-logrotate.sh"  # rotation of the app_logs volume (idempotent)
  log "Backend: health"
  for i in $(seq 1 30); do
    if curl -fsS -o /dev/null -H "X-Forwarded-Proto: https" http://127.0.0.1:8080/health/ready; then echo "ready"; break; fi
    sleep 3
  done
  curl -fsS -o /dev/null -H "X-Forwarded-Proto: https" -w "health/ready %{http_code}\n" http://127.0.0.1:8080/health/ready
  check_workers
  docker image prune -f >/dev/null
  # the build cache grew with every deploy (18.9 GB by 2026-11-09); a week of it keeps rebuilds fast
  docker builder prune -f --filter "until=168h" >/dev/null || true
}

# The web health check says nothing about Celery: on 2026-11-08 an unpinned dependency crash-looped every worker and
# beat while this script still printed "Done". Every worker must answer a ping and beat must stay up without restarts.
check_workers() {
  log "Backend: celery workers + beat"
  local want=3 got=0 beat restarts
  for _ in $(seq 1 30); do
    got=$($DC exec -T celery_worker_default celery -A config inspect ping --timeout 5 2>/dev/null | grep -c "OK" || true)
    [ "$got" -ge "$want" ] && break
    sleep 3
  done
  beat=$($DC ps -q celery_beat)
  sleep 20  # a crash-looping beat restarts within seconds
  restarts=$(docker inspect -f '{{.RestartCount}}' "$beat" 2>/dev/null || echo "?")
  echo "workers answering: $got/$want, beat restarts: $restarts"
  if [ "$got" -lt "$want" ] || [ "$restarts" != "0" ]; then
    echo "CELERY IS NOT HEALTHY -- background jobs (notifications, Telegram, outbox) are not running" >&2
    $DC logs --tail 30 celery_beat celery_worker_default >&2 || true
    exit 1
  fi
}

wait_http() {  # wait_http URL NAME -- up to 60 s for a 200
  for _ in $(seq 1 60); do
    if curl -fsS -o /dev/null --max-time 10 "$1"; then echo "$2 ready"; return 0; fi
    sleep 1
  done
  echo "$2 never answered $1" >&2
  return 1
}

deploy_frontend() {
  log "Frontend: git pull"
  cd "$ROOT/frontend"
  git pull --ff-only
  BUILD="$ROOT/.frontend-build"
  rm -rf "$BUILD"
  mkdir -p "$BUILD"
  # Hard-link node_modules (fast, no extra disk); everything else is a real copy.
  rsync -a --exclude node_modules --exclude .next "$ROOT/frontend/" "$BUILD/"
  cp -al "$ROOT/frontend/node_modules" "$BUILD/node_modules"
  cd "$BUILD"
  FRESH_DEPS=0
  LOCK_SHA=$(sha256sum package-lock.json | cut -d' ' -f1)
  if [ "$LOCK_SHA" != "$(cat "$ROOT/frontend/.deps-lock-sha" 2>/dev/null)" ]; then
    log "Frontend: npm ci (lockfile changed)"
    rm -rf node_modules && npm ci --no-audit --no-fund
    FRESH_DEPS=1
  fi
  log "Frontend: next build"
  npm run build
  log "Frontend: swap + restart"
  if [ "$FRESH_DEPS" = 1 ]; then
    rm -rf "$ROOT/frontend/node_modules.old"
    mv "$ROOT/frontend/node_modules" "$ROOT/frontend/node_modules.old"
    mv node_modules "$ROOT/frontend/node_modules"
    echo "$LOCK_SHA" > "$ROOT/frontend/.deps-lock-sha"
  fi
  # Optimised photos are cached by host nginx (survives deploys), not in .next: Next's own disk cache is off
  # (images.maximumDiskCacheSize: 0 in next.config.ts) because its start-up scan stalled every new photo for 60+ s.
  rm -rf "$ROOT/frontend/.next.old"
  [ -d "$ROOT/frontend/.next" ] && mv "$ROOT/frontend/.next" "$ROOT/frontend/.next.old"
  mv .next "$ROOT/frontend/.next"
  cd "$ROOT/frontend"
  if pm2 jlist | python3 -c 'import json,sys; sys.exit(0 if any(p["name"] == "frontend" and p["pm2_env"]["exec_mode"] == "cluster_mode" for p in json.load(sys.stdin)) else 1)'; then
    # Cluster (ecosystem.config.cjs): workers are replaced one at a time, the others keep serving -- no gap.
    pm2 reload ecosystem.config.cjs --update-env
    # reload keeps the old worker count; bring it to the ecosystem's `instances` (3 -> 2 on 2026-11-25 to save RAM)
    want=$(node -e 'console.log(require("./ecosystem.config.cjs").apps[0].instances)')
    pm2 scale frontend "$want" >/dev/null 2>&1 || true  # "Nothing to do" (already at that count) exits 1
    wait_http http://127.0.0.1:3000/ frontend
  else
    # First switch from the old single process: a standby on :3001 (backup server of host nginx's nz_storefront
    # upstream, docker/deploy/host-nginx-tune.sh) answers while it is replaced by the cluster.
    pm2 delete frontend-standby >/dev/null 2>&1 || true
    pm2 start npm --name frontend-standby --cwd "$ROOT/frontend" -- start -- -p 3001 -H 127.0.0.1 >/dev/null
    wait_http http://127.0.0.1:3001/ standby
    pm2 delete frontend >/dev/null 2>&1 || true
    pm2 start ecosystem.config.cjs
    wait_http http://127.0.0.1:3000/ frontend
    sleep 3  # requests already on the standby finish; :3000 has max_fails=0 in host nginx, so it is used again at once
    pm2 delete frontend-standby >/dev/null
  fi
  pm2 save >/dev/null  # the cluster comes back after a server reboot
  curl -fsS -o /dev/null -w "frontend %{http_code}\n" http://127.0.0.1:3000/
  rm -rf "$BUILD" "$ROOT/frontend/node_modules.old"
  # The page cache keeps HTML for days (host-nginx-tune.sh): the stored pages name the old build's JS chunks -> empty it.
  # nginx treats a missing cache file as a miss; the warm-up below fills it again.
  find /var/cache/nginx/nz_pages -type f -delete 2>/dev/null || true
  # render every sitemap page once in the background, so crawlers and shoppers never hit a cold page
  nohup nice -n 10 bash "$ROOT/backend/docker/deploy/warm-cache.sh" > /root/warm-cache.log 2>&1 < /dev/null &
}

case "$TARGET" in
  backend) deploy_backend ;;
  frontend) deploy_frontend ;;
  all) deploy_backend; deploy_frontend ;;
  *) echo "usage: $0 [backend|frontend|all]"; exit 2 ;;
esac
log "Done"
