# Freefall trial on a Mac

One agent, one free local model, two runs. Commands were checked against Freefall 0.3.0 but **have not been tried yet**.

You need an Apple silicon Mac with macOS 14 or later, 16 GB of memory and about 10 GB of free disk.

## 1. Clear the screen

Freefall sees the whole screen. Close everything private: email, chat, notes and your normal browser. The test runs in Safari, so your usual browser can stay closed. This also frees memory for the model.

If other people's data is on this Mac, use a separate Mac account instead.

## 2. Install Ollama

Ollama runs the model on your Mac:

```bash
brew install ollama
```

Homebrew may also change which Python `python3` points to. Check with `python3 --version`.

## 3. Install Freefall

It goes in its own folder, so it cannot disturb other software:

```bash
/opt/homebrew/bin/python3.14 -m venv ~/freefall-env
```

```bash
~/freefall-env/bin/pip install "git+https://github.com/walidboulanouar/freefall@8fc22dd0255aebf05d1aa777dd2920ebdcdd472a"
```

That long code is the exact 0.3.0 release, so everyone tests the same thing.

## 4. Start the model

In Terminal, and leave it running:

```bash
OLLAMA_CONTEXT_LENGTH=16384 /opt/homebrew/bin/ollama serve
```

The number matters. On most Macs Ollama otherwise remembers only about 4,000 tokens, and the agent could lose track of its task without any warning.

## 5. Download the model

In a second Terminal tab (3.3 GB, once only):

```bash
/opt/homebrew/bin/ollama pull qwen3-vl:4b
```

## 6. Allow screen control

In **System Settings > Privacy & Security**, turn on **Terminal** under Screen Recording, Accessibility and Input Monitoring. Then quit and reopen Terminal, and start the model again as in step 4.

In the second tab, go to the SkyBench folder and run:

```bash
export PATH="$HOME/freefall-env/bin:/opt/homebrew/bin:$PATH"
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

Open Safari once first and close any other tabs.

**From here Freefall controls the mouse and keyboard.** Press **Esc twice** to stop it. Hands off otherwise, because touching the mouse or keyboard pauses it.

Practice:

```bash
python3 skybench.py run --setup --challenge jump-desk --agent freefall --agent-version 0.3.0 --model ollama:qwen3-vl:4b --where offline --billing local --browser Safari
```

The job application:

```bash
python3 skybench.py run --setup --seed 1 --agent freefall --agent-version 0.3.0 --model ollama:qwen3-vl:4b --where offline --billing local --browser Safari
```

To record, start a screen recording with **Shift + Command + 5** before the run.

## 9. Afterwards

Results are in `results/local/`. Press **Ctrl + C** in the first tab to stop the model, and turn Terminal's screen permissions off again if you do not need them.

A small local model may well fail this. That is a real result. The trial works if Freefall starts, acts on the page, and SkyBench saves a graded file.
