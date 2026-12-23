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

## 4. Download the model

3.3 GB, once only:

```bash
/opt/homebrew/bin/ollama serve
```

In a second Terminal tab, then close both when it is done:

```bash
/opt/homebrew/bin/ollama pull qwen3-vl:4b
```

## 5. Allow screen control

In **System Settings > Privacy & Security**, turn on **Terminal** under Screen & System Audio Recording, Accessibility and Input Monitoring. If it is not listed, press **+** and pick Terminal from Applications > Utilities. Then quit and reopen Terminal.

## 6. Run it

Use the Terminal app itself, not a terminal inside another app, because the permissions belong to Terminal. From the SkyBench folder:

| Command | What it does |
|---|---|
| `agents/freefall.sh check` | Shows permissions and setup. Touches nothing |
| `agents/freefall.sh look` | Freefall looks at the screen and says what it would do. Clicks nothing |
| `agents/freefall.sh practice` | The Jump Desk. **Controls the mouse and keyboard** |
| `agents/freefall.sh 2` | An official run, then `4` and `5`. **Controls the mouse and keyboard** |

The launcher starts the local model with enough working memory (16,384 tokens. Ollama's usual 4,096 could make the agent lose its task without warning) and loads it before the clock starts. It also hides any API keys saved on the Mac, so nothing can go to a paid model.

Press **Esc twice** to stop Freefall. Otherwise hands off, because touching the mouse or keyboard pauses it. Keep the pointer on the screen where Safari opens: Freefall watches that screen.

## 7. Afterwards

Results are in `results/local/`. Turn Terminal's screen permissions off again if you do not need them.

A small local model may well fail this. That is a real result. The trial works if Freefall starts, acts on the page, and SkyBench saves a graded file.
