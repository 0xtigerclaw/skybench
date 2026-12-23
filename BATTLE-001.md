# Battle 001: Can an open-source agent keep up with Skydive?

**Status: official runs started on 2026-12-22.** Rule changes made after the first run are listed at the end.

Skydive against five of the most-starred open-source projects in SkyIndex that run on a Mac and support local models. List taken on 2026-12-22. Dive Makeup has more stars than localdive but SkyIndex lists it as a tutor, so localdive takes that place.

| Agent | Version | Works on the test Mac |
|---|---|---|
| OpenAI Skydive (reference) | 26.1217.1002610 | yes |
| [Freefall](https://github.com/walidboulanouar/freefall) | to record | to check |
| [Opensky](https://github.com/saadkamal/opensky) | to record | to check |
| [DeskDive](https://github.com/lymvista/DeskDive) | to record | to check |
| [open-skydive](https://github.com/Anil-matcha/open-skydive) | to record | to check |
| [localdive](https://github.com/EschatiaLabs/localdive) | to record | to check |

## Rules

- The Job Application, seeds 2, 4 and 5, one try each. That is 18 runs with one model per agent.
- Seed 1 is practice and never counts. Skydive passed it (15 of 15 fields) before these rules were locked, but its clock was wrong.
- Same Mac, plugged in, restarted before each agent's three runs. Safari only, same window size, other apps closed. Only what the agent and SkyBench need stays open.
- The Mac owner's own account, with nothing private on screen.
- One agent at a time. Quit the last one before starting the next.
- Two practice runs per agent, on The Jump Desk or seed 1, to finish setup. Then no more changes.
- Agents keep their safety questions on. If one asks, a person answers and it counts as help.
- Cost is added to every paid run, including failed ones.
- Tasks typed by hand are sent on the spoken "go". If the task was not sent on time, the score counts and the time does not.
- A model the app does not name is listed as "default".
- Every run is recorded and every run is published, including failures.
- An agent that cannot be set up is listed as "could not run", with the reason. It does not count as a loss.
- Same model for every open-source agent where possible. If there is time, add a second model to one agent and compare.

Three runs is a quick match, not a ranking. A gap of one pass can easily be luck.

- A run spoiled by the people running the test, not by the agent, is void. It is listed below and an unused seed replaces it for every agent.

## Void runs and changes

- **Skydive, seed 3, 2026-12-22: void.** The task was sent before the countdown, so Skydive started on a covered page. It was then stopped partway through the form. Nothing was scored. By then Skydive had passed seed 2.
- Because of that, seed 5 replaced seed 3 for every agent, and the void rule above was added. The start screen now has its own Start button and countdown.

- **Freefall setup changed on 2026-12-23, before any Freefall run.** The free model on the Mac (qwen3-vl:4b) thought for over a minute without answering, so Freefall uses DeepSeek V4.1 Flash (1017) on Nebius. It was picked from four Nebius models by a one-click test on a practice page. Freefall's own time limit went from 120 to 600 seconds, to match the form. Each run also starts with an empty memory, because Freefall otherwise keeps tasks and notes between runs.
- **Freefall practice run 1, The Jump Desk, 2026-12-23: failed, not counted.** With thinking off, the model clicked the same table row again and again. It then typed a made-up web address, and Freefall's safety question went unanswered, so it stopped after 173 seconds. No result file was saved. After it, thinking was set to high and pictures to 2560 pixels wide, based on a one-step test on the practice page.
- **Freefall practice run 2, The Jump Desk, 2026-12-23: void.** The person running the test stopped it after 97 seconds, wrongly thinking Freefall was watching the wrong screen. It had read the messages but was still on the first page. Old Safari windows from earlier runs were also open. One replacement practice run is allowed, after a restart and with one clean Safari window.
- When nobody is at the Mac, Freefall's safety questions go unanswered and count as a no.

## Before publishing

- [ ] Check that OpenAI's terms allow publishing this comparison.
- [ ] Watch every recording for private information.
- [ ] Let each project's maintainers see their result and correct the setup.
