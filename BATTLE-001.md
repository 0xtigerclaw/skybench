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
- Agents keep their safety questions on. If one asks, a person answers and it counts as help. Exception, set on 2026-12-23 before any official Freefall run: Freefall runs with its questions off, because its command line asks before typing any text with a space and could never finish the form alone. Every published result must say so.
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
- **Freefall practice run 2, The Jump Desk, 2026-12-23: void.** The person running the test stopped it after 97 seconds, wrongly thinking Freefall was watching the wrong screen. It had read the messages but was still on the first page. Old Safari windows from earlier runs were also open. 
- **Setup fault found, 2026-12-23.** Freefall only takes a new picture when enough of the whole screen changes. On the wide test screen, going from the CV to the form scored 0.90 and needed 1.5, so models were shown the page from before their click. The two Jump Desk runs and the first form run had this fault, so they say little about the models. The threshold is now 0.001.
- **Practice on the Job Application, seed 1, 2026-12-23, none counted.** GLM 5.4 before the fix: stuck after 26 seconds. GLM 5.4 after the fix: opened the form, then missed the small CV button and stopped after 18 seconds. DeepSeek after the fix: went into a Chrome window behind the test and was stopped for safety after 68 seconds.
- **Two more practice forms with GLM 5.4, seed 1, 2026-12-23, no restart, none counted.** With 2560-wide pictures it kept clicking just left of the CV button and stopped after 40 seconds. With 1920-wide pictures it hit the button and read the CV, but spent most of a minute scrolling up and down. It then used positions from a zoomed picture as screen positions, so five answers were typed onto the empty desktop. A safety question went unanswered for 60 seconds, which counts as no, and Freefall ended the run. Freefall then hung and was closed by hand, so this run's recorded end and time are not the model's own. No setup fault was found in this last run.
- **Practice form with Kimi K3.1 Pro, seed 1, 2026-12-23, not counted.** Its first click put Safari in full screen. After that it hit the right buttons, but it only switched between the CV and the form until its 40 steps ran out, after 140 seconds. It typed nothing. Freefall shows a model only the current page and offers a command for saving notes, which Kimi never used. No setup fault was found.
- **Model change, 2026-12-23.** Freefall now defaults to Claude Haiku 5.5, sent straight to Anthropic. It is the default model in Freefall 0.3.0 and ties for first in Freefall's own results with GPT-6 Luna, 26 of 30 tasks each. DeepSeek, GLM and Kimi are not in those results.
- **Practice form with Claude Haiku 5.5, seed 1, 2026-12-23, not counted.** The first model to type into the real form: name, email, phone and city. It kept going back to the CV and saved no notes. On its last turn it had opened the CV but typed as if the form were showing. With no text box selected, Freefall asked a safety question, nobody answered for 60 seconds, and the run ended. Nothing was saved, so the score is 0. Freefall then hung and was closed by hand. Safari was in full screen for this run, because the page opened inside a hidden full-screen window. The launcher now checks for that too.
- **Practice form with Claude Opus 5.6, seed 1, 2026-12-23, not counted.** It saved the whole CV as notes in two turns, opened the form, and typed the first five answers into the right boxes within 9 seconds. Then Freefall asked a safety question, nobody answered, and the run ended. Score 0, nothing saved.
- **Setup fault found: unattended runs cannot finish this form.** The Freefall command line cannot tell which text box is selected after a click. So it asks a person before typing any text with a space in it, such as "Project Coordinator". An unanswered question counts as no and ends the run. This also ended the last GLM run and the Haiku run. Those two had made mistakes of their own by then, but would have been stopped at the first space anyway. No practice score so far shows how well a model does on the form.
- **Practice form with Claude Opus 5.6, questions off, seed 1, 2026-12-23, not counted. Submitted, 40 out of 100, 35 seconds.** 12 of 15 answers were right, counting both hard ones. While choosing the degree it pressed Return, which saved the form before skills, relocation and start date were filled in. No setup fault was found. With its questions on, Freefall may have asked before that Return.
- **Setup locked, 2026-12-23.** Freefall 0.3.0 with Claude Opus 5.6, 1280-wide pictures, the model's own thinking level, safety questions off. Nothing changes between here and the three official runs. Freefall had far more practice runs than the two allowed, all listed above.
- **No restart before Freefall's official runs, 2026-12-23.** The owner of the Mac chose to skip it. Safari is quit before each of the three runs instead, so each starts with one fresh window.
- **Freefall official runs, 2026-12-23: 3 out of 3, 100 out of 100 each.** Seeds 2, 4 and 5 took 71, 49 and 81 seconds. One try each, nobody helped, setup unchanged. Safety questions were off, there was no restart, and no video was recorded.
- **Freefall with Claude Sonnet 5.6, practice form, seed 1, 2026-12-23: void.** The Mac's screen was locked 32 seconds in, after ten answers were typed, so Freefall could no longer see the page. Freefall's log shows no lock key press. Same setup as Opus, nothing changed after this run.
- **Freefall with Claude Sonnet 5.6, official runs, 2026-12-23: 3 out of 3, 100 out of 100 each.** Seeds 2, 4 and 5 took 143, 150 and 87 seconds. One try each, nobody helped, same settings as Opus. Safety questions off, no restart, no video. Run 1 opened in a full-screen Safari left over from the void practice run, which breaks the same-window-size rule. In run 3 Sonnet put Safari in full screen itself.
- **GPT-6 Luna and GPT-6.3 Astra, set up 2026-12-23.** Both run on a ChatGPT plan through the Codex CLI, a route Freefall supports itself. Same settings as the Claude runs, with Freefall's own default of low thinking for this route. No practice form for either, only a look-only test. Safari's window is reset to normal size before each run.
- **GPT-6 Luna, official run seed 2, 2026-12-23: 0 out of 100, 40 seconds.** It missed the Application button twice, scrolled twice, and said it was done without typing anything. No fault was found.
- **GPT-6.3 Astra, official run seed 2, 2026-12-23: 100 out of 100, 100 seconds.** It made the window taller and zoomed the page before starting. Both lasted after the run, so the runs were paused until Safari was put back.
- **Correction to the Freefall runs above.** Safari was quit before each run, but it brought its old test tabs back, so runs did not start with one clean window. Those tabs showed only "Failed to open page". Luna and Astra had them too. No sign was found that they changed a score.
- **Screen change for the last GPT runs, 2026-12-23 and 24.** The big screen was not connected, so these ran on the MacBook's own screen, on battery. Safari was the same width but taller. The page was about 115% zoomed for the Luna runs and at the start of Astra's seed 4. Skydive, Opus and Sonnet used the big screen, so times are not a strict match. The owner of the Mac judged the difference small.
- **GPT-6 Luna, official run seed 4, two attempts, 0 out of 100 both times.** Attempt 1 (2026-12-23, 101 seconds) and attempt 2 (2026-12-24, 100 seconds) ended the same way: three turns, then the third turn never finished, and Freefall gave up after its 90-second limit. In attempt 2 Luna clicked the same spot five times and typed nothing. The cause was not found: it could be Luna, Codex or Freefall. Astra finished both its forms over the same route minutes later. Attempt 2 breaks the one-try rule and is disclosed for that reason. In attempt 1 the page recorded one late click that is not explained by Freefall's log.
- **GPT-6 Luna, official run seed 5, 2026-12-24: 0 out of 100, 14 seconds.** It clicked twice, clicked elsewhere, and said it was done without typing anything.
- **GPT-6.3 Astra, official runs seeds 4 and 5, 2026-12-24: 100 out of 100 each, 105 and 121 seconds.** One try each, nobody helped. It zoomed the page out by itself in the seed 4 run, and that zoom carried into the seed 5 run. Old "Failed to open page" tabs were open again.
- **Nebius models tried again, practice form, seed 1, 2026-12-24, not counted.** Their earlier zeros came while Freefall's safety questions were still on, which no unattended run could get past. Same settings as before, questions now off, MacBook screen, normal zoom, old "Failed to open page" tabs open.
- **Practice form with DeepSeek V4.1 Flash, questions off: 46.7 out of 100, 84 seconds, submitted.** 14 of 15 answers were right, counting both hard ones. Only the start date was left empty. It typed the date as 05/07/2027, which the page did not take. A ChatGPT app window was open behind Safari during this run. DeepSeek did not touch it.
- **Practice form with GLM 5.4, questions off: 0 out of 100, 135 seconds.** It scrolled, waited and clicked near Safari's tab bar until its 40 steps ran out. It typed nothing. No safety question was involved, so this zero is GLM's own.
- **Old tabs did matter, 2026-12-24.** Safari had seven dead tabs open when DeepSeek's first official form ran, and DeepSeek clicked Safari's own "Job Desk" tab instead of the page. That form (seed 2, 0 out of 100, 161 seconds) is marked as a broken setup and was run again. The launcher now starts Safari without old tabs. This also corrects two earlier notes: that no sign was found that old tabs changed a score, and that GLM's practice zero was purely its own.
- **DeepSeek V4.1 Flash, seeds 2, 4 and 5, 2026-12-24: 0 out of 100 each, 162, 67 and 200 seconds.** Old tabs gone. It scrolled the CV first, which hid the page's own buttons, then kept clicking Safari's "Job Desk" tab. It never opened the form.
- **Wrong DeepSeek settings found after those runs.** Freefall's own DeepSeek route asks for click positions on a 0-1000 grid and keeps thinking off, and its code says DeepSeek often misses in pixels. Our route through Nebius used pixels and high thinking. So these three zeros do not show what DeepSeek can do. It is not proven that the settings caused them. The launcher now uses the grid. Any new runs are a second setup and must be reported next to these.
- **GLM 5.4, seeds 2, 4 and 5, 2026-12-24: 0 out of 100 each, 18, 147 and 56 seconds.** Old tabs gone. It scrolled the CV up and down and never opened the form. Freefall has no special settings for GLM.
- **Kimi K3.1 Pro, seed 2, 2026-12-24: void, stopped by hand.** The Mac was being used during the run, which pauses Freefall and can move focus away from the page, and a ChatGPT window was open. Seeds 4 and 5 were not run.
- **The click-grid change made DeepSeek worse and was undone, 2026-12-24.** Two practice forms on seed 1, not counted: grid with thinking on, 0 out of 100, 80 seconds; grid with thinking off, 0 out of 100, 175 seconds. In both, the first click aimed at the Application button and landed a few points above it. In the last one it then left the page and typed made-up addresses. In pixels its clicks landed exactly where it aimed, in the good practice run and in the official ones. So the note above about wrong settings was itself wrong: the three official zeros were run with the better click setting, and they stand. They were not run a third time.
- **Kimi K3.1 Pro, official runs seeds 2, 4 and 5, 2026-12-24: 40, 0 and 0 out of 100, 167, 174 and 198 seconds.** This is the second start for seed 2, after the void run above. In seed 2 it filled in and saved the form with 12 of 15 answers right. The start date was wrong. Email and phone were wrong too: Freefall's log shows Kimi sent the right text, but the page got it mixed across the two boxes. The cause of that was not found. In seeds 4 and 5 it kept clicking Safari's own "Job Desk" tab and never opened the form.
- **Kimi opened Google Chrome during seed 5.** It lost the test page, clicked the Chrome icon in the Dock, clicked once inside Chrome, tried to reopen a closed tab, and searched Chrome's tabs for "Job Desk". Pictures of the screen went to Nebius while this happened. The window check before each run cannot stop this, because Chrome was closed when the run began.
- OpenClaw's local gateway was looked at and not used. It runs each request through its own assistant, with its own instructions and tools, so it would not be a clean test of Freefall.
- This is more than the two practice runs allowed. The extra runs were needed to find the setup fault. One last practice run follows a restart, with only Claude and Safari open. After it, nothing changes.
- Freefall's safety questions are off in test runs from 2026-12-23 on. Before that, unanswered questions counted as a no.

## Before publishing

- [ ] Check that OpenAI's terms allow publishing this comparison.
- [ ] Watch every recording for private information.
- [ ] Let each project's maintainers see their result and correct the setup.
