#!/bin/bash
# One run on the Linux desktop. Usage: run.sh AGENT MODEL SEED [CHALLENGE]
# Every agent talks to its model through relay.py, so none of them ever holds a real key.
set -u
AGENT=$1; MODEL=$2; SEED=$3; CHALLENGE=${4:-job-application}
cd /bench
export BROWSER='/bench/cloud/browser.sh %s &' TURIX_SRC=/turix
python cloud/relay.py "$MODEL" /out/calls.jsonl 2>/out/relay.log &
unset ANTHROPIC_API_KEY NEBIUS_API_KEY
for i in $(seq 50); do curl -s -o /dev/null http://127.0.0.1:8099/v1/models && break; sleep 0.1; done
export MODEL_URL=http://127.0.0.1:8099/v1 API_KEY=none
case $AGENT in
  turix) VERSION=9c54883 ;; opensky) VERSION=75002a0 ;; freefall) VERSION=0.3.1 ;;
  opensky-saadkamal) VERSION=0.9.14 ;;
  kalino) VERSION=0.2.1 ;; deskdive) VERSION=0.4.2 ;; *) echo "Unknown agent $AGENT"; exit 1 ;;
esac
# 200 steps, so that the 600 seconds are the real limit. One agent's step is a single click, another's is twelve
# actions, so the usual 40 would be unfair to the first.
python skybench.py run --agent "$AGENT" --agent-version $VERSION --model "$MODEL" --where cloud --billing api \
  --challenge "$CHALLENGE" --seed "$SEED" --helped 0 --out /out \
  --cmd "/bench/cloud/agents.sh $AGENT {model} 200 {prompt}" 2>&1 | tee /out/terminal.log
chromium --version > /out/browser.txt
