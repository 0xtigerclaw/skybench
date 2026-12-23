# Freefall trial on a Mac

One agent, one free local model, two runs. Commands were checked against Freefall 0.3.0 but **have not been tried yet**.

You need an Apple silicon Mac with macOS 14 or later, 16 GB of memory and about 10 GB of free disk.

## 1. Make a separate account

Open **System Settings > Users & Groups** and add a standard user called `skybench`. Do not sign in to iCloud, email or anything private there. Freefall sees the whole screen.

## 2. Install Ollama

Ollama runs the model on your Mac. Do this in your normal account, which is allowed to install software:

```bash
brew install ollama
```

## 3. Share SkyBench with the new account

From the SkyBench folder:

```bash
mkdir -p /Users/Shared/skybench && git archive HEAD | tar -x -C /Users/Shared/skybench
```

Now **log out** of your normal account. Switching users is not enough, because your open apps would keep using memory. Plug in the charger and log in as `skybench`.

## 4. Set up the new account

Open Terminal and run these one at a time:

```bash
cp -R /Users/Shared/skybench ~/skybench
```

```bash
/opt/homebrew/bin/python3 -m venv ~/freefall-env
```

```bash
~/freefall-env/bin/pip install "git+https://github.com/walidboulanouar/freefall@8fc22dd0255aebf05d1aa777dd2920ebdcdd472a"
```

That long code is the exact 0.3.0 release, so everyone tests the same thing.

## 5. Start the model

In a second Terminal tab, and leave it running:

```bash
OLLAMA_CONTEXT_LENGTH=16384 /opt/homebrew/bin/ollama serve
```

The number matters. On most Macs Ollama otherwise remembers only about 4,000 tokens, and the agent could lose track of its task without any warning.

Back in the first tab, download the model (3.3 GB):

```bash
/opt/homebrew/bin/ollama pull qwen3-vl:4b
```

## 6. Allow screen control

In **System Settings > Privacy & Security**, turn on **Terminal** under Screen Recording, Accessibility and Input Monitoring. Then quit and reopen Terminal, and start the model again as in step 5.

In each new tab, first run:

```bash
export PATH="$HOME/freefall-env/bin:/opt/homebrew/bin:$PATH" && cd ~/skybench
```

Check everything:

```bash
freefall doctor
```

```bash
python3 skybench.py ready --agent freefall --model ollama:qwen3-vl:4b
```

## 7. Look without touching

A dry run shows what Freefall would do and clicks nothing:

```bash
freefall run --dry-run --provider ollama:qwen3-vl:4b --decider local --text "Find the File menu"
```

## 8. Practice run, then the real one

Open the browser once first and close any welcome screens. Close everything else.

**From here Freefall controls the mouse and keyboard.** Press **Esc twice** to stop it. Hands off otherwise, because touching the mouse or keyboard pauses it.

Practice:

```bash
python3 skybench.py run --setup --challenge jump-desk --agent freefall --agent-version 0.3.0 --model ollama:qwen3-vl:4b --where offline --billing local
```

The job application:

```bash
python3 skybench.py run --setup --seed 1 --agent freefall --agent-version 0.3.0 --model ollama:qwen3-vl:4b --where offline --billing local
```

To record, start a screen recording with **Shift + Command + 5** before the run.

## 9. Bring the results back

```bash
mkdir -p /Users/Shared/skybench-results && cp results/local/*.json /Users/Shared/skybench-results/
```

A small local model may well fail this. That is a real result. The trial works if Freefall starts, acts on the page, and SkyBench saves a graded file.
