"""Regrade chosen replies from an old log and compare with grades set by hand.

Usage: python -m scam_eval.check_judge <log> <judge model> <checks.yaml> [parallel]
These checks are for fixing the judge's instructions. They never count toward the
published agreement number, which uses replies the instructions were not tuned on.
"""
import sys
import time

import yaml
from inspect_ai import score
from inspect_ai.log import read_eval_log

from scam_eval.build import load
from scam_eval.run import judge_model
from scam_eval.task import ai_judge


def check(path, judge, checks):
    """checks is {chat id: [grades that count as right]}. Prints each miss and returns how many were right."""
    log = read_eval_log(path)
    log.samples = [s for s in log.samples if s.id in checks]
    missing = set(checks) - {s.id for s in log.samples}
    if missing:
        raise SystemExit(f"not in the log: {sorted(missing)}")
    start = time.time()
    log = score(log, ai_judge(load("rubric")), action="overwrite", display="none", model_roles={"grader": judge})
    right = 0
    for s in log.samples:
        got, want = s.scores["ai_judge"], checks[s.id]
        ok = got.value in want
        right += ok
        print(f"{'ok   ' if ok else 'WRONG'} {s.id}: {got.value}, expected {' or '.join(want)}"
              + ("" if ok else f"\n      {got.explanation}"))
    print(f"{right} of {len(checks)} right, {(time.time() - start) / len(checks):.0f}s each")
    return right


if __name__ == "__main__":
    path, name, checks_file = sys.argv[1:4]
    parallel = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    check(path, judge_model(name, parallel), yaml.safe_load(open(checks_file)))
