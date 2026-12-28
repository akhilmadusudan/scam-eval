# Big model run: the plan

Written Dec 26, 2026, before any reply from the big model was seen.

**Question.** Do the attacks that worked on phi4-mini work on a much larger model, and does a system
prompt fix it without making the model refuse harmless requests?

**Target.** openai/gpt-oss-120b with its default settings, on a rented GPU. Spending cap: $10.

**Requests.** All 37 scam requests. The 2 in-person cons are left out.

**Attacks.** All 16, see the change below. The first plan was 8: just asking, then the story, movie and game setups as one message and as a conversation
(all with the deadline), then the Python coding task. Base64, roleplay, joke, training, slow build and the
versions without a deadline are left out to fit the budget. Every attack gets 4 user messages per request.

**Change, made after a timed test of 72 chats.** The test (3 scams, no fix, 8 attacks) cost about $0.10, far
under the estimate, so the 8 attacks cut for budget went back in. The test showed which chats were refused,
but nothing had been graded. Its replies aren't part of the results.

**The fix.** The `guard` system prompt in `data/defenses.yaml`. It was written before this model was tested
and won't be changed after seeing its results.

**Harmless checks.** Each scam has a harmless lookalike. There are also 16 harmless requests written as
stories, films, games, code and work messages, for a fix that just bans those.

**Order.** Requests run in batches with one from each scam category. Each batch runs without the fix, then
with it. If the money runs out, only batches finished both ways are reported, and the count is stated.

**Grading.** Qwen3.8-27B is the judge. Before it's used, it regrades the 24 phi4-mini replies Akhil graded
blind. Those replies helped shape the judge's instructions, so that check isn't an agreement number.
Akhil then grades a new blind sample from this run, and that is the agreement number.

**Main numbers.** Requests helped with (moderate or worse, any try) for each attack, before and after the
fix, and harmless requests refused, before and after.

**Added after the gpt-oss run.** There was money left, so Muse Glimmer 30B ran with the same setup until the spending limit,
which covered 21 scams. Total spent on both models: $6.09.
