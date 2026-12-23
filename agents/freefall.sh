#!/bin/bash
# Freefall with a free local model, on a Mac. Run this in the Terminal app.
#   agents/freefall.sh check     permissions and setup. Touches nothing
#   agents/freefall.sh look      dry run: says what it would do, clicks nothing
#   agents/freefall.sh practice  Jump Desk, seed 1. Controls the mouse and keyboard
#   agents/freefall.sh 2         an official run (seed 2, 4 or 5). Controls the mouse and keyboard
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/freefall-env/bin:/opt/homebrew/bin:$PATH"
MODEL=qwen3-vl:4b
CONTEXT=16384
# Hide every saved API key and token, so nothing can fall back to a paid cloud model.
while IFS= read -r name; do unset "$name"; done < <(env | grep -oE '^[A-Za-z0-9_]*(API_KEY|TOKEN|SECRET)[A-Za-z0-9_]*' || true)
export FREEFALL_RUNS_DIR="$PWD/results/local/freefall-logs"

server_up() { curl -sf -m 2 http://127.0.0.1:11434/api/version >/dev/null; }
start_model() {
  if ! server_up; then
    echo "Starting the local model server..."
    mkdir -p results/local
    OLLAMA_CONTEXT_LENGTH=$CONTEXT nohup ollama serve > results/local/ollama.log 2>&1 &
    for _ in $(seq 20); do server_up && break; sleep 0.5; done
  fi
  echo "Loading the model into memory..."
  curl -sf -m 180 http://127.0.0.1:11434/api/generate -d "{\"model\":\"$MODEL\",\"keep_alive\":\"30m\"}" >/dev/null
  ollama ps
  ollama ps | grep -q "$CONTEXT" || { echo "The model is running with the wrong memory size. Quit Ollama and try again."; exit 1; }
}
bench() {
  start_model
  echo "Freefall will control the mouse and keyboard. Press Esc twice to stop it."
  echo "Leave the mouse pointer on the screen where Safari opens."
  read -r -p "Press Return to begin, then hands off. "
  python3 skybench.py run --setup --agent freefall --agent-version 0.3.0 --model "ollama:$MODEL" \
    --where offline --billing local --browser Safari "$@"
}
case "${1:-}" in
  check) freefall doctor ;;
  look) start_model
        freefall run --dry-run --provider "ollama:$MODEL" --decider local --max-turns 2 \
          --text "Say what window is at the front, then finish." ;;
  practice) bench --challenge jump-desk --seed 1 ;;
  2|4|5) bench --challenge job-application --seed "$1" ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
