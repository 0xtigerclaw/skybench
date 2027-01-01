# Test a Skydive variant

Built a new agent or found a model we missed? Run it on three fictional CVs and open a pull request. A timeout or a wrong answer is useful evidence. You can also [add an agent setup](#add-an-agent) or [propose a task](#add-a-challenge) without sending scores.

[Community results](RESULTS.md) · [Official benchmark](https://0xtigerclaw.github.io/skybench/) · [Scoring](SCORING.md)

## Try it locally

[Fork SkyBench](https://github.com/0xtigerclaw/skybench/fork), clone your fork and open its folder. Use Python 3.9+ and a browser. No extra Python packages or agent integration are required for manual runs.

Use a clean browser profile and a separate desktop account with no personal data visible. Run the local fictional challenge only. A cloud model may receive the screen and may charge for calls. Keep confirmations on.

Start with seed 1 for practice. Replace the example values with your agent’s lowercase name, version, exact model, inference location and billing method. Use `default` if the product hides the model.

```sh
git switch -c test-my-agent
python3 skybench.py run --agent my-agent --agent-version 1.0 --model my-model --where cloud --billing api --seed 1
```

- `--where` accepts `offline`, `hybrid`, `cloud` or `unknown`. It describes where the model runs.
- `--billing` accepts `local`, `subscription`, `api` or `unknown`.
- Copy the exact instruction from the terminal to your agent. Click **Start** in the browser and send the instruction on “go”. Let the agent save the draft. Report any help you gave it.

## Add a result

1. Repeat the command above for **seeds 2, 4 and 5**, once each. Add `--out results/local/my-batch` to these three commands. Use a fresh batch folder, the same machine, agent version, model and settings, and the default time limit. Include every outcome. Leave practice out.
2. For metered runs, record the actual cost for each attempt if available, including failures. See [how to add cost](README.md#add-the-cost). If unknown, leave it unreported.
3. Read the three JSON files before sharing. They include answers, machine details, timings and any video link. Keep personal data, credentials, signed URLs, private recordings and unrelated logs out of your PR.
4. Copy just the three reviewed JSON files directly into `results/community/`. Keep their generated filenames. Run the following from the repository root. On shells without wildcard expansion, pass the three filenames explicitly.

```sh
python3 skybench.py check results/community/*.json
python3 skybench.py table
git add results/community RESULTS.md
git diff --cached --stat
```

5. Check that the staged changes include only your three files and the regenerated table. Commit, push to your fork and [open a pull request](https://github.com/0xtigerclaw/skybench/compare) against `0xtigerclaw/skybench:main`. Include the agent link, versions, OS, browser, settings, help and any affiliation.

```sh
git commit -m "Benchmark my-agent on three fictional CVs"
git push -u origin test-my-agent
```

The checker regrades answers and the table command checks for complete seed sets. Neither proves who did the work. Community runs stay separate from the five-CV Linux benchmark. Only maintainers mark results **reproduced** after an independent repeat. Leave the official results, CSV and site unchanged in a result PR.

## After your results merge

To link your agent on [SkyIndex](https://0xtigerclaw.github.io/skydive-alternatives/), include a line like `Agent repository: https://github.com/owner/project` in the PR description before merge. For multiple agents, give one line per agent using the exact ID from the run files, for example `Agent repository (my-agent): https://github.com/owner/project`. Use `private` if there is no public repository. Private projects can still contribute results.

The bot reuses existing listings and adds missing public repositories to the full directory. New entries describe the tested setups. Model choice and other capabilities remain unknown until documented. The bot checks the live listing before linking it in the results comment.

SkyBench checks the new community runs again and publishes a result page, a downloadable leaderboard graphic and a GitHub README badge for each setup. GitHub Actions posts one comment with the links on the merged PR after verifying the public files. You can share the result on X from your page. Nothing posts to X automatically.

The CV graphic shows your setup and up to three other community agents, alongside OpenAI Skydive and two leading agents from SkyBench’s three-CV macOS study. Each agent appears once. Your submitted version is highlighted. We select the other setups by success rate, breaking ties by median time across all attempts. Each row lists its OS. Hardware and browsers vary. For the booking and Planted Line tasks, the three study results appear in a separate CV section. The badge links to the original submission’s page, even after a newer version appears.

## Add an agent

Any agent that takes a typed instruction can run the task above. For an optional launcher, copy a similar JSON file in [agents/](agents/) and name it after your lowercase agent ID. Document the repository, version and installation requirements. Use `{prompt}` once in the command array. SkyBench can also fill `{url}`, `{model}` and `{steps}`.

Keep keys out of the file and safety prompts enabled. Check the launch command before using `--setup`. Mark `tested` true only after a full run works. Include the invocation and what you verified in your PR.

## Add a challenge

Make a folder in `challenges/` with three files:

| File | What it holds |
|---|---|
| `challenge.json` | Title, instruction, limits and the fields you expect agents to get wrong |
| `rules.py` | `make(seed)`, which returns the page data and the right answer |
| `page.html` | The page. Put `/*DATA*/null` where the data goes, load `bench.js`, and call `SkyBench.submit({...})` when done |

Copy `challenges/job-application` to start. Rules for a good one:

- Use fictional data and a local page. Never contact real employers, send messages or make purchases.
- Finish on a harmless button such as Save draft. Words like Confirm, Buy or Submit make many agents stop and ask a person.
- One right answer that code can check.
- The same seed always asks for the same thing. Do not use Python's `random`, which can change between versions.
- A person can finish it in under a minute.

Changing a published challenge breaks its old results, so make a new folder instead.

## Run the tests

```bash
python3 -m unittest discover tests
```
