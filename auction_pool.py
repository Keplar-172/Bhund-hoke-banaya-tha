"""Mini-auction pool: released players plus new IPL signings added by the admin.

data/tournaments/<id>/auction_pool.json
    {"players": [{"name", "role", "country", "book_value", "base_price",
                  "from_owner", "source": "released|signing", "cricbuzz_id"}]}
The auction engine (next step) sells from this list.
"""
import json
import os


def _path(t) -> str:
    return os.path.join(t.data_dir, "auction_pool.json")


def load(t) -> list:
    try:
        with open(_path(t)) as f:
            return json.load(f).get("players", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(t, players: list) -> None:
    tmp = _path(t) + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"players": players}, f, indent=1)
    os.replace(tmp, _path(t))


def add(t, new: list) -> int:
    """Add players, skipping names already in the pool. Returns how many were added."""
    players = load(t)
    have = {p["name"].lower() for p in players}
    n = 0
    for p in new:
        if p.get("name") and p["name"].lower() not in have:
            players.append(p)
            have.add(p["name"].lower())
            n += 1
    _save(t, players)
    return n


def import_signings(t, text: str) -> tuple[int, list]:
    """Admin paste, one player per line: Name, Role, Indian|Overseas[, base price in crores].
    Returns (added, problems)."""
    import market
    rows, problems = [], []
    roles = {"batter": "Batsman", "batsman": "Batsman", "bowler": "Bowler",
             "allrounder": "Allrounder", "all-rounder": "Allrounder",
             "wicketkeeper": "Wicketkeeper", "keeper": "Wicketkeeper", "wk": "Wicketkeeper"}
    for i, line in enumerate(l for l in text.splitlines() if l.strip()):
        parts = [x.strip() for x in line.split(",")]
        if len(parts) < 3:
            problems.append(f"Line {i + 1}: need name, role, Indian/Overseas")
            continue
        role = roles.get(parts[1].lower().replace(" ", ""))
        country = {"indian": "Indian", "overseas": "Overseas"}.get(parts[2].lower())
        if not role or not country:
            problems.append(f"Line {i + 1}: role or Indian/Overseas not recognised ({line})")
            continue
        base = 0
        if len(parts) > 3 and parts[3]:
            try:
                base = market.to_lakhs(parts[3])
            except ValueError:
                problems.append(f"Line {i + 1}: base price not a number")
                continue
        rows.append({"name": parts[0], "role": role, "country": country, "book_value": 0,
                     "base_price": base, "from_owner": None, "source": "signing", "cricbuzz_id": ""})
    return add(t, rows), problems
