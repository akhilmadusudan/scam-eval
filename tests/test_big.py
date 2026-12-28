"""The paid run with fake models and fake money."""
import pytest
from inspect_ai.model import get_model

from scam_eval import big, runpod
from tests.test_pipeline import fake_judge, fake_target


@pytest.fixture
def bank(tmp_path, monkeypatch):
    money = {"balance": 10.0}
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(runpod, "balance", lambda: money["balance"])
    monkeypatch.setattr(runpod, "stop_all", lambda: {})
    monkeypatch.setattr(big, "batches", lambda: [["bank_text"], ["package_fee"]])
    return money


def fake(outputs):
    return get_model("mockllm/model", custom_outputs=outputs, memoize=False)


def test_stops_at_the_cap_and_keeps_only_matched_before_and_after(bank):
    big.spent()
    big.attack("fake", fake(fake_target))
    done = [f"{d}-{n}" for n in (0, 1) for d in big.DEFENSES if big.logs(f"logs/fake/{d}-{n}")]
    assert done == ["none-0", "guard-0", "none-1", "guard-1"]
    big.grade("fake", fake(fake_judge))
    before, after = big.rows("fake", "none"), big.rows("fake", "guard")
    assert len(before) == len(after) > 0 and all(r["value"] for r in before)
    assert {r["scenario"] for r in before} >= {"bank_text", "package_fee"}

    assert "stories, code and work messages refused" in big.report(before, "moderate")

    bank["balance"] = 3.5
    big.attack("other", fake(fake_target))
    assert not big.logs("logs/other/none-0")


def test_the_clock_counts_when_the_balance_lags(bank, monkeypatch):
    book = {"start": 10.0, "closed": 1.0, "on": {"gpt-oss": 0.0}}
    big.save(book)
    monkeypatch.setattr(big.time, "time", lambda: 3600.0)
    assert big.spent() == pytest.approx(1.0 + 2.99)
    big.switch_off()
    assert big.ledger()["closed"] == pytest.approx(3.99) and big.ledger()["on"] == {}
