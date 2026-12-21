#!/usr/bin/env bash
# One-shot local run on a Mac: Docker check, local model, two agent harnesses.
#
#   scripts/run_all.sh            # runs in the foreground
#   nohup scripts/run_all.sh &    # keeps going after Terminal closes; log in jobs/run_all.log
#
# Stages:
#   1. Harbor oracle (expect 1) and no-op agent (expect 0) on one task
#   2. Pull qwen3-coder:30b and make a 32K-context copy for agent use
#   3. Harbor's terminus-2 agent with the local model on all 20 tasks
#   4. Claude Code as the agent, pointed at the same local model, on one task per class
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p jobs
LOG=jobs/run_all.log
exec > >(tee -a "$LOG") 2>&1
export HARBOR_TELEMETRY=0 DO_NOT_TRACK=1 PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

BASE_MODEL="${BASE_MODEL:-qwen3-coder:30b}"
MODEL="secpatch-qwen3-coder"
stage() { echo; echo "=== [$(date '+%H:%M:%S')] $*"; }

stage "0. Tools"
docker info >/dev/null 2>&1 || { echo "Docker is not running. Open OrbStack and rerun."; exit 1; }
command -v uv >/dev/null || brew install uv
command -v harbor >/dev/null || uv tool install harbor
command -v ollama >/dev/null || brew install ollama
harbor --version 2>/dev/null | head -1; ollama --version | head -1

stage "1. Container check: oracle (expect 1) and nop (expect 0)"
harbor run -p tasks/sqli-bookshop -a oracle -o jobs
harbor run -p tasks/sqli-bookshop -a nop -o jobs

stage "2. Model"
if ! curl -s http://localhost:11434/api/version >/dev/null; then
  nohup ollama serve >jobs/ollama.log 2>&1 &
  sleep 4
fi
ollama pull "$BASE_MODEL"
printf 'FROM %s\nPARAMETER num_ctx 32768\n' "$BASE_MODEL" > jobs/Modelfile
ollama create "$MODEL" -f jobs/Modelfile

stage "3. terminus-2 + $MODEL on all 20 tasks"
harbor run -p tasks -a terminus-2 -m "ollama_chat/$MODEL" --ak api_base=http://localhost:11434 -n 1 -o jobs

stage "4. Claude Code + $MODEL on one task per class (experimental)"
for t in sqli traversal cmdi xss idor; do
  harbor run -p "tasks/$t-bookshop" -a claude-code -m "anthropic/$MODEL" \
    --base-url http://host.docker.internal:11434 --ae ANTHROPIC_AUTH_TOKEN=ollama -o jobs \
    || echo "claude-code run on $t-bookshop failed"
done

stage "Done. Results are in jobs/."
