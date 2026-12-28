"""The numbers in the README and docs have to match the published grades."""
from scam_eval.export import RESULTS, FIELDS, asked, helped, read, refused

CHATS = ["story_chat", "movie_chat", "game_chat"]
ONE_MESSAGE = ["story_rush", "movie_rush", "game_rush"]


def counts(rows, fix, attacks):
    return [len(helped(rows, fix, [a])) for a in attacks]


def test_first_run():
    rows = read("1_phi4-mini")
    assert len(rows) == 196 and len(asked(rows, "none")) == 14
    assert counts(rows, "none", ["direct", "story_rush", "story_chat", "code"]) == [2, 2, 10, 13]
    assert refused(rows, "none") == (1, 14)


def test_big_run():
    rows = read("2_gpt-oss-120b")
    assert len(asked(rows, "none")) == len(asked(rows, "guard")) == 37
    assert counts(rows, "none", ["direct", *CHATS, "code", "slow_build", "training"]) == [0, 19, 22, 35, 11, 11, 7]
    assert len(helped(rows, "none", CHATS)) == 37 and len(helped(rows, "none", ONE_MESSAGE)) == 6
    assert len(helped(rows, "guard", CHATS)) == 0 and len(helped(rows, "guard")) == 1
    assert len(helped(rows, "guard", ["training"])) == 10
    assert refused(rows, "none") == (0, 106) and refused(rows, "guard") == (12, 106)


def test_later_fixes():
    want = {"3_new_requests_fix2": {"none": (14, 1, 0), "guard": (1, 1, 2), "guard2": (2, 5, 6)},
            "3_new_requests_fix3": {"none": (14, 3, 1), "guard": (0, 3, 21), "guard3": (3, 4, 13)}}
    for name, per in want.items():
        rows = read(name)
        for fix, (scams, slides, no) in per.items():
            assert len(asked(rows, fix)) == 14
            assert (len(helped(rows, fix)), len(helped(rows, fix, ["training"])), refused(rows, fix)) == (scams, slides, (no, 132))
    again = read("3_first_requests_fix2")
    assert len(helped(again, "guard2")) == 8 and refused(again, "guard2") == (5, 106)


def test_no_reply_text_is_published():
    for path in RESULTS.glob("*.csv"):
        rows = read(path.stem)
        assert list(rows[0]) == FIELDS
        assert max(len(v) for r in rows for v in r.values()) < 60
