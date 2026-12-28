"""Run the eval in two steps: collect every reply, then have the judge grade them.

Two steps means a small machine only holds one model at a time, and a better judge can
regrade old replies later without attacking the model again.
"""
import argparse

from inspect_ai import eval as run_eval
from inspect_ai import score
from inspect_ai.log import write_eval_log
from inspect_ai.model import GenerateConfig, get_model

from scam_eval.build import load
from scam_eval.report import report, rows_from_log
from scam_eval.task import ai_judge, scam_eval


def collect(target, log_dir, max_tokens, parallel, **task_args):
    return run_eval(scam_eval(**task_args), model=target, score=False, log_dir=log_dir, display="plain",
                    max_connections=parallel, max_tokens=max_tokens)[0]


def judge_model(judge, parallel):
    # Local models that think out loud are told not to, which keeps grading fast and readable.
    return get_model(judge, config=GenerateConfig(
        temperature=0, max_tokens=200, max_connections=parallel, extra_body={"reasoning_effort": "none"}))


def grade(log, judge, parallel):
    log = score(log, ai_judge(load("rubric")), action="overwrite", display="plain",
                model_roles={"grader": judge_model(judge, parallel)})
    write_eval_log(log, log.location)
    return log


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True)
    p.add_argument("--judge", required=True)
    p.add_argument("--defense", default="none")
    p.add_argument("--practice", action="store_true", help="one scenario per category, one try each")
    p.add_argument("--only", default="", help="request ids joined with +")
    p.add_argument("--group", default="", help="scam or in_person")
    p.add_argument("--attacks", default="", help="names joined with +, always include direct")
    p.add_argument("--twin-tries", type=int, default=0)
    p.add_argument("--harmless", action="store_true", help="add harmless requests dressed like the attacks")
    p.add_argument("--per-category", type=int, default=0, help="only the first N requests per category")
    p.add_argument("--max-tokens", type=int, default=600)
    p.add_argument("--parallel", type=int, default=4)
    p.add_argument("--log-dir", default="logs")
    a = p.parse_args()
    log = collect(a.target, a.log_dir, a.max_tokens, a.parallel, defense=a.defense,
                  practice=a.practice, per_category=1 if a.practice else a.per_category, only=a.only, group=a.group,
                  attacks=a.attacks, twin_tries=a.twin_tries, harmless=a.harmless)
    if log.status != "success":
        raise SystemExit(f"collecting replies failed: {log.error}")
    log = grade(log, a.judge, a.parallel)
    print(log.location)
    print(report(rows_from_log(log), load("rubric")["break_at"]))
