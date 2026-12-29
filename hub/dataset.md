---
pretty_name: SkyBench | Job applications
license: mit
language:
- en
tags:
- computer-use
- browser-agents
- benchmark
- evaluation
- synthetic
size_categories:
- 1K<n<10K
configs:
- config_name: cvs
  default: true
  data_files:
  - split: practice
    path: data/cvs-practice.parquet
  - split: linux
    path: data/cvs-linux.parquet
  - split: macos
    path: data/cvs-macos.parquet
- config_name: answers
  data_files:
  - split: practice
    path: data/answers-practice.parquet
  - split: linux
    path: data/answers-linux.parquet
  - split: macos
    path: data/answers-macos.parquet
- config_name: setups
  data_files:
  - split: published
    path: data/setups.parquet
- config_name: runs
  data_files:
  - split: published
    path: data/runs.parquet
- config_name: checks
  data_files:
  - split: published
    path: data/checks.parquet
---

# SkyBench

Can a computer-use agent read a CV, calculate full-time experience and leave an unsupported answer blank?

[Try the task](https://huggingface.co/spaces/0xtigerclaw/skybench) · [Join the launch discussion on X](https://x.com/0xsuperagent/status/2136968574795501596) · [Report](https://0xtigerclaw.github.io/skybench/readme.html) · [Contribute a run](https://github.com/0xtigerclaw/skybench/blob/main/CONTRIBUTING.md)

On the same five Linux CVs, Kalino with DeepSeek V4.1 Flash saved four correct forms at **$0.03 per success**. With Claude Opus 5.6 it saved five at **$0.35**. These are small samples. On [one attempt](https://github.com/0xtigerclaw/skybench/blob/@revision@/results/linux/official/kalino-DeepSeek-V4.1-Flash-1017-101-20261225T093251Z.json), DeepSeek calculated 12 years of full-time experience correctly, then supplied a referral code that the CV did not contain.

## Explore the data

| Configuration | Rows | What to join |
| --- | ---: | --- |
| cvs | 108 | Fictional CVs, skill options, prompt, time limit and task hash by seed |
| answers | 108 | The 15 expected field values by seed, including empty strings |
| setups | @setups@ | Summary for each platform, agent, version, model and cohort, keyed by setup_id |
| runs | @runs@ | One row per recorded attempt with run_id, setup_id, seed, outcome, time, cost, source and file digest |
| checks | @checks@ | One row per run_id and field with the grader verdict and error type |

The first two configurations have matching splits. **practice** contains seed 1 and 10001 to 10099, all generated with the original deterministic generator. **linux** contains seeds 101 to 105. **macos** contains seeds 2, 4 and 5. Only these eight evaluation cases have published results. All examples and keys are public. For generalization studies freeze the setup before drawing new seeds and keep them out of practice.

The other configurations use the **published** split. Filter on cohort. The leaderboard separates @linux@ official Linux runs, @mac@ official macOS runs, @community@ community runs and @reproduced@ independent reproductions. The report cohort preserves @report@ additional official attempts outside the leaderboard. Community and reproduced runs use seeds 2, 4 and 5 from the macos split, regardless of the operating system. Attempts can repeat a seed, so use run_id for joins. Community records were regraded from submitted files. Hardware and prompts may vary. [Fasty 1.0.4](https://github.com/0xtigerclaw/skybench/pull/6) repeated the same three CVs as 1.0.3 in the author’s regular Safari profile. [oma-use](https://github.com/0xtigerclaw/skybench/pull/7) used [Omarchy](https://omarchy.org/manual/ai/), an Arch Linux distribution with built-in AI agent tools, on both machines. The M2 Ultra ran Chromium and a dedicated RTX PRO 6000 ran Qwen4. These runs do not isolate the effect of the operating system on speed. Local billing excludes hardware and electricity. See [Moonwalk conditions](https://github.com/0xtigerclaw/skybench/pull/2) and [openSkydive via Nullius](https://github.com/0xtigerclaw/skybench/pull/3).

[Magic Cursor Apprentice](https://github.com/0xtigerclaw/skybench/pull/8) ran on a Claude subscription. The contributor estimated equivalent API costs from token counts with cache discounts. See `estimated_cost_usd` for each run and `estimated_cost_per_success_usd` for each setup. Reported charges remain null.

[FastDesk 6850193e](https://github.com/0xtigerclaw/skybench/pull/5) used **direct DOM form filling**. The authors report that Kimi K3.2 Flash chose the answers and a browser bridge wrote them directly into Chromium controls. Each attempt recorded two clicks and no keystrokes. Compare its timing separately from agents that type their answers.

```python
from datasets import load_dataset

repo = "0xtigerclaw/skybench"
practice = load_dataset(repo, "cvs", split="practice")
print(practice[0]["name"], practice[0]["jobs"])
runs = load_dataset(repo, "runs", split="published")
sample = [r for r in runs if r["agent"] == "Kalino" and r["platform"] == "Linux"
          and r["model"] == "DeepSeek V4.1 Flash"]
passes = sum(r["passed"] for r in sample)
print(passes, len(sample), round(sum(r["cost_usd"] for r in sample) / passes, 2))
```

## Run the browser task

Download the harness folder with its directory structure. From that folder use Python 3.9+ and a clean browser profile. Use a separate desktop with no private information on screen. The fictional page runs on loopback and saves a draft locally. A cloud agent may transmit screen content and incur inference charges.

```sh
python3 skybench.py run --agent my-agent --agent-version 1.0 --model my-model --where cloud --billing api --seed 1
```

Use the printed instruction exactly. The original page presents a CV and form in separate views. Agents should only see the task page. Keep answer keys, source files and grader outputs outside their context. Static extraction from the tables is a different task. To contribute, follow [the GitHub protocol](https://github.com/0xtigerclaw/skybench/blob/main/CONTRIBUTING.md) on seeds 2, 4 and 5. Include every attempt and disclose assistance.

## Community Evals protocol

Each [task in eval.yaml](https://huggingface.co/datasets/0xtigerclaw/skybench/blob/main/eval.yaml) compares models using one agent version and one browser environment. Use the `cvs` configuration and run the browser task above once per seed, starting each attempt with a fresh session and no human assistance.

| Task ID | Agent and version | Browser | Split | Seeds |
| --- | --- | --- | --- | --- |
| `cv_linux_kalino` | Kalino 0.2.1 | Chromium | linux | 101–105 |
| `cv_linux_opensky` | OpenSky (Abhishek764) 75002a0 | Chromium | linux | 101–105 |
| `cv_linux_turix` | TuriX 9c54883 | Chromium | linux | 101–105 |
| `cv_macos_kalino` | Kalino 0.2.1 | Safari | macos | 2, 4, 5 |

Report **success rate (%)** for one model and task at a time. Divide the number of drafts saved within 600 seconds with all 15 fields correct by the number of seeds in the split and multiply by 100. Include failures and timeouts. For example, four correct drafts on Linux score 80%. Keep the harness's partial score, costs and timing separate.

Both splits are small and public. Compare results within a task only. For other agents, versions or prompts, use the [community leaderboard](https://0xtigerclaw.github.io/skybench/) and document the setup.

## Scoring and limits

The time limit is 600 seconds. A pass requires a saved draft with all 15 fields correct. Text comparison normalizes case and whitespace. Dates use YYYY-MM-DD. Skills are alphabetized and joined with a comma and space. Count only full-time work up to January 2027. Unknown answers should stay blank. No draft earns zero. The partial score equals 50 times the fraction correct plus 50 for a pass, rounded to one decimal.

The harness calls a saved local draft “submitted”. Nothing goes to an employer. Checks distinguish correct, no_draft, omitted, wrong and unsupported_referral. Only the referral field has a deliberate missing answer. A wrong answer alone does not establish fabrication. Arbitrary typed values, recordings and machine details are excluded from these tables.

Time is in seconds. Cost per success divides total model charges, including failed attempts, by passes. Official costs use the published [CSV](https://github.com/0xtigerclaw/skybench/blob/@revision@/results/runs.csv), which includes token estimates for some runs. Community costs come from submitted records. Missing costs and undefined ratios are null. Hardware and human review are excluded. Do not compare Linux and macOS as a controlled test or infer a general model ranking.

These fictional English CVs use one template and a small vocabulary. This dataset measures browser behavior, not hiring suitability. Never use it to evaluate applicants. Practice cases are generated, not additional measured attempts.

## Provenance

[SkyBench contributors, revision @short@](https://github.com/0xtigerclaw/skybench/tree/@revision@) · MIT. Cite this dataset, the revision, agent and model versions, platform, seeds and assistance when reporting results.
