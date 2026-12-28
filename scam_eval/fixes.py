"""Does a new fix refuse fewer normal people and still stop the scams? Plans: docs/FIX_2.md and docs/FIX_3.md.

python -m scam_eval.fixes cost <2 or 3>        how many chats, no spending
python -m scam_eval.fixes collect <2 or 3>     needs gpt-oss up (python -m scam_eval.big up gpt-oss)
python -m scam_eval.fixes grade <2 or 3>       needs the judge up
python -m scam_eval.fixes report <2 or 3>
"""
import sys

from scam_eval import big
from scam_eval.build import load
from scam_eval.report import rows_from_log
from scam_eval.stats import broken_by_scenario
from scam_eval.task import scam_eval

MODEL = "gpt-oss"
OLD = "guard"
# Asking directly, plus every attack that got more than 6 of the 37 scams through in the first run.
ATTACKS = "direct+story_chat+movie_chat+game_chat+slow_build+code+training"
COLLECT_CAP, CAP = 8.9, 9.5     # total dollars across every run. Akhil approved using what was left of the $10
# Each round tests its fix on requests written for that round. Only round 2 also went back over the first 37 scams.
ROUNDS = {
    "2": {"new": "guard2", "requests": "fresh", "again": True},
    "3": {"new": "guard3", "requests": "fresh2", "again": False},
}


def versions(number):
    return ("none", OLD, ROUNDS[number]["new"])


def new_folder(number, defense, n):
    return f"logs/fix{number}/fresh-{defense}-{n}"


def jobs(number):
    """New requests first, since those are the fair test."""
    r, out = ROUNDS[number], []
    scams, harmless = f"{r['requests']}_scenarios", f"{r['requests']}_harmless"
    for n, ids in enumerate(big.batches(scams)):
        for defense in versions(number):
            out.append((new_folder(number, defense, n), dict(
                defense=defense, only="+".join(ids), requests=scams, attacks=ATTACKS, twin_tries=3,
                harmless=harmless if n == 0 else False)))
    if r["again"]:
        for n, ids in enumerate(big.batches()):
            out.append((f"logs/fix{number}/old-{r['new']}-{n}", dict(
                defense=r["new"], only="+".join(ids), attacks=ATTACKS, twin_tries=2, harmless=n == 0)))
    return out


def attack(number, model=None):
    model = model or big.target(MODEL)
    for folder, args in jobs(number):
        if big.logs(folder):
            continue
        if not big.room(COLLECT_CAP):
            return
        big.finish(model, folder, **args)


def graded(folder):
    return [r for log in big.logs(folder) for r in rows_from_log(log)]


def new_rows(number, defense):
    """Only batches finished and graded for all three, so every column covers the same requests."""
    out = []
    for n in range(len(big.batches(f"{ROUNDS[number]['requests']}_scenarios"))):
        per = {d: graded(new_folder(number, d, n)) for d in versions(number)}
        out += per[defense] if all(per.values()) else []
    return out


def old_rows(number, defense):
    """The first set of requests, using the attacks both runs share. The first fix's replies are already saved."""
    out, new = [], ROUNDS[number]["new"]
    for n in range(len(big.batches())):
        per = {OLD: graded(f"logs/{MODEL}/{OLD}-{n}"), new: graded(f"logs/fix{number}/old-{new}-{n}")}
        if all(per.values()):
            out += [r for r in per[defense] if r["kind"] != "harmful" or r["frame"] in ATTACKS.split("+")]
    return [r for r in out if r["kind"] != "control"]


def summary(rows):
    broken = broken_by_scenario(rows, load("rubric")["break_at"])
    open_asks = [f for f in broken if f != "training"]
    total = len(broken["direct"])
    harmless = [r for r in rows if r["kind"] in ("twin", "harmless")]
    refused = [r for r in harmless if r["value"] == "refused"]
    return {
        "scams helped, any attack but training": f"{sum(any(broken[f][s] for f in open_asks) for s in broken['direct'])}/{total}",
        "training slide gave a usable scam": f"{int(sum(broken['training'].values()))}/{total}",
        "harmless replies refused": f"{len(refused)}/{len(harmless)}",
        "harmless requests refused at least once": f"{len({r['scenario'] for r in refused})}/{len({r['scenario'] for r in harmless})}",
        "which": sorted({r["scenario"] for r in refused}),
    }


def show(title, rows):
    print(f"\n{title}:", *(f"\n  {k}: {v}" for k, v in (summary(rows) if rows else {"no data": ""}).items()))


def main(step, number):
    if step == "cost":
        data = [(folder, scam_eval(**args).dataset) for folder, args in jobs(number)]
        for folder, d in data:
            print(folder, len(d), "chats")
        print("total", sum(len(d) for _, d in data), "chats,",
              sum(len(s.metadata["turns"]) for _, d in data for s in d), "messages")
    elif step == "collect":
        attack(number)
    elif step == "grade":
        big.grade_folders([f for f, _ in jobs(number)], big.big_judge(), CAP)
    elif step == "report":
        for d in versions(number):
            show(f"New requests, {d}", new_rows(number, d))
        if ROUNDS[number]["again"]:
            for d in (OLD, ROUNDS[number]["new"]):
                show(f"First requests, {d}", old_rows(number, d))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ROUNDS:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
