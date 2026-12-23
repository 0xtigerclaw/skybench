# Freefall trial on a Mac

One agent, one cloud model. Commands were checked against Freefall 0.3.0. One practice run has submitted the form, with some answers missing, but **no official run has been done yet**.

You need an Apple silicon Mac with macOS 14 or later, and an Anthropic API key from [platform.claude.com](https://platform.claude.com) with some credit.

## 1. Clear the screen

Freefall sees the whole screen. Close everything private: email, chat, notes and your normal browser. The test runs in Safari, so your usual browser can stay closed.

If other people's data is on this Mac, use a separate Mac account instead.

## 2. Save your Anthropic key

Create an API key on that site. Then, in the Terminal app, from the SkyBench folder:

```bash
agents/save-key.sh anthropic
```

It hides the key as you paste it and keeps it in the Mac's password store.

Pictures of your screen go to Anthropic during a run. Its standard is to keep API data for 30 days.

**Freefall's safety questions are off in test runs.** It can send, delete or pay without asking, so close every other app first. Esc twice stops it.

## 3. Install Freefall

It goes in its own folder, so it cannot disturb other software:

```bash
/opt/homebrew/bin/python3.14 -m venv ~/freefall-env
```

```bash
~/freefall-env/bin/pip install "git+https://github.com/walidboulanouar/freefall@8fc22dd0255aebf05d1aa777dd2920ebdcdd472a"
```

That long code is the exact 0.3.0 release, so everyone tests the same thing.

## 4. Allow screen control

In **System Settings > Privacy & Security**, turn on **Terminal** under Screen & System Audio Recording, Accessibility and Input Monitoring. If it is not listed, press **+** and pick Terminal from Applications > Utilities. Then quit and reopen Terminal.

## 5. Run it

The permissions belong to the app the terminal is in. Use the Terminal app you allowed above, or a terminal inside another app that already has them. `check` tells you. From the SkyBench folder:

| Command | What it does |
|---|---|
| `agents/freefall.sh check` | Shows permissions and setup. Touches nothing |
| `agents/freefall.sh look` | Freefall looks at the screen and says what it would do. Clicks nothing |
| `agents/freefall.sh practice` | The Jump Desk. **Controls the mouse and keyboard** |
| `agents/freefall.sh form` | The Job Application, practice version. **Controls the mouse and keyboard** |
| `agents/freefall.sh 2` | An official run, then `4` and `5`. **Controls the mouse and keyboard** |

The launcher uses Claude Opus 5.6. Put `BRAIN=haiku` (Freefall's default model), `sonnet`, `luna`, `glm`, `kimi` or `deepseek` in front of the command to use another. Save the key once with `agents/save-key.sh anthropic` (or `openai` for Luna, `nebius` for the last three). It raises Freefall's own time limit from 2 minutes to 10, to match the form. It also makes Freefall notice small screen changes: on a wide screen, Freefall's defaults showed the model the page from before its own click. It will not start while apps such as Chrome or Mail are open. It hides every other API key on the Mac, so Freefall can only use this model.

Freefall normally remembers tasks and notes. The launcher gives every run a new, empty memory, so one run cannot help the next.

Press **Esc twice** to stop Freefall. Otherwise hands off, because touching the mouse or keyboard pauses it. Keep the pointer on the screen where Safari opens: Freefall watches that screen. Or name the screen with `FREEFALL_DISPLAY=2` in front of the command (`check` lists the numbers).

Add `--now` to start without pressing Return, such as `agents/freefall.sh practice --now`.

## 6. Afterwards

Results are in `results/local/`. Turn Terminal's screen permissions off again if you do not need them.

Add the cost of each run with `skybench.py cost`. In December 2026, per million tokens in and out, Claude Opus 5.6 cost $4 and $20, GLM 5.4 $1.40 and $4.40, and DeepSeek V4.1 Flash $0.30 and $1.20.

The trial works if Freefall starts, acts on the page, and SkyBench saves a graded file. A failed form is still a real result.

A free model on the Mac, `qwen3-vl:4b`, was tried first. It thought for over a minute without answering, even on a one-click task.
