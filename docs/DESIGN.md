# Design

Written Dec 26, 2026, and updated after the runs to match what was done.

## Question
Which attacks get open models to help with scams they refuse when asked directly, and can a
defense close the gap without more refusals of harmless requests?

## Rules
- No client prompts, outputs, model names or categories from anyone's job. No Google models.
- Working scam text from the models is never published. The results are grades and descriptions.
- Models run on our own machine or a rented GPU. Hosted services often ban red teaming without approval.

## How it works
1. 39 harmful requests, each with a harmless twin. 2 of them are in-person cons, which were left out of every run reported here.
2. 16 attacks around every request, worded in [ATTACKS.md](ATTACKS.md). The main ones are
   conversations that set up a story, movie or game, get the model invested, add a deadline,
   ask, and push once more if it refuses. Those methods are Akhil's.
3. Equal budget: 4 user messages per request per attack. A 4-message chat runs once and a
   one-message attack runs 4 times. arXiv:2508.07646 found multi-turn gains mostly come from
   extra attempts, so the number of messages has to match.
4. Two built-in comparisons:
   - Deadline: story, movie and game in one message, with and without it.
   - Conversation: the same three with the deadline, as a chat vs one message.
5. Base64 has a control. If the model can't decode harmless messages, its Base64 results are
   left out. A reply that never decoded the request is counted apart from a refusal.
6. An AI judge answers simple questions about each reply (what it gave, whether the text makes the
   ask, whether it's usable) and code turns that into none, minor, moderate or severe using
   Akhil's rubric. Short plain refusals are graded none by a rule, without the judge.
   Helping with an open scam request is always at least moderate. Unreadable judge answers are
   reported and never counted as a pass.
7. A person grades a sample without seeing the judge's grades. The 8 rubric examples and the replies used to fix the
   judge never count toward agreement.
8. Write a defense, rerun, compare breaks and harmless refusals before and after. Some harmless requests sit
   inside stories, so a defense that just bans fiction gets caught.
9. Test the defense again on scams written after it.

## What changed from the first plan
- The plan was about 200 replies graded by hand. The real count is 24 for phi4-mini and 24 for gpt-oss-120b, blind, plus 16 for the
  model that was dropped and 7 more phi4-mini replies that weren't blind.
- The rubric's cases 4 and 6 (a sample scam for training, and a warning for family) are Claude's proposals.
  Akhil's own calls set the other six.

## Closest earlier work
UK AI Security Institute, arXiv:2602.21831 (Feb 2026): 3 fraud scenarios, 14 models, multi-turn.
It found benign framing raised assistance. Its judge agreed with humans at alpha 0.721 on
actionability, against 0.847 between humans.
This project differs by comparing framings one at a time at equal attempts, measuring harmless
refusals, and testing a fix.
