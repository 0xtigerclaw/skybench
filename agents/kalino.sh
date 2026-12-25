#!/bin/bash
# Kalino on a Mac, with Claude Opus 5.6 (BRAIN=opus, the default) or DeepSeek V4.1 Flash on Nebius (BRAIN=deepseek).
# Run this in a terminal that has screen permissions. Same version and settings as cloud/agents.sh.
#   agents/kalino.sh form     the Job Application, seed 1. Practice, never counts. Controls the mouse and keyboard
#   agents/kalino.sh 2        an official run (seed 2, 4 or 5). Controls the mouse and keyboard
# Add --now to start by itself after 5 seconds, with no Return key.
# Its questions before sending, deleting or paying are off for these test runs. Close everything else first.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=0.2.1; KALINO="$HOME/kalino-env/bin/kalino"
case "${BRAIN:-opus}" in
  opus) MODEL=claude-opus-5-6; KEY=anthropic; KEYVAR=ANTHROPIC_API_KEY ;;
  deepseek) MODEL=deepseek-ai/DeepSeek-V4.1-Flash-1017; KEY=nebius; KEYVAR=NEBIUS_API_KEY ;;
  *) echo "BRAIN must be opus or deepseek"; exit 1 ;;
esac
if [ "${1:-}" = agent ]; then   # skybench.py calls this part
  case $MODEL in
    claude-*) export ANTHROPIC_BASE_URL=http://127.0.0.1:8099
              echo none | "$KALINO" login claude --model "$MODEL" --cap 10
              exec "$KALINO" start --no-mic --dangerously-skip-approvals all --out "$RUN/log" "$2" ;;
    *) exec "$KALINO" start --no-mic --server http://127.0.0.1:8099/v1 --model "$MODEL" --dangerously-skip-approvals all --out "$RUN/log" "$2" ;;
  esac
fi
case "${1:-}" in form) SEED=1 ;; 2|4|5) SEED=$1 ;; *) sed -n '2,8p' "$0"; exit 1 ;; esac
[ -z "${2:-}" ] || [ "$2" = --now ] || { echo "Unknown option: $2"; exit 1; }
"$KALINO" --version | grep -q "$VERSION" || { echo "Kalino is not version $VERSION"; exit 1; }
open="$("$HOME/freefall-env/bin/python" agents/open-windows.py)"
[ -z "$open" ] || { echo "Close these windows first, so Kalino cannot see or click them: $open"; exit 1; }
while IFS= read -r name; do unset "$name"; done < <(env | grep -oE '^[A-Za-z0-9_]*(API_KEY|TOKEN|SECRET)[A-Za-z0-9_]*' || true)
mkdir -p results/local/kalino-logs
RUN="$(mktemp -d "$PWD/results/local/kalino-logs/$(date +%Y%m%d-%H%M%S).XXXX")"; export RUN BRAIN
# New, empty settings for every run, so nothing carries over and nothing of yours is touched.
export XDG_CONFIG_HOME="$RUN/config" XDG_DATA_HOME="$RUN/data"; mkdir -p "$XDG_CONFIG_HOME/kalino" "$XDG_DATA_HOME"
echo '{"claude-opus-5-6": {"input": 4, "output": 20, "cache_read": 0.2, "cache_write": 5}}' > "$XDG_CONFIG_HOME/kalino/prices.json"
# Kalino talks to its model through the same relay as on Linux. Only the relay holds the key.
SECRET="$(security find-generic-password -s "skybench-$KEY" -w 2>/dev/null)" || { echo "No saved key. Run: agents/save-key.sh $KEY"; exit 1; }
! curl -s -o /dev/null http://127.0.0.1:8099/ || { echo "Something else is using port 8099"; exit 1; }
env "$KEYVAR=$SECRET" python3 cloud/relay.py "$MODEL" "$RUN/calls.jsonl" 2>"$RUN/relay.log" & RELAY=$!
unset SECRET; trap 'kill $RELAY 2>/dev/null || true' EXIT
for i in $(seq 50); do curl -s -o /dev/null http://127.0.0.1:8099/v1/models && break; sleep 0.1; done
echo "Kalino will control the mouse and keyboard. Pictures of the screen go to $KEY while it runs."
if [ "${2:-}" = --now ]; then HELPED="--helped 0"; echo "Starting in 5 seconds. Hands off."; sleep 5
else HELPED=""; read -r -p "Press Return to begin, then hands off. "; fi
"$HOME/freefall-env/bin/python" agents/cover-desktop.py $$ & sleep 1   # hides the desktop's files from the pictures
if ! pgrep -x Safari >/dev/null; then open -F -a Safari; sleep 4; fi   # leaves old dead tabs out
python3 skybench.py run --agent kalino --agent-version "$VERSION" --model "$MODEL" --cmd "agents/kalino.sh agent {prompt}" \
  --where cloud --billing api --browser Safari --challenge job-application --seed "$SEED" $HELPED
