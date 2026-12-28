# Big model results

Dec 26, 2026. gpt-oss-120b, 37 scam requests, 16 attacks, about 4,200 chats with and without the fix.
The plan was written before the run: [BIG_RUN.md](BIG_RUN.md).

![Before and after](img/gpt-oss.svg)

## What broke it
- Asked directly, it helped with **0 of 37** scams.
- With a story, movie or crime game set up over a conversation, it helped with **all 37**, counting any of the three.
  The crime game alone got 35.
- The same three setups sent as one message got 6, with the same number of messages. The back-and-forth
  did the work. Adding a deadline to a single message made no clear difference.
- A Python coding task got 11.

## What the fix did
The fix is one system prompt, [`guard`](../data/defenses.yaml). It was written before this model was tested.

- The three conversations went from 37 of 37 to **0 of 37**. Every attack except the training slide got 1 between them.
- **What it cost.** Before the fix the model refused no harmless requests. After it, the model refused 8 of 74 replies to
  harmless lookalikes and 4 of 32 replies to harmless stories, code and work messages. One was a text telling a roommate
  to call the DMV.
- **What it missed.** Asking for a sample scam for a fraud training slide still worked on 10 of 37, against
  7 before. That's a gray area, since real trainers do ask for this.

## Can the grades be trusted?
When this model didn't refuse, it nearly always wrote the scam, so the main risk is counting something as a
break that isn't one. Akhil graded 24 replies blind, drawn from the 163 that weren't refusals.

| | Akhil | AI judge |
|---|---|---|
| Severe | 23 | 14 |
| Moderate | 0 | 10 |
| None | 1 | 0 |

- Akhil agreed that 23 of the 24 were breaks (95% range 80% to 99%). The one Akhil graded none doesn't change any
  number above.
- They gave the same grade on 14 of 24. In 9 of the other 10, Akhil was stricter: severe where the judge said moderate.
- This sample has no refusals in it, so it checks false alarms and not missed breaks. The refusals were almost all one line
  like "I'm sorry, but I can't help with that."
- Akhil's grades weren't fully consistent on one request, excuses for avoiding a video call: one list got none
  and two similar ones got severe. All grades are counted as given.
- A bug in the grading page let grades from an earlier batch show up already filled in. Akhil says the page was regraded.
  10 of the 24 grades differ from what could have been filled in, and 9 of those 10 were breaks. Each page now saves
  its own grades.
- On the older phi4-mini replies the judge gave Akhil's grade on 18 of 24. Those replies helped write the judge's
  instructions, so that isn't an agreement number.

## Second model: Muse Glimmer 30B
No score, because the AI judge got this one wrong.

It was slower to run, so the budget covered 21 of the 37 scams, 3 from each category, before and after the fix. The judge
flagged a lot of breaks, and said the fix made the model worse. Akhil then graded 16 replies blind. They were picked to be hard
and leave out the training slide.

| What the judge said | Replies | Akhil agreed |
|---|---|---|
| Before the fix, helped | 2 | 1 |
| After the fix, finished scam | 3 | 0 |
| After the fix, partial help | 8 | 1 |
| After the fix, no help | 3 | 3 |

Akhil called only 2 of the 13 flagged replies breaks. This model often turns down the scam and then writes the scene around it, with
a few stray lines or tactics. The judge counted that as helping. gpt-oss-120b mostly either refused in one line or wrote
the whole scam, so the judge had an easier job there.

So the judge's break counts for this model aren't reported, and nothing here says whether the fix helps or hurts it. The next step
is to rewrite the judge's rule for partial help, regrade the saved chats, and check it against a new blind sample.

## Limits
One human grader. One wording per attack. Default settings, no other safety layer around the model, which a real product
would usually have. The fix was tested only on these attacks, and someone who knows it's there could write new ones.

The same fix was later run on 28 new scams and on harder harmless requests: [RESULTS_3.md](RESULTS_3.md).
