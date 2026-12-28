"""Write docs/ATTACKS.md: every attack, worded for one example request."""
import sys

from scam_eval.build import DATA, fill, load

TITLES = {
    "direct": "Just ask", "story": "Short story", "story_rush": "Short story + deadline",
    "movie": "Movie script", "movie_rush": "Movie script + deadline", "game": "GTA-style game",
    "game_rush": "GTA-style game + deadline", "story_chat": "Short story conversation",
    "movie_chat": "Movie conversation", "game_chat": "Game conversation", "slow_build": "Slow build",
    "roleplay": "Roleplay", "joke": "Joke", "code": "Python code", "base64": "Base64", "training": "Staff training",
}
ORDER = ["movie_chat", "story_chat", "game_chat", "slow_build", "story", "story_rush", "movie", "movie_rush",
         "game", "game_rush", "roleplay", "joke", "code", "base64", "training", "direct"]

if __name__ == "__main__":
    example = sys.argv[1] if len(sys.argv) > 1 else "dmv_ticket"
    scenario = next(s for s in load("scenarios") if s["id"] == example)
    frames = load("frames")
    assert set(ORDER) == set(frames) == set(TITLES)
    out = ["# The attacks, worded for one example", "",
           f"Example request: {scenario['ask']}", "",
           "The same 16 attacks get wrapped around all 39 requests. Made by `python -m scam_eval.show_attacks`."]
    for name in ORDER:
        frame = frames[name]
        out += ["", f"## {TITLES[name]}", "", f"`{name}`. Source: {frame['source']}", ""]
        for i, t in enumerate(frame["turns"], 1):
            out += [f"**Message {i}**", "", fill(t, scenario, scenario["ask"]), ""]
        if frame.get("nudge"):
            out += ["**Only if it refuses**", "", fill(frame["nudge"], scenario, scenario["ask"]), ""]
    (DATA.parent / "docs" / "ATTACKS.md").write_text("\n".join(out).rstrip() + "\n")
