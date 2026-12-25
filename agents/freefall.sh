#!/bin/bash
# Freefall with a cloud model, paid per use. Run this in a terminal that has screen permissions.
#   agents/freefall.sh check     permissions and setup. Touches nothing
#   agents/freefall.sh look      dry run: says what it would do, clicks nothing
#   agents/freefall.sh practice  Jump Desk, seed 1. Controls the mouse and keyboard
#   agents/freefall.sh form      the Job Application, seed 1. Practice, never counts. Controls the mouse and keyboard
#   agents/freefall.sh 2         an official run (seed 2, 4 or 5). Controls the mouse and keyboard
# Add --now after practice, 2, 4 or 5 to start by itself after 5 seconds, with no Return key.
# Test runs have Freefall's safety questions off: it can send, delete or pay without asking. Close everything else.
# Pick the model with BRAIN= in front: opus (the default), haiku (Freefall's own first choice), sonnet,
# luna, luna-plan and astra-plan (your ChatGPT plan, no key), glm, kimi, deepseek or qwen. The rest use one key: anthropic, openai or nebius. Save it with agents/save-key.sh NAME
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/freefall-env/bin:/opt/homebrew/bin:$PATH"
BILLING=api; KEY=nebius; KEYVAR=OPENAI_COMPATIBLE_API_KEY; THINK=""; SPACE=auto
case "${BRAIN:-opus}" in
  # These four keep Freefall's own picture size and the model's own thinking level.
  haiku) MODEL=anthropic:claude-haiku-5-5; EDGE=1280; KEY=anthropic; KEYVAR=ANTHROPIC_API_KEY ;;
  sonnet) MODEL=anthropic:claude-sonnet-5-6; EDGE=1280; KEY=anthropic; KEYVAR=ANTHROPIC_API_KEY ;;
  opus) MODEL=anthropic:claude-opus-5-6; EDGE=1280; KEY=anthropic; KEYVAR=ANTHROPIC_API_KEY ;;
  # Luna on your ChatGPT plan, through the Codex CLI you are signed in to. Freefall supports this itself. No key.
  luna-plan) MODEL=chatgpt:gpt-6-luna; EDGE=1280; KEY=""; BILLING=subscription ;;
  astra-plan) MODEL=chatgpt:gpt-6.3-astra; EDGE=1280; KEY=""; BILLING=subscription ;;
  luna) MODEL=openai:gpt-6-luna; EDGE=1280; KEY=openai; KEYVAR=OPENAI_API_KEY ;;
  glm) MODEL=openai-compatible:zai-org/GLM-5.4; EDGE=1920; THINK=low ;;   # at 2560 it kept clicking left of small buttons
  kimi) MODEL=openai-compatible:moonshotai/Kimi-K3.1-Pro; EDGE=2560; THINK=low ;;
  # Bigger pictures made DeepSeek miss its clicks, so it keeps Freefall's own size.
  # Freefall's own DeepSeek route uses a 0-1000 grid for clicks. On Nebius the grid landed too high and pixels hit
  # the target, so this stays on pixels. Bigger pictures made it miss, so it keeps Freefall's own size.
  deepseek) MODEL=openai-compatible:deepseek-ai/DeepSeek-V4.1-Flash-1017; EDGE=1280; THINK=high ;;
  # On a saved picture of the practice page Qwen hit 8 of 8 targets on a 0-1000 grid and 6 of 8 in pixels.
  qwen) MODEL=openai-compatible:Qwen/Qwen3.8-27B; EDGE=1280; THINK=low; SPACE=norm1000 ;;
  *) echo "BRAIN must be haiku, sonnet, opus, luna, luna-plan, astra-plan, glm, kimi, deepseek or qwen"; exit 1 ;;
esac
# Hide every saved API key and token, so Freefall can only use the model named here.
while IFS= read -r name; do unset "$name"; done < <(env | grep -oE '^[A-Za-z0-9_]*(API_KEY|TOKEN|SECRET)[A-Za-z0-9_]*' || true)
export FREEFALL_RUNS_DIR="$PWD/results/local/freefall-logs"
# Freefall keeps tasks and notes between runs. Give every run a new, empty memory so nothing carries over.
mkdir -p results/local/freefall-memory
FREEFALL_DATA_DIR="$(mktemp -d "$PWD/results/local/freefall-memory/run.XXXXXX")"; export FREEFALL_DATA_DIR
export FREEFALL_PROVIDER="$MODEL" FREEFALL_DECIDER=local
export FREEFALL_OPENAI_COMPATIBLE_BASE_URL=https://api.tokenfactory.nebius.com/v1
[ -z "$THINK" ] || export FREEFALL_REASONING_EFFORT=$THINK
export FREEFALL_MAX_TOKENS=4000         # room for that thinking. The default is 600
export FREEFALL_COORDINATE_SPACE=$SPACE   # how the model writes click positions. auto is Freefall's own choice
export FREEFALL_MAX_EDGE=$EDGE            # width of the pictures it gets
# Freefall keeps an old picture until enough of the whole screen changes. On a wide screen a page change in
# one window did not count, so the model was shown the page from before its own click. Notice small changes too.
export FREEFALL_CHANGE_THRESHOLD=0.001 FREEFALL_HEARTBEAT_S=0.5
export FREEFALL_MAX_SECONDS=600         # Freefall stops itself after 120 s by default. The form allows 600

use_key() {
  [ -n "$KEY" ] || return 0
  local key
  key="$(security find-generic-password -s "skybench-$KEY" -w 2>/dev/null)" ||
    { echo "No saved key. Run: agents/save-key.sh $KEY"; exit 1; }
  export "$KEYVAR=$key"
}
NOW="${2:-}"
[ -z "$NOW" ] || [ "$NOW" = --now ] || { echo "Unknown option: $NOW"; exit 1; }
others_closed() {   # an agent once clicked into a Chrome window behind the test
  local open; open="$("$HOME/freefall-env/bin/python" agents/open-windows.py)"
  [ -z "$open" ] || { echo "Close these windows first, so Freefall cannot see or click them: $open"; exit 1; }
}
bench() {
  others_closed
  # Freefall cannot tell which text box is selected, so it asks a person before typing any text with a space.
  # An unattended run could never finish a form. Its questions are off for these test runs only.
  export FREEFALL_CONFIRMATIONS=false
  use_key
  echo "Freefall will control the mouse and keyboard. Press Esc twice to stop it."
  echo "Pictures of the screen go to ${KEY:-OpenAI, through your ChatGPT plan,} while it runs. Close anything private."
  [ -n "${FREEFALL_DISPLAY:-}" ] || echo "Leave the mouse pointer on the screen where Safari opens."
  if [ "$NOW" = --now ]; then set -- "$@" --helped 0; echo "Starting in 5 seconds. Hands off."; sleep 5
  else read -r -p "Press Return to begin, then hands off. "; fi
  # Safari brings back dead tabs from earlier runs, and one is named like the test page. Models clicked it instead
  # of the page. Starting Safari on its own first leaves the old tabs out. Only when Safari is not already open.
  if ! pgrep -x Safari >/dev/null; then open -F -a Safari; sleep 4; fi
  python3 skybench.py run --setup --agent freefall --agent-version 0.3.0 --model "$MODEL" \
    --where cloud --billing "$BILLING" --browser Safari "$@"
}
case "${1:-}" in
  check) use_key; freefall doctor ;;
  look) use_key
        freefall run --dry-run --provider "$MODEL" --decider local --max-turns 2 \
          --text "Say what window is at the front, then finish." ;;
  practice) bench --challenge jump-desk --seed 1 ;;
  form) bench --challenge job-application --seed 1 ;;
  2|4|5) bench --challenge job-application --seed "$1" ;;
  *) sed -n '2,11p' "$0"; exit 1 ;;
esac
