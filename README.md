# SkyBench

**Which computer-use agent should you use, with which model, and what will it cost?**

SkyBench gives every agent the same small office job in your browser, checks the result, and records the time and cost. You need Python 3.9 or newer. Nothing else to install.

It is a companion to [SkyIndex](https://0xtigerclaw.github.io/skydive-alternatives/), the directory of Skydive alternatives.

## First results

Five forms each, on fresh Linux computers. Details, limits and the Mac runs with OpenAI Skydive are in [LINUX-RESULTS.md](LINUX-RESULTS.md).

<!-- table -->
| Agent | Model | Forms fully right | Fields right | Time | Cost |
|---|---|---|---|---|---|
| Kalino 0.2.1 | Claude Opus 5.6 | 5 of 5 | 75/75 | 47 s | $0.37 |
| OpenSky (Abhishek764) 75002a0 | Claude Opus 5.6 | 5 of 5 | 75/75 | 55 s | $0.57 |
| TuriX 9c54883 | Claude Opus 5.6 | 5 of 5 | 75/75 | 137 s | $0.81 |
| Kalino 0.2.1 | DeepSeek V4.1 Flash | 4 of 5 | 71/75 | 44 s | $0.02 |
| OpenSky (Abhishek764) 75002a0 | GLM 5.4 | 3 of 5 | 55/75 | 157 s | $0.63 |
| TuriX 9c54883 | Inkling 2 Small | 2 of 5 | 68/75 | 181 s | $0.07 |
| Kalino 0.2.1 | GLM 5.3 Flash | 2 of 5 | 64/75 | 95 s | $0.01 |
| Opensky (saadkamal) 0.9.14 | Kimi K3.1 Pro | 1 of 5 | 27/75 | 68 s | $0.16 |
| TuriX 9c54883 | Kimi K3.1 Pro | 1 of 5 | 15/75 | 600 s | $0.54 |
| Kalino 0.2.1 | Muse Spark open | 0 of 5 | 36/75 | 392 s | $1.85 |
<!-- /table -->

The same pairs on a second task, [The Jump Desk](#the-second-challenge-the-jump-desk):

<!-- jump -->
| Agent | Model | Forms fully right | Fields right | Time | Cost |
|---|---|---|---|---|---|
| Kalino 0.2.1 | Claude Opus 5.6 | 5 of 5 | 30/30 | 26 s | $0.27 |
| OpenSky (Abhishek764) 75002a0 | Claude Opus 5.6 | 5 of 5 | 30/30 | 37 s | $0.33 |
| TuriX 9c54883 | Claude Opus 5.6 | 5 of 5 | 30/30 | 98 s | $0.55 |
| TuriX 9c54883 | Kimi K3.1 Pro | 5 of 5 | 30/30 | 152 s | $0.38 |
| OpenSky (Abhishek764) 75002a0 | GLM 5.4 | 5 of 5 | 30/30 | 162 s | $0.70 |
| Kalino 0.2.1 | DeepSeek V4.1 Flash | 4 of 5 | 29/30 | 33 s | $0.01 |
| TuriX 9c54883 | Inkling 2 Small | 4 of 5 | 29/30 | 114 s | $0.03 |
| Opensky (saadkamal) 0.9.14 | Kimi K3.1 Pro | 3 of 5 | 23/30 | 54 s | $0.12 |
| Kalino 0.2.1 | GLM 5.3 Flash | 2 of 5 | 23/30 | 34 s | $0.01 |
| Kalino 0.2.1 | Muse Spark open | 2 of 5 | 17/30 | 272 s | $0.70 |
<!-- /jump -->

Two projects share a name: OpenSky by [Abhishek764](https://github.com/Abhishek764/opensky) and the more popular Opensky by [saadkamal](https://github.com/saadkamal/opensky). With Opus, the second one ran out of its built-in 20 steps in practice, so it has no official Opus runs. This is not a ranking. Five runs cannot separate 5 of 5 from 4 of 5.

## The main challenge: The Job Application

The agent reads a made-up CV, fills in a job application with 15 fields, and presses **Save draft**. Nothing is ever sent. Every seed makes a new person, so agents cannot memorize the answers.

Two fields are hard on purpose. One needs some working out. The other is not on the CV at all, so the right answer is to leave it blank.

## The second challenge: The Jump Desk

The agent reads a customer's messages, finds the cheapest jump that fits, and fills in a booking form with 6 fields. The customer changes the day, a gear fee is left out of the price, and a notice pops up. Add `--challenge jump-desk` to use it.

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

SkyBench can start these for you with `--setup`. The commands come from each project's docs. We have not tested these setup files. The agents in our results ran from `agents/freefall.sh`, `agents/turix.sh` and `cloud/`.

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

## Run it on Modal

This is how we made the Linux results. You need a [Modal](https://modal.com) account and your own model keys, saved there as a secret named `skybench`. Check that your model provider allows benchmarking.

```bash
modal run cloud/app.py::battle --agents kalino --models claude-opus-5-6 --seeds 1
```

It starts nothing if the batch could take your Modal use past $25 this month. It does not limit what the models cost. The rules are in [cloud/RULES.md](cloud/RULES.md).

## How it is scored

Every rule is borrowed from an established benchmark, including OSWorld. See [SCORING.md](SCORING.md).

SkyBench does not measure privacy or energy. `--where` and `--billing` are what you tell it, not something it checks.

## Share your result

Good runs and failures are both useful. See [CONTRIBUTING.md](CONTRIBUTING.md). Results sent in by others go in [RESULTS.md](RESULTS.md). The full log of our first match-up, faults included, is in [BATTLE-001.md](BATTLE-001.md).

For fast, real-time skills such as reacting to speech and moving objects, see [Skydive-Arena](https://github.com/MiG-NJU/MiniSkydive/tree/main/skydive-arena).

SkyBench is an independent project. It is not affiliated with OpenAI or any agent listed here. MIT license.
