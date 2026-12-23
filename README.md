# SkyBench

**Same task. Same data. Different computer-use agents.**

SkyBench gives an agent a small job in your browser, times it, and checks the answer. Challenges can use real websites and public data, or a practice page like the first one below. You need Python 3.9 or newer. Nothing else to install.

It is a companion to [SkyIndex](https://0xtigerclaw.github.io/skydive-alternatives/), the directory of Skydive alternatives.

## The first challenge: The Jump Desk

This one runs on your computer with made-up data, so everyone gets the same task.

A customer wants to book a group skydive. The agent must find the cheapest jump that fits and fill in the booking.

It is easy for a person and full of small traps for an agent:

- The customer changes the day in a second message.
- The listed price leaves out a gear fee.
- The jumps are split across two pages.
- A notice pops up in the way.

## Try your agent

Use a separate user account on your computer, with nothing private open. These agents can see and click your screen.

```bash
python3 skybench.py run --agent freefall --agent-version 0.3.0 --model qwen3-vl:4b --where offline
```

1. The page opens in your browser and stays covered.
2. The terminal shows the instruction. Give it to your agent and press Enter as you send it.
3. The page uncovers and the clock starts. It stops at **Confirm booking**, or after 180 seconds.

This works with any agent, with no code to write. If yours has a command line, let SkyBench start it:

```bash
python3 skybench.py run --agent my-agent --agent-version 1.0 --model my-model --cmd 'my-agent run {prompt}'
```

## What gets measured

| Measure | Meaning |
|---|---|
| Passed | Every field in the booking is right |
| Time | From sending the instruction to Confirm booking |
| Page events | Clicks, key presses and scrolls the page received. Typing one word can be several events, while pasting it may be none, so treat this as a rough guide |
| Needed help | How often a person stepped in, as reported by the person running it |

SkyBench does not measure cost, privacy or energy yet. `--where` is what you tell it, not something it checks.

## Share your result

Good runs and failures are both useful. See [CONTRIBUTING.md](CONTRIBUTING.md). Results are in [RESULTS.md](RESULTS.md), and the first planned match-up is in [BATTLE-001.md](BATTLE-001.md).

SkyBench is an independent project. It is not affiliated with OpenAI or any agent listed here. MIT license.
