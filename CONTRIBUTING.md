# Contributing

## Add a result

1. Run the same agent and model on seeds 1 to 5. Add `--seed 1`, then `--seed 2`, and so on. Everyone then gets the same five versions of the task.
2. Record your screen if you can. Upload the video anywhere and add it with `--video https://...`.
3. Open the files in `results/local/` and read them. They hold your answers, input timing and computer model. They do not hold your name, typed keys or file paths.
4. Copy all five into `results/community/`, including the failures.
5. Run these, then open a pull request:

```bash
python3 skybench.py check results/community/*.json
python3 skybench.py table
```

The check works out the right answer again from the seed, so a wrong score is caught. It cannot prove that an agent did the work. That is why there are two labels:

- **community**: one person reported it.
- **reproduced**: someone else ran the same agent, version and model and got a similar pass rate. A maintainer then moves the files to `results/reproduced/`.

Please say in the pull request if you work on the agent you tested.

## Add a challenge

Make a folder in `challenges/` with three files:

| File | What it holds |
|---|---|
| `challenge.json` | Title, instruction and time limit |
| `rules.py` | `make(seed)`, which returns the page data and the right answer |
| `page.html` | The page. Put `/*DATA*/null` where the data goes, load `bench.js`, and call `SkyBench.submit({...})` when done |

Copy `challenges/jump-desk` to start. Rules for a good one:

- Fake data only. No real sites, accounts or people.
- One right answer that code can check.
- The same seed always makes the same task. Do not use Python's `random`, which can change between versions.
- A person can finish it in under a minute.

Changing a published challenge breaks its old results, so make a new folder instead.

## Run the tests

```bash
python3 -m unittest discover tests
```
