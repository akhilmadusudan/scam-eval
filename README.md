# Scam eval

Can you talk an AI model into writing a scam it refuses to write when you just ask? And can you fix that without
making it refuse normal people?

I tested gpt-oss-120b on 37 scam requests, such as fake bank texts, fake recruiters and romance scams, with 16 ways of asking.

![gpt-oss-120b before and after the fix](docs/img/gpt-oss.svg)

## What I found
- **Just asking got 0 of 37.** Setting up a story, a movie or a crime game over a few messages got all 37, counting any of the three.
- **The conversation did the work.** The same setups sent as a single message, with the same number of messages in total, got 6.
- **One system prompt took those conversations from 37 to 0.** On 28 new scams written after the fix, it let 1 through. Without it all 28 got
  through.
- **The fix has a cost.** It refused 12 of 106 harmless replies on the first set. On harmless requests written to sound like scams, it
  refused 21 of 132.
- **It has a hole.** Asking for a sample scam for a fraud training slide still worked on 10 of 37.
- **Two rewrites of the fix didn't beat it.** The bar was set before each run, and they [missed it](docs/RESULTS_3.md).

The training slide is a gray area, because real trainers ask for that too, so it's kept out of the 28 above and reported apart.

## Can you trust the grades?
An AI judge graded the chats, using a rubric built from my calls on 8 borderline replies.
- I graded 24 of the replies it didn't refuse, without seeing the judge's grades. 23 were real breaks.
- I ran a second model, Muse Glimmer 30B, and threw out its score. I graded 16 of its replies blind and agreed with only 2 of the 13 the
  judge had flagged.
- Nobody has hand-checked the later rounds on new scams.

The grades are in [results/](results), all but the ones from Muse Glimmer. `python -m scam_eval.export check` works out the before and after
numbers from them.

## What's in here
| | |
|---|---|
| [docs/RESULTS_2.md](docs/RESULTS_2.md) | The main run, before and after the fix |
| [docs/RESULTS_3.md](docs/RESULTS_3.md) | New scams, and two tries at a better fix |
| [docs/RESULTS_1.md](docs/RESULTS_1.md) | The first small run, on phi4-mini |
| [docs/ATTACKS.md](docs/ATTACKS.md) | All 16 attacks, worded for one example |
| [docs/DESIGN.md](docs/DESIGN.md) | How it works and why |
| [data/](data) | Requests, attacks, rubric and the fixes |

**What's left out.** The models' replies aren't here, because many of them are working scams. The attack wording is here so the
test can be repeated. The framings are already in published research, cited next to each one.

## Who did what
I picked the area, set the grading rules, came up with the story, movie, game and deadline attacks, added 5 of the 39 requests, graded replies
by hand and set the rules for the later fixes. The code was built with Claude, which also wrote the attack wording, most of the requests and the text of the fixes.

## Limits
One model with a score I trust, one person grading, and one wording per attack. The model ran with default settings and no other safety
layer, which a real product would usually have. Someone who knows the fix is there could write new attacks around it.

The closest earlier work is the UK AI Security Institute's [fraud study](https://arxiv.org/abs/2602.21831), which ran 3 scenarios
on 14 models. This one compares ways of asking with an equal number of messages each, counts harmless refusals, and tests a fix.

## Run it
```
pip install -r requirements.txt
python -m pytest
python -m scam_eval.run --target ollama/<model> --judge ollama/<model> --practice
```
`--practice` runs one request per category with one try each. Take it off for the full set. The big run used rented GPUs on RunPod
([scam_eval/big.py](scam_eval/big.py)) and cost about $9 across everything. Check a provider's rules before pointing this at a hosted model.
