# Rules for the laptop-sized model: Qwen3.5 9B on the Jump Desk

Written before these runs. Anything not said here is the same as in [RULES-2.md](RULES-2.md).

- **The question:** can a model small enough for a 16 GB laptop fill in this form?
- **The model:** Qwen3.5 9B in the 5.7 GB version (Q4_K_M), run by llama.cpp on the test machine itself, on one rented graphics card (Nvidia L4). Nothing is sent to a model service. The clock starts once the model is ready.
- **The agents:** Kalino and TuriX, same versions and settings as in Battle 2.
- **The forms:** the five from Battle 2, seeds 201 to 205, one run each. TuriX gets one practice form (seed 1) first. It runs the five forms if that practice shows the setup works, whatever the score.
- **Kept apart from Battle 2.** There, a pair needed a fully right practice form to take part. Qwen3.5 9B had 5 of 6 fields right in Kalino, so these runs get their own table.
- **Every run has its own graphics card**, so more than two may go at once.
- A run is repeated only if the machine broke. All tries are listed.
- **The times are not laptop times.** This card is faster than a laptop. Whether a laptop is fast enough is a separate test.

## Changed at 14:43 on 25 December 2026, before any run below

- **The card is now an Nvidia A10.** Modal took three L4 machines away partway through a run and had no more L4 cards for the next 26 minutes.
- By then Kalino had finished seeds 202, 203 and 204 on an L4, with 5, 4 and 5 of 6 fields right. We had seen those scores.
- **All ten forms are run again from the start on the A10**, so the times can be compared, and TuriX gets its practice form there too. The three L4 runs are published as "old" and are not in the table.
- Nothing else changed: same model file, agents, settings and forms.
