#!/usr/bin/env bash
# Run SecPatch on this Mac with Docker (OrbStack) and a local model in Ollama.
#
#   scripts/run_local.sh check                  # oracle must score 1, untouched app 0
#   scripts/run_local.sh model [tag] [tasks]    # run a local model, default qwen3-coder:30b on all tasks
#
# Examples:
#   scripts/run_local.sh model qwen3-coder:30b tasks/sqli-bookshop
#   scripts/run_local.sh model gpt-oss:20b
#
# Results land in jobs/<timestamp>/. Each trial's verifier/details.json shows which
# functional checks failed and which exploits got through.
set -euo pipefail
cd "$(dirname "$0")/.."

MODE="${1:-check}"
MODEL="${2:-qwen3-coder:30b}"
TASKS="${3:-tasks}"
export HARBOR_TELEMETRY=0 DO_NOT_TRACK=1

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing: $1 ($2)"; exit 1; }; }
need docker "install OrbStack and make sure it is running"
docker info >/dev/null 2>&1 || { echo "Docker is not running. Open OrbStack first."; exit 1; }
need uv "brew install uv"
command -v harbor >/dev/null 2>&1 || uv tool install harbor
command -v harbor >/dev/null 2>&1 || export PATH="$HOME/.local/bin:$PATH"

if [ "$MODE" = "check" ]; then
  echo "== Reference patch (expect reward 1)"
  harbor run -p tasks/sqli-bookshop -a oracle -o jobs
  echo "== Untouched app (expect reward 0)"
  harbor run -p tasks/sqli-bookshop -a nop -o jobs
  exit 0
fi

if [ "$MODE" = "model" ]; then
  need ollama "brew install ollama"
  if ! curl -s http://localhost:11434/api/version >/dev/null; then
    echo "Starting Ollama with a 32K context window (agents need more than the default)."
    OLLAMA_CONTEXT_LENGTH=32768 nohup ollama serve >/tmp/ollama.log 2>&1 &
    sleep 3
  fi
  ollama pull "$MODEL"
  # terminus-2 is Harbor's built-in agent. It runs on the Mac and sends shell commands
  # into the task container, so the model is reached on localhost.
  harbor run -p "$TASKS" -a terminus-2 -m "ollama_chat/$MODEL" \
    --ak api_base=http://localhost:11434 -n 1 -o jobs
  exit 0
fi

echo "usage: $0 check | model [ollama-tag] [task-or-tasks-dir]"
exit 1
