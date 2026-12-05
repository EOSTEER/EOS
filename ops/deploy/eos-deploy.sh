#!/usr/bin/env bash
# eos-deploy - automatické nasadenie EOS na server (ADR-0032).
#
# Spúšťa ho časovač systemd (eos-deploy.timer) pod používateľom eos.
# Keď je na origin/main nový commit:
#   1. otestuje ho v samostatnom pracovnom priečinku (celá sada, bez preskočených testov),
#   2. až potom posunie /home/eos/eos dopredu (iba fast-forward, nikdy reset),
#   3. doinštaluje závislosti, reštartuje eos-ui a overí, že odpovedá.
# Pri zlyhaní ostane bežať doterajšia verzia a na nástenku (/stav) príde správa pre Robina.
# Ten istý commit sa po zlyhaní neskúša znova, kým nepríde nový.
#
# Inštalácia a nastavenie: docs/manual/SERVER.md, krok 7.
set -euo pipefail

APP_DIR="${EOS_APP_DIR:-/home/eos/eos}"
STATE_DIR="${EOS_DEPLOY_STATE:-$HOME/.cache/eos-deploy}"
BRANCH="${EOS_DEPLOY_BRANCH:-main}"
EXTRAS="${EOS_DEPLOY_EXTRAS:-ui,import,ai,cloudflare,pdf}"
SERVICE="${EOS_SERVICE:-eos-ui.service}"
RESTART_CMD="${EOS_RESTART_CMD:-sudo -n /usr/bin/systemctl restart $SERVICE}"
HEALTH_URL="${EOS_HEALTH_URL:-http://127.0.0.1:8000/}"
HEALTH_HOST="${EOS_HEALTH_HOST:-}"        # hlavička Host z EOS_ALLOWED_HOSTS
HEALTH_WAIT="${EOS_HEALTH_WAIT:-30}"

log() { echo "eos-deploy: $*"; }

mkdir -p "$STATE_DIR"
exec 9>"$STATE_DIR/lock"
flock -n 9 || { log "iné nasadenie práve beží"; exit 0; }

cd "$APP_DIR"
git fetch --quiet origin "$BRANCH"
old=$(git rev-parse HEAD)
new=$(git rev-parse "origin/$BRANCH")
short=$(git rev-parse --short "$new")

[ "$old" = "$new" ] && exit 0
if [ -f "$STATE_DIR/failed" ] && [ "$(cat "$STATE_DIR/failed")" = "$new" ]; then
  exit 0    # tento commit už zlyhal a správa je na nástenke
fi

report_failure() {   # $1 = téma, $2 = text, stdin nepoužíva
  log "ZLYHALO: $1"
  echo "$new" > "$STATE_DIR/failed"
  "$APP_DIR/.venv/bin/python" -m scripts.status nova \
    --autor agent --pre robino --typ kontrola --zavaznost blokuje --vetva "$BRANCH" \
    --tema "Nasadenie $short zlyhalo: $1" --text "$2" \
    || log "správu na nástenku sa nepodarilo zapísať"
  exit 1
}

if ! git merge-base --is-ancestor "$old" "$new"; then
  report_failure "server nie je predok main" \
"Na serveri je commit $(git rev-parse --short "$old"), ktorý nie je v origin/$BRANCH (lokálny commit na serveri alebo prepísaná história). Automatické nasadenie sa zastavilo a server beží na doterajšej verzii.
Riešenie: na serveri ako eos 'git -C $APP_DIR status' a 'git log origin/$BRANCH..HEAD', lokálne zmeny presuň do pull requestu."
fi

# 1. Test nového commitu mimo bežiacej aplikácie
WT="$STATE_DIR/worktree"
VENV="$STATE_DIR/venv"
git worktree remove --force "$WT" 2>/dev/null || rm -rf "$WT"
git worktree prune
git worktree add --quiet --detach "$WT" "$new"
[ -x "$VENV/bin/python" ] || "$APP_DIR/.venv/bin/python" -m venv "$VENV"

log "testujem $short"
if ! (cd "$WT" && "$VENV/bin/python" -m pip install --quiet -e ".[$EXTRAS]") > "$STATE_DIR/pip-test.log" 2>&1; then
  report_failure "inštalácia závislostí" "pip install pre commit $short zlyhal. Posledné riadky:
$(tail -n 15 "$STATE_DIR/pip-test.log")"
fi
set +e
(cd "$WT" && "$VENV/bin/python" -m unittest discover -s tests) > "$STATE_DIR/test.log" 2>&1
rc=$?
set -e
result=$(tail -n 1 "$STATE_DIR/test.log")
if [ $rc -ne 0 ] || [ "$result" != "OK" ]; then
  report_failure "testy" "Testy commitu $short na serveri neprešli (výsledok: $result). Server beží na doterajšej verzii.
Posledné riadky:
$(tail -n 25 "$STATE_DIR/test.log")"
fi
git worktree remove --force "$WT"

# 2. Posun aplikácie (iba fast-forward)
log "nasadzujem $(git rev-parse --short "$old")..$short"
git merge --ff-only --quiet "$new"
if ! "$APP_DIR/.venv/bin/python" -m pip install --quiet -e ".[$EXTRAS]" > "$STATE_DIR/pip.log" 2>&1; then
  report_failure "inštalácia do .venv" "Kód je na $short, ale pip install v $APP_DIR/.venv zlyhal a služba sa NEREŠTARTOVALA. Beží ešte stará verzia z pamäte, ďalší reštart ju môže zhodiť.
Posledné riadky:
$(tail -n 15 "$STATE_DIR/pip.log")"
fi

# 3. Reštart a kontrola, že odpovedá
$RESTART_CMD
header=()
[ -n "$HEALTH_HOST" ] && header=(-H "Host: $HEALTH_HOST")
for _ in $(seq 1 "$HEALTH_WAIT"); do
  code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 ${header[@]+"${header[@]}"} "$HEALTH_URL" || true)
  if [ -n "$code" ] && [ "$code" != "000" ] && [ "$code" -lt 500 ]; then
    rm -f "$STATE_DIR/failed"
    log "nasadené $short (HTTP $code)"
    exit 0
  fi
  sleep 1
done
report_failure "služba neodpovedá" "Commit $short prešiel testami a je nasadený, ale $SERVICE po reštarte do ${HEALTH_WAIT} s neodpovedá (posledný kód: ${code:-žiadny}).
Riešenie: 'journalctl -u $SERVICE -n 50'. Návrat na predchádzajúcu verziu cez pull request s revertom."
