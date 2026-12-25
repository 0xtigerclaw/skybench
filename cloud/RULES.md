# Rules for the Linux cloud battle

Written before the first official run. The commit date of this file shows that.

## The question

Which computer-use agents, with which models, can fill in the Job Application form without help?

## What stays the same for every run

- **Load:** at most two runs of one model at the same time, because the model service gets overloaded.
- **Machine:** a brand new Linux computer on Modal, 4 CPUs, 8 GB, 1440x900 screen, Chromium. It is deleted afterwards.
- **Task:** the same words and 600 seconds. Agents that need a step limit get 200, which is meant never to matter. In practice a limit of 40 stopped Opensky, which does one small action per step, while Kalino does up to 12.
- **Agent version:** one fixed version each, listed in `cloud/app.py`.
- **Model:** every call goes through `cloud/relay.py`. It refuses any other model, and records the model name the service answers with and the tokens used.
- **Answers:** the file holding the right answers is deleted from the machine before the agent starts.
- **Browser:** developer tools and typed scripts are switched off, so the page has to be used the way a person would. In practice one model opened the developer tools to press a button it kept missing.
- **Page contents:** the browser shares its list of buttons and fields with every agent, as Safari on a Mac does. Agents may use it or not.
- **Questions:** agents that normally ask before saving, sending or paying have that turned off, because nobody is there to answer.

## Practice and official runs

- **Seed 1 is practice.** Setup and settings may only be changed because of practice runs. Practice scores are never mixed with official ones.
- **Seeds 101 to 105 are official.** Nobody has run an agent on them. Every agent and model pair gets the same five.
- Settings are frozen before the first official run. If one must change later, all five runs of every pair it touches are done again, and the old ones are still published.

## Which pairs get official runs

- Every agent is first tried with Claude Opus 5.6. If an agent cannot pass practice with a strong model, we look for a setup fault before blaming anything.
- A pair of agent and model gets official runs if it filled in the whole practice form, all 15 fields, at least once on Linux. Every other pair is listed with its practice score, marked as practice only. Some pairs had more practice tries than others, because setup faults were being fixed; the log says how many.
- An agent we could not get working is listed as "not working in our setup", with the reason. It gets no score.

## Failures

- Every official run is kept and counted. No run is repeated because its score was bad.
- A run is repeated only if the machine or the model service broke: the page never loaded, the machine was lost, or the service answered with errors until the agent gave up. The broken run is published too, with the reason.
- When the model service says it is too busy, the relay waits and asks again for up to 90 seconds, the same for every agent. The clock keeps running, and the waiting time is reported.
- Running out of time, stopping early, or saving a wrong form is a failure of the agent and model.

## What we report

- **Completed:** how many of five forms were fully right. This is the headline.
- **Score, right fields, time and cost** for each run, with the median. Cost is tokens times list price, with no discount for repeated text.
- Five runs is a small sample. 5 of 5 and 4 of 5 are not clearly different, so we do not rank agents that close.

## What must be said next to the results

- These are Linux runs. The earlier Mac runs, including OpenAI Skydive, used Safari on another machine and are a separate table.
- One task only: reading a CV and filling in a form in a browser.
- Our changes to each agent are listed in `BATTLE-001.md`.
