#!/bin/bash
# Starts one agent on a task. Usage: agents.sh AGENT MODEL STEPS TASK
# None of them stops to ask before acting: nobody is there to answer, and the machine is thrown away afterwards.
set -u
AGENT=$1 MODEL=$2 STEPS=$3 TASK=$4
# SkyBench has already loaded the rules, so the right answers need not stay where an agent could read them.
rm -rf /bench/challenges/*/rules.py /bench/challenges/*/__pycache__; ls /bench/challenges/*/rules.py 2>/dev/null && { echo 'Answer rules still readable'; exit 1; }
case $AGENT in
turix) exec python agents/turix.py --model "$MODEL" --steps "$STEPS" --task "$TASK" --out /out/log ;;
opensky)
  export OPENSKY_HOME=/out/log OPENSKY_LOG_WORDS=1; mkdir -p "$OPENSKY_HOME"
  # How the model writes click positions. On a test picture (clicks.py) all eight open models hit the buttons on a
  # 0-1000 grid (Inkling 7 of 8, the rest 8 of 8). In pixels Nemotron hit 2 of 8 and Muse Spark 3 of 8.
  case $MODEL in claude-*) SPACE=pixels ;; *) SPACE=relative ;; esac
  printf '{"provider":"bench","base_url":"%s","model":"%s","max_steps":%s,"coordinates":"%s"}' \
    "$MODEL_URL" "$MODEL" "$STEPS" $SPACE > "$OPENSKY_HOME/config.json"
  OPENSKY_API_KEY=none exec /agents/opensky/bin/opensky run -y "$TASK" ;;
opensky-saadkamal) exec python cloud/opensky_app.py "$MODEL" "$TASK" ;;
kalino)
  case $MODEL in
    claude-*) export ANTHROPIC_BASE_URL="${MODEL_URL%/v1}"
              # Kalino refuses a paid model without a spending limit, and does not know Opus 5.6's price yet.
              mkdir -p "$HOME/.config/kalino"
              echo '{"claude-opus-5-6": {"input": 4, "output": 20, "cache_read": 0.2, "cache_write": 5}}' > "$HOME/.config/kalino/prices.json"
              echo none | /agents/kalino/bin/kalino login claude --model "$MODEL" --cap 10
              exec /agents/kalino/bin/kalino start --no-mic --dangerously-skip-approvals all --out /out/log "$TASK" ;;
    *) exec /agents/kalino/bin/kalino start --no-mic --server "$MODEL_URL" --model "$MODEL" --dangerously-skip-approvals all --out /out/log "$TASK" ;;
  esac ;;
deskdive)
  case $MODEL in claude-*) KIND=anthropic; URL="$MODEL_URL" ;; *) KIND=openai-compat; URL="$MODEL_URL" ;; esac
  cat > /out/deskdive.toml <<T
version = 1
[providers.bench]
kind = "$KIND"
endpoint = "$URL"
model = "$MODEL"
[routing]
speech = "disabled"
brain = { provider = "bench", model = "$MODEL" }
decide = "local"
motor = "direct"
verify = "os"
[control]
# DeskDive's default of 60 seconds covers the whole task, not one answer. The form allows 600.
model_timeout_secs = 600
T
  exec /agents/deskdive/deskdive run --config /out/deskdive.toml --text-only --headless --dev --prompt "$TASK" ;;
freefall)
  F=/agents/freefall/AppRun
  case $MODEL in
    claude-*) P=anthropic:$MODEL; export ANTHROPIC_API_KEY=none FREEFALL_ANTHROPIC_BASE_URL="$MODEL_URL" ;;
    *) P=openai-compatible:$MODEL; export OPENAI_COMPATIBLE_API_KEY=none FREEFALL_OPENAI_COMPATIBLE_BASE_URL="$MODEL_URL" FREEFALL_REASONING_EFFORT=low ;;
  esac
  export FREEFALL_MAX_TOKENS=4000 FREEFALL_MAX_SECONDS=600 FREEFALL_CONFIRMATIONS=false FREEFALL_RUNS_DIR=/out/log FREEFALL_MAX_TURNS=$STEPS
  $F brain --provider "$P" --decider local --runs-dir /out/log > /out/brain.log 2>&1 &
  for i in $(seq 100); do grep -q listening /out/brain.log && break; sleep 0.1; done
  # Freefall's Linux program only pretends to act unless it is tied to one app, so it gets the browser.
  exec $F client --text "$TASK" --yes --mode background --private chromium --seconds 600 ;;
esac
