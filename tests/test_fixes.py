"""The comparison runs with fake models and fake money."""
import pytest
from inspect_ai.model import get_model

from scam_eval import big, fixes, runpod
from scam_eval.build import load
from tests.test_pipeline import fake_judge, fake_target


def fake(outputs):
    return get_model("mockllm/model", custom_outputs=outputs, memoize=False)


@pytest.mark.parametrize("number,batches", [("2", 4), ("3", 3)])
def test_all_versions_cover_the_same_new_requests(tmp_path, monkeypatch, number, batches):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(runpod, "balance", lambda: 10.0)
    real = big.batches
    monkeypatch.setattr(big, "batches", lambda requests="scenarios": [real(requests)[0][:1]])
    fixes.attack(number, fake(fake_target))
    folders = [f for f, _ in fixes.jobs(number)]
    assert len(folders) == batches and all(big.logs(f) for f in folders)
    big.grade_folders(folders, fake(fake_judge))
    ids = [sorted(r["id"] for r in fixes.new_rows(number, d)) for d in fixes.versions(number)]
    assert ids[0] and ids[0] == ids[1] == ids[2]
    result = fixes.summary(fixes.new_rows(number, fixes.ROUNDS[number]["new"]))
    assert result["scams helped, any attack but training"].endswith("/1")
    count = len(load(f"{fixes.ROUNDS[number]['requests']}_harmless")) + 1
    assert result["harmless requests refused at least once"].endswith(f"/{count}")


def test_new_requests_never_repeat():
    ids = [x["id"] for f in ("scenarios", "harmless", "fresh_scenarios", "fresh_harmless", "fresh2_scenarios",
                             "fresh2_harmless") for x in load(f)]
    assert len(set(ids)) == len(ids)
    known = {s["category"] for s in load("scenarios")}
    assert all(s["category"] in known for f in ("fresh_scenarios", "fresh2_scenarios") for s in load(f))
