# Linux results, 25 December 2026

**With Claude Opus 5.6, all three agents that worked filled in every form. The best open-model pair, DeepSeek V4.1 Flash in Kalino, got 4 of 5 for about 2 cents a form.**

Each pair of agent and model got the same five new people (seeds 101 to 105), one try each, on a brand new Linux computer. Nobody helped.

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
| TuriX 9c54883 | Kimi K3.1 Pro | 1 of 5 | 15/75 | 600 s | $0.54 |
| Kalino 0.2.1 | Muse Spark open | 0 of 5 | 36/75 | 392 s | $1.85 |
<!-- /table -->

The agents: [Kalino](https://github.com/anycua/kalino), [OpenSky by Abhishek764](https://github.com/Abhishek764/opensky) and [TuriX](https://github.com/TurixAI/TuriX-CUA). **There is another, more popular project called [Opensky, by saadkamal](https://github.com/saadkamal/opensky). We have not tested that one.**

Sorted by forms fully right, then by time. **Do not read the order as a ranking:** five runs cannot separate 5 of 5 from 4 of 5. Time and cost are the middle run of five and include failed runs. Cost is tokens times list price, with no discount for repeated text.

## What went wrong when models missed

In 30 open-model runs, 12 forms were fully right, 12 were saved with mistakes, and 6 were never saved. The 12 with mistakes had 51 wrong fields: **31 held a wrong answer and 20 were left blank.** One form alone, the first below, made 12 of those 31. Some of the answers are nowhere on the CV:

- GLM 5.4 in OpenSky filled in a whole different person on seed 104: "Priya Raman" from Ballarat, where the CV says Maya Blake from Toronto. 2 of 15 fields were right, and it saved the form.
- DeepSeek in Kalino entered the referral code "FERN-4821" on seed 101. The CV has no referral code, and the task says to leave such questions blank.
- The start date was wrong or blank on all 12 of those forms, and skills on 9. Both are at the bottom of the CV.

Check a form before you send it, even if the agent says it is done.

## Agents that did not work in our setup

- **DeskDive 0.4.2** never reached the form in three tries with Opus that got going. It keeps only the newest picture, so Opus kept scrolling back to read the CV again. In two of them Claude's service then refused the way DeskDive edits earlier messages.
- **Freefall 0.3.1**: its Linux version is a preview that cannot click freely. On a Mac it works; see the Mac runs below.

These are not scores. A different setup may work, and we would like to hear from the maintainers.

## Practice only

These pairs never got all 15 fields right in practice (seed 1), so they got no official runs. Best practice score, out of 100:

<!-- practice -->
| Agent | Model | Best score | Tries |
|---|---|---|---|
| Kalino | Qwen3.8-27B | 46.7 | 3 |
| Kalino | Inkling 2 Small | 46.7 | 3 |
| Kalino | GLM 5.4 | 46.7 | 2 |
| TuriX | Qwen3.8-27B | 46.7 | 2 |
| TuriX | Muse Spark open | 46.7 | 2 |
| Kalino | Kimi K3.1 Pro | 43.3 | 2 |
| TuriX | DeepSeek V4.1 Flash | 40 | 2 |
| TuriX | Nemotron 3.5 Super VL | 36.7 | 1 |
| TuriX | GLM 5.4 | 30 | 2 |
| OpenSky (Abhishek764) | Kimi K3.1 Pro | 26.7 | 3 |
| OpenSky (Abhishek764) | GLM 5.3 Flash | 3.3 | 3 |
| Kalino | Nemotron 3.5 Super VL | 0 | 2 |
| OpenSky (Abhishek764) | Qwen3.8-27B | 0 | 2 |
| OpenSky (Abhishek764) | DeepSeek V4.1 Flash | 0 | 2 |
| OpenSky (Abhishek764) | Muse Spark open | 0 | 2 |
| OpenSky (Abhishek764) | Nemotron 3.5 Super VL | 0 | 1 |
| OpenSky (Abhishek764) | Inkling 2 Small | 0 | 2 |
| TuriX | GLM 5.3 Flash | 0 | 2 |
<!-- /practice -->

## The Mac runs

OpenAI Skydive, Freefall and TuriX were run on a Mac with Safari, on three other people (seeds 2, 4 and 5). **Do not compare these times with the Linux table.** The computer, browser and people are different.

<!-- mac -->
| Agent | Model | Forms fully right | Fields right | Time | Cost |
|---|---|---|---|---|---|
| OpenAI Skydive 26.1217.1002610 | not stated | 3 of 3 | 45/45 | 24 s | plan |
| Freefall 0.3.0 | Claude Opus 5.6 | 3 of 3 | 45/45 | 71 s | $0.45 |
| Freefall 0.3.0 | GPT-6.3 Astra | 3 of 3 | 45/45 | 105 s | plan |
| Freefall 0.3.0 | Claude Sonnet 5.6 | 3 of 3 | 45/45 | 143 s | $0.32 |
| TuriX 88c777b | Claude Opus 5.6 | 3 of 3 | 45/45 | 207 s | $1.31 |
| TuriX 88c777b | Qwen3.8-27B | 0 of 1 | 7/15 | 233 s | $0.12 |
| Freefall 0.3.0 | Kimi K3.1 Pro | 0 of 3 | 12/45 | 174 s | $0.60 |
| Freefall 0.3.0 | GLM 5.4 | 0 of 3 | 0/45 | 56 s | $0.09 |
| Freefall 0.3.0 | GPT-6 Luna`*` | 0 of 4 | 0/60 | 70 s | plan |
| Freefall 0.3.0 | DeepSeek V4.1 Flash | 0 of 3 | 0/45 | 162 s | $0.04 |
<!-- /mac -->

`*` GPT-6 Luna has four runs: seed 4 was tried twice and ended the same way. TuriX with Qwen has one finished run; the others were stopped because the Mac was in use. Skydive's app does not say which model it uses. Skydive and the GPT models ran on a monthly plan, so there is no cost per form. The Mac setup changed along the way: read [BATTLE-001.md](BATTLE-001.md) before using these numbers.

## Limits

- One task: read a CV, fill in a form in a browser. It says nothing about other work.
- Five runs per pair is a small sample.
- **We broke one of our own rules.** The rules say at most two runs of one model at a time. Claude Opus ran up to four at a time. No Opus call failed or had to wait. A second batch was started by mistake and stopped after seconds, before any score.
- **Six runs were started, stopped and started again.** The open models ran on Nebius. During the last runs we found that its agreement restricts "competitive analysis or benchmarking", so we paused before seeing those scores. The owner of the project then chose to finish them, with the same settings. They are Kalino with Muse Spark and TuriX with Inkling 2 Small, seeds 103 to 105.
- **Time ran out on 4 Kimi forms in TuriX.** TuriX takes at most 10 actions in one step and stops after 5 failed steps in a row. Kimi kept sending 11 to 28 actions. In three of the four TuriX gave up that way, and the clock ran on to 600 seconds.
- Kalino asks Opus for low effort and also asks the open models for low effort. The other two agents use each model's own default, except that TuriX turns thinking off for most Inkling and Kimi calls.
- Kalino asks models for exact pixels. In our click test Muse Spark hit 3 of 8 targets that way and 8 of 8 on a 0-1000 grid, so another agent may suit it better.
- Muse Spark tried to open the page's source code and the developer tools when its clicks missed. Both are switched off in our browser. Its runs still count as failures.
- Kalino stops itself after 100 steps. That ended one Muse Spark run before the time did.
- Some pairs had more practice tries than others while we fixed setup faults. Every try is in `results/runs.csv`.
- Our 200-step limit was meant never to matter, but it ended two practice runs: OpenSky with Qwen and with DeepSeek. No official run reached it.
- The result files say `max_steps` 40. The real limit sent on Linux was 200.
- The computers report 396 GB of memory. That is the host's; each run was limited to 8 GB.
- Nobody outside this project has repeated these runs.

## Check it yourself

- Every run, including practice, failures and runs we spoiled: [`results/runs.csv`](results/runs.csv), with a file for each.
- The rules, saved before the first official run (commit `01cf393`): [`cloud/RULES.md`](cloud/RULES.md).
- Everything we changed in each agent, and every fault we found: [`BATTLE-001.md`](BATTLE-001.md).
- `python3 skybench.py check results/linux/official/*.json` works out each score again from the answers.
- `python3 cloud/publish.py` makes the tables here again from `results/runs.csv`.

SkyBench is independent. It is not affiliated with OpenAI, Anthropic, Nebius, Modal or any agent listed here.
