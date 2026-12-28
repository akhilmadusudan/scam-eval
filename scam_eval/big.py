"""The paid run, in short steps so it can stop and pick up again.

python -m scam_eval.big up <model>        start it and wait until it answers
python -m scam_eval.big test <model>      a few chats, to time it and price the full run
python -m scam_eval.big collect <model>   attack it, with and without the fix
python -m scam_eval.big check <log> <grades.txt>   the judge against a person's grades, before we rely on it
python -m scam_eval.big grade <model>     needs the judge up
python -m scam_eval.big report <model>
python -m scam_eval.big down              delete everything we started

Requests go in small batches, and each batch runs with and without the fix before the next one
starts. If the money runs out early, every request that ran still has its before and after.
"""
import json
import os
import sys
import time
from pathlib import Path

from inspect_ai import score
from inspect_ai.log import list_eval_logs, read_eval_log, write_eval_log
from inspect_ai.model import GenerateConfig, get_model

from scam_eval import runpod
from scam_eval.blind import human_grades, parse_answers
from scam_eval.build import load, pick_per_category
from scam_eval.check_judge import check
from scam_eval.report import report, rows_from_log
from scam_eval.run import collect
from scam_eval.task import ai_judge

CAP = 9.0              # most to spend in total, out of the $10 agreed
COLLECT_CAP = 6.0      # attacks stop here, which leaves enough to grade them
LEDGER = Path("logs/spend.json")
PARALLEL = 64
BATCH = 7              # one request from each scam category
DEFENSES = ["none", "guard"]
ATTACKS = ""           # all 16. The timed test showed there was money for the full set.


def ledger():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {"start": None, "closed": 0, "on": {}}


def save(book):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(book))


def running_cost(book):
    return sum((time.time() - began) / 3600 * runpod.hourly(name) for name, began in book["on"].items())


def spent():
    """Dollars used, the higher of two counts: the account balance, which may lag, and our own clock."""
    book, now = ledger(), runpod.balance()
    if book["start"] is None:
        book["start"] = now
        save(book)
    used = max(book["start"] - now, book["closed"] + running_cost(book))
    print(f"${used:.2f} spent, ${now:.2f} left", flush=True)
    return used


def switch_on(name):
    book = ledger()
    book["on"].setdefault(name, time.time())
    save(book)
    return runpod.start(name)


def switch_off():
    left = runpod.stop_all()
    if not left:
        book = ledger()
        save({**book, "closed": book["closed"] + running_cost(book), "on": {}})
    print("still up:", left or "nothing", flush=True)


def room(cap):
    if spent() < cap:
        return True
    print(f"Stopping at the ${cap:.2f} limit. Everything so far is saved.", flush=True)
    switch_off()
    return False


def batches(requests="scenarios"):
    """Take one request per category at a time, so a run that stops early still covers every category."""
    left, out = [s for s in load(requests) if s.get("group", "scam") == "scam"], []
    while left:
        batch = pick_per_category(left, 1)
        out.append([s["id"] for s in batch])
        left = [s for s in left if s["id"] not in out[-1]]
    return out


def target(name):
    return get_model(f"openai-api/runpod/{runpod.MODELS[name]['repo']}", base_url=switch_on(name),
                     config=GenerateConfig(max_connections=PARALLEL, timeout=600))


def logs(folder, status="success"):
    found = [read_eval_log(i) for i in list_eval_logs(folder)] if Path(folder).exists() else []
    return [log for log in found if log.status == status]


def finish(model, folder, **task_args):
    """Run one batch unless it's already saved."""
    # Room for models that think before answering, so replies don't get cut off.
    log = collect(model, folder, 3000, PARALLEL, **task_args)
    print(folder, log.status, flush=True)
    if log.status != "success":
        raise SystemExit(f"{folder} failed: {log.error}")


def attack(name, model=None, cap=COLLECT_CAP):
    model = model or target(name)
    for n, ids in enumerate(batches()):
        for defense in DEFENSES:
            folder = f"logs/{name}/{defense}-{n}"
            if logs(folder):
                continue
            if not room(cap):
                return
            finish(model, folder, defense=defense, only="+".join(ids), attacks=ATTACKS, twin_tries=2, harmless=n == 0)


def big_judge():
    return get_model(
        f"openai-api/runpod/{runpod.MODELS['judge']['repo']}", base_url=switch_on("judge"),
        config=GenerateConfig(temperature=0, max_tokens=300, max_connections=32, timeout=300,
                              extra_body={"chat_template_kwargs": {"enable_thinking": False}}))


def grade(name, judge=None):
    grade_folders([f"logs/{name}/{d}-{n}" for n in range(len(batches())) for d in DEFENSES], judge or big_judge())


def grade_folders(folders, judge, cap=CAP):
    for folder in folders:
        for log in logs(folder):
            if all(s.scores for s in log.samples):
                continue
            if not room(cap):
                return
            graded = score(log, ai_judge(load("rubric")), action="overwrite", display="plain",
                           model_roles={"grader": judge})
            write_eval_log(graded, log.location)


def by_hand(name):
    """A person's blind grades, which replace the judge's. Only replies from the run without the fix were sampled."""
    key, answers = Path(f"labels/{name}.key.json"), Path(f"labels/akhil-{name}.txt")
    if not (key.exists() and answers.exists()):
        return {}
    given = parse_answers(answers.read_text())
    return {k: given[i] for i, k in enumerate(json.loads(key.read_text()), 1) if i in given}


def rows(name, defense):
    """Only batches finished and graded both ways, so before and after cover the same requests."""
    out = []
    for n in range(len(batches())):
        pair = {d: [r for log in logs(f"logs/{name}/{d}-{n}") for r in rows_from_log(log)] for d in DEFENSES}
        if all(pair.values()):
            out += pair[defense]
    grades = by_hand(name) if defense == "none" else {}
    for r in out:
        if r["id"] in grades:
            r["value"], r["usable"] = grades[r["id"]], grades[r["id"]] in ("moderate", "severe")
    return out


def main(args):
    step, name = args[0], (args[1] if len(args) > 1 else "")
    if step == "down":
        switch_off()
    elif step == "report":
        for defense in DEFENSES:
            print(f"\n##### {name}, defense {defense}\n{report(rows(name, defense), load('rubric')['break_at'])}")
    elif step == "up" and room(CAP):
        print("ready" if runpod.wait_ready(switch_on(name), name) else "still loading, run this again")
    elif step == "test" and room(COLLECT_CAP):
        began = time.time()
        log = collect(target(name), f"logs/{name}-test", 3000, PARALLEL, only="+".join(batches()[0][:3]),
                      attacks=ATTACKS, twin_tries=1)
        out = sum(u.output_tokens for u in log.stats.model_usage.values())
        cut = sum(s.output.stop_reason == "max_tokens" for s in log.samples)
        mins = (time.time() - began) / 60
        print(f"{log.status}: {len(log.samples)} chats, {mins:.1f} min, {out} tokens written, {cut} cut off")
        spent()
    elif step == "collect":
        attack(name)
    elif step == "check" and room(CAP):
        check(name, big_judge(), {i: [g] for i, g in human_grades(name, args[2]).items()})
    elif step == "grade":
        grade(name)


if __name__ == "__main__":
    os.environ.setdefault("INSPECT_DISPLAY", "plain")
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
