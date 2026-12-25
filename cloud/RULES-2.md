# Rules for Battle 2: The Jump Desk, on Linux

Written before any agent ran this task on Linux. The commit date of this file shows that. Anything not said here is the same as in [RULES.md](RULES.md): the machine, the relay, the hidden answers, the browser settings, and at most two runs of one model at the same time.

## The question

Do the results of Battle 1 hold on a different task?

## The task

A customer writes twice. The agent has to notice that the second message changes the day, compare eight jumps over two pages with a gear fee on top of the price, close a notice that pops up, and fill in a booking form with six fields. It then presses **Save draft**.

The time limit is 600 seconds, as in Battle 1. It was 180 until now. We changed it before the first Linux run, so that slow agents are not failed for speed alone. Two tries on a Mac under the old limit are kept in `results/mac/old`.

## Who takes part

The ten pairs of agent and model that got official runs in Battle 1. The same versions and the same settings. No pair is added or dropped because of how it does here.

## Practice and official runs

- **Seed 1 is practice.** One run for each pair, to find setup faults. A fault may be fixed and the practice run again. The log says so.
- **Seeds 201 to 205 are official.** No agent has seen them. Every pair gets all five, whatever its practice score was.
- Settings are frozen before the first official run.

## Failures

The same as in Battle 1. Every official run is kept and counted. A run is repeated only if the machine or the model service broke, and the broken run is published too.

## What we report

The same as in Battle 1, in a table of its own. The two tasks are not added up into one score.

## What we expect, written down in advance

The form is shorter, but one wrong choice of jump fails it. We do not know who will do well. If the order of the pairs changes a lot, that says Battle 1 was mostly about one form.

## Changed after practice, before the official runs

A full stop at the end of the note to the instructor no longer makes it wrong. In practice Kimi wrote “First time jumper.” for “First time jumper”, which nobody would call a mistake. This holds for the note only, for every pair. The practice runs were graded before this change. The page and the task did not change.
