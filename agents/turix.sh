#!/bin/bash
# TuriX with Qwen3.8-27B on Nebius (BRAIN=qwen, the default) or Claude Opus 5.6 (BRAIN=opus), paid per use. Run this in a terminal that has screen permissions.
#   agents/turix.sh form     the Job Application, seed 1. Practice, never counts. Controls the mouse and keyboard
#   agents/turix.sh 2        an official run (seed 2, 4 or 5). Controls the mouse and keyboard
# Add --now to start by itself after 5 seconds, with no Return key.
# TuriX never asks before it acts. Close everything else first. Command-Shift-2 stops it.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION=88c777b
case "${BRAIN:-qwen}" in
  qwen) MODEL=Qwen/Qwen3.8-27B; KEY=nebius ;;
  opus) MODEL=claude-opus-5-6; KEY=anthropic ;;
  *) echo "BRAIN must be qwen or opus"; exit 1 ;;
esac
export BRAIN
PY="$HOME/turix/env/bin/python"
if [ "${1:-}" = agent ]; then   # skybench.py calls this part
  API_KEY="$(security find-generic-password -s "skybench-$KEY" -w 2>/dev/null)" ||
    { echo "No saved key. Run: agents/save-key.sh $KEY"; exit 1; }
  export API_KEY
  mkdir -p results/local/turix-logs
  exec "$PY" agents/turix.py --model "$2" --steps "$3" --task "$4" --out "$(mktemp -d "$PWD/results/local/turix-logs/$(date +%Y%m%d-%H%M%S).XXXX")"
fi
case "${1:-}" in
  form) SEED=1 ;;
  2|4|5) SEED=$1 ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
[ -z "${2:-}" ] || [ "$2" = --now ] || { echo "Unknown option: $2"; exit 1; }
[ "$(git -C "$HOME/turix/src" rev-parse --short=7 HEAD)" = "$VERSION" ] && [ -z "$(git -C "$HOME/turix/src" status --porcelain -uno)" ] ||
  { echo "TuriX is not the version this test was set up for ($VERSION)"; exit 1; }
open="$("$HOME/freefall-env/bin/python" agents/open-windows.py)"
[ -z "$open" ] || { echo "Close these windows first, so TuriX cannot see or click them: $open"; exit 1; }
# Hide every other saved API key and token.
while IFS= read -r name; do unset "$name"; done < <(env | grep -oE '^[A-Za-z0-9_]*(API_KEY|TOKEN|SECRET)[A-Za-z0-9_]*' || true)
echo "TuriX will control the mouse and keyboard. Pictures of the screen go to $KEY while it runs."
if [ "${2:-}" = --now ]; then HELPED="--helped 0"; echo "Starting in 5 seconds. Hands off."; sleep 5
else HELPED=""; read -r -p "Press Return to begin, then hands off. "; fi
# A plain sheet over the desktop, so its files are not in the pictures. It goes away when this script ends.
"$HOME/freefall-env/bin/python" agents/cover-desktop.py $$ & sleep 1
if ! pgrep -x Safari >/dev/null; then open -F -a Safari; sleep 4; fi   # leaves old dead tabs out
python3 skybench.py run --setup --agent turix --agent-version "$VERSION" --model "$MODEL" \
  --where cloud --billing api --browser Safari --challenge job-application --seed "$SEED" $HELPED
