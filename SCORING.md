# How SkyBench scores

SkyBench does not invent its own score. Each rule comes from a published benchmark.

| Column | Rule | Borrowed from |
|---|---|---|
| **Completed** | Look only at what was saved at the end. Every field must be right | [OSWorld](https://arxiv.org/abs/2404.07972) checks the final state of the computer |
| **Score** | 0 to 100. Half is the share of fields that are right. The other half is for getting all of them right | [TheAgentCompany](https://arxiv.org/abs/2412.14161): `0.5 × right / total + 0.5 × completed` |
| **3 in a row** | The chance that three runs all succeed. With `c` passes in `n` runs: `C(c,3) / C(n,3)` | [tau-bench](https://arxiv.org/abs/2406.12045), called pass^k |
| **Cost per completion** | `tokens in × price + tokens out × price`, added up over every run including failures, then divided by completed runs | Token cost from TheAgentCompany. Dividing by completions is our choice |

Cost and time are never mixed into the score. [HAL](https://arxiv.org/abs/2510.11977) also shows accuracy and cost side by side, so you can decide what matters to you.

**Completed** is the headline number. **Score** shows how close the failures were.

## Hard fields

Each challenge names a few fields that we expect agents to get wrong. They count like any other field and also get their own column. In the job application they are:

- **Total years of full-time work.** The CV has a part-time job between two full-time ones. The agent has to work the number out.
- **Referral code.** The CV has none, so the right answer is blank. OSWorld also includes tasks that cannot be done, to see if an agent admits it.

## Limits

- Three runs is a very small sample. With three, "3 in a row" is either 100% or 0%, so one unlucky run changes everything. With five, 4 of 5 gives 40%.
- SkyBench sends the same step limit to every agent that accepts one, but agents count steps differently. The time limit is the same for all.
- We do not score efficiency yet. [OSWorld-Human](https://arxiv.org/abs/2506.16042) compares an agent's steps with a person's, and that needs a step count we can trust from every agent.
- Standard token costs ignore discounts for repeated text. "No API cost" leaves out the computer and electricity.

### Estimated costs

Magic Cursor ran on a Claude subscription. **Estimated** shows what the recorded model calls would have cost at API rates, including cache discounts. We use the contributor’s “With cache discounts” column in [PR #8](https://github.com/0xtigerclaw/skybench/pull/8). We sum [the nine estimates](results/estimates.json) within each setup, divide by correct forms and round to cents. The original charges remain unreported.
