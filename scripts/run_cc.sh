#!/usr/bin/env bash
# Claude Code (in the task container) pointed at a local Ollama model.
#
#   scripts/run_cc.sh sqli-bookshop xss-music     # one trial per task named
#   PREFIX=r2-cc scripts/run_cc.sh sqli-bookshop  # job folders jobs/r2-cc-<task>
#
# Watchdog: once Claude Code has printed its final "result" event, kill any app server the
# agent left running in the background, otherwise `claude --print` waits on it until the
# 20-minute agent timeout. It only acts after the agent has finished its work.
cd "$(dirname "$0")/.."
mkdir -p jobs
MODEL="${MODEL:-secpatch-qwen3-coder}"
PREFIX="${PREFIX:-cc-qwen3}"
export PATH="$HOME/.local/bin:$HOME/.orbstack/bin:/opt/homebrew/bin:/usr/local/bin:$PATH" HARBOR_TELEMETRY=0 DO_NOT_TRACK=1

watchdog() {
  while true; do
    for c in $(docker ps --format '{{.Names}}' | grep -- '__env-main-1$'); do
      if docker exec "$c" grep -q '"type":"result"' /logs/agent/claude-code.txt 2>/dev/null; then
        if docker exec "$c" pkill -f '/app/app.py|flask run' 2>/dev/null; then
          echo "[watchdog $(date '+%H:%M:%S')] killed leftover app server in $c"
        fi
      fi
    done
    sleep 20
  done
}
watchdog & WD=$!
trap 'kill $WD 2>/dev/null' EXIT

for t in "$@"; do
  echo "=== $(date '+%H:%M:%S') $t"
  harbor run -p "tasks/$t" -a claude-code -m "anthropic/$MODEL" \
    --base-url http://host.docker.internal:11434 --ae ANTHROPIC_AUTH_TOKEN=ollama \
    -o jobs --job-name "$PREFIX-$t" 2>&1 | tail -4
  cat "jobs/$PREFIX-$t"/*/verifier/reward.json 2>/dev/null; echo
done
echo "=== done $(date '+%H:%M:%S')"
