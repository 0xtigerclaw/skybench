# SkyBench

**Which computer-use agent should you use, with which model, and what will it cost?**

SkyBench gives every agent the same small office job in your browser, checks the result, and records the time and cost. You need Python 3.9 or newer. Nothing else to install.

It is a companion to [SkyIndex](https://0xtigerclaw.github.io/skydive-alternatives/), the directory of Skydive alternatives.

## The main challenge: The Job Application

The agent reads a made-up CV, fills in a job application with 15 fields, and presses **Save draft**. Nothing is ever sent. Every seed makes a new person, so agents cannot memorize the answers.

Two fields are hard on purpose. One needs some working out. The other is not on the CV at all, so the right answer is to leave it blank.

There is also a shorter practice challenge, The Jump Desk. Add `--challenge jump-desk` to use it.

## Try your agent

Use a separate user account on your computer, with nothing private open. These agents can see and click your screen.

```bash
python3 skybench.py run --agent my-agent --agent-version 1.0 --model my-model --where cloud --billing api
```

1. The page opens in your browser and stays covered.
2. The terminal shows the instruction. Type it into your agent without sending it, then press **Start** on the page. You get a 10 second countdown, on screen and aloud on a Mac. Send the task on "go". End any voice call first, because it may hear the countdown as you talking. Sent it too early? Press **Cancel**, stop your agent, and start again. The task is still covered.
3. The page uncovers and the clock starts. It stops at **Save draft**, or after 10 minutes.

This works with any agent that takes a typed task, with no code to write.

### Agents with a setup file

SkyBench can start these for you with `--setup`. The commands come from each project's docs and **have not been tried yet**.

| Agent | `--agent` | Starts by command |
|---|---|---|
| [Freefall](https://github.com/walidboulanouar/freefall) | `freefall` | Yes |
| [Open Skydive](https://github.com/Anil-matcha/open-skydive) | `open-skydive` | Yes |
| [localdive](https://github.com/EschatiaLabs/localdive) | `localdive` | Yes |
| [DeskDive](https://github.com/lymvista/DeskDive) | `deskdive` | Yes |
| [Opensky](https://github.com/saadkamal/opensky) | `opensky` | No, type into the app |

```bash
python3 skybench.py run --setup --agent localdive --agent-version 0.2.5 --model my-model --where offline --billing local
```

Setup files never switch off an agent's safety questions. If it asks one, answer it and count that as help.

Before a run, check for common problems. This starts nothing:

```bash
python3 skybench.py ready --agent localdive --model my-model
```

New to this? Follow the [Freefall walkthrough](agents/freefall.md). It has its own launcher.

### Add the cost

If you pay per use, add the cost after the run. Use the agent's own total, or its token counts and the model's price per million tokens:

```bash
python3 skybench.py cost results/local/FILE.json --tokens-in 42000 --tokens-out 1800 --price-in 1.00 --price-out 5.00
```

## How it is scored

Every rule is borrowed from an established benchmark, including OSWorld. See [SCORING.md](SCORING.md).

SkyBench does not measure privacy or energy. `--where` and `--billing` are what you tell it, not something it checks.

## Share your result

Good runs and failures are both useful. See [CONTRIBUTING.md](CONTRIBUTING.md). Results are in [RESULTS.md](RESULTS.md), and the first planned match-up is in [BATTLE-001.md](BATTLE-001.md).

For fast, real-time skills such as reacting to speech and moving objects, see [Skydive-Arena](https://github.com/MiG-NJU/MiniSkydive/tree/main/skydive-arena).

SkyBench is an independent project. It is not affiliated with OpenAI or any agent listed here. MIT license.
