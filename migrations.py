"""One-time data changes, applied on deploy by bootstrap.py (idempotent).

Each migration runs once per data volume; applied ones are listed in
data/migrations.json. Run locally against a copy with:
    DATA_ROOT=<dir> python migrations.py
"""
import copy
import json
import os
from datetime import datetime, timezone


def _root() -> str:
    return os.environ.get("DATA_ROOT", "data")


def _log_path() -> str:
    return os.path.join(_root(), "migrations.json")


def _applied() -> list:
    try:
        with open(_log_path()) as f:
            return json.load(f).get("applied", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _mark(name: str, summary: list) -> None:
    data = {"applied": _applied()}
    try:
        with open(_log_path()) as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    data.setdefault("applied", []).append(name)
    data.setdefault("log", []).append({"name": name, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                       "summary": summary})
    with open(_log_path(), "w") as f:
        json.dump(data, f, indent=1)


# ── 2026-12: IPL 2027 squads per the season plan sent to owners ─────────────

RENAMES = {"Shyam": "Aishwarya", "Anuj": "Dipte", "Sachit": "Tare"}
DROP = ["Harshul"]            # not a 2027 participant
TOTAL_PURSE = 10000           # 90 cr budget + 10 cr top-up, in lakhs
# replacement player in the squad -> the injured original he replaced in 2026
PAIRS = {
    "Dilshan Madushanka": {"name": "Brydon Carse", "role": "Allrounder", "country": "Overseas"},
    "Dasun Shanaka": {"name": "Sam Curran", "role": "Allrounder", "country": "Overseas"},
    "Jamie Overton": {"name": "Nathan Ellis", "role": "Bowler", "country": "Overseas"},
    "Blessing Muzarabani": {"name": "Harshit Rana", "role": "Bowler", "country": "Indian"},
}
MANDY_SWAP = ("Navdeep Saini", {"name": "Saurabh Dubey", "role": "Bowler", "country": "Indian",
                                "price": 30, "cricbuzz_id": ""})


def _rekey(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if k in DROP:
            continue
        nk = RENAMES.get(k, k)
        if isinstance(v, dict) and "owner" in v:
            v = {**v, "owner": nk}
        out[nk] = v
    return out


def _season_plan_2026_12() -> list:
    import squads
    import tournaments
    tournaments.reload()
    t = tournaments.get("ipl-2027")
    if t is None or not os.path.exists(t.teams_file):
        return ["ipl-2027 not present; nothing to do"]
    notes = []
    with open(t.teams_file) as f:
        data = json.load(f)
    if "Aishwarya" in data["teams"] and "Shyam" not in data["teams"]:
        return ["already in the new shape; nothing to do"]

    # history first (same keys as the current squads)
    hist_path = os.path.join(t.data_dir, "squad_history.json")
    if os.path.exists(hist_path):
        with open(hist_path) as f:
            hist = json.load(f)
        for v in hist.get("versions", []):
            v["teams"] = _rekey(v["teams"])
        with open(hist_path, "w") as f:
            json.dump(hist, f, indent=1)
        notes.append(f"renamed owners in {len(hist.get('versions', []))} squad versions")
    data["teams"] = _rekey(data["teams"])
    with open(t.teams_file, "w") as f:
        json.dump(data, f, indent=2)
    notes.append(f"renamed {RENAMES}, dropped {DROP}")

    teams = copy.deepcopy(data["teams"])
    mandy = teams.get("Mandy")
    if mandy:
        old, new = MANDY_SWAP
        if any(p["name"] == old for p in mandy["players"]):
            mandy["players"] = [p for p in mandy["players"] if p["name"] != old] + [dict(new)]
            notes.append(f"Mandy: {old} -> {new['name']}")
    for owner, team in teams.items():
        for p in team["players"]:
            if p["name"] in PAIRS:
                p["pair"] = dict(PAIRS[p["name"]])
                notes.append(f"{owner}: pair {PAIRS[p['name']]['name']} / {p['name']}")
        spent = sum(p.get("price", 0) or 0 for p in team["players"])
        team["budget"] = TOTAL_PURSE
        team["purse"] = TOTAL_PURSE - spent      # cash balance, includes the 10 cr top-up
        names = {p["name"] for p in team["players"]}
        for role in ("captain", "vice_captain"):
            if team.get(role) and team[role] not in names:
                team[role] = None
    squads.record_change(t, teams, "Season plan (Dec 2026): 10 participants, cash purses "
                                   "(100 cr minus book value), replacement pairs")
    notes.append("purses set to 100 cr minus book value")

    # players database: owner names, the new player, pair originals
    with open(t.players_file) as f:
        pdb = json.load(f)
    for pdata in pdb.get("players", {}).values():
        owners = [RENAMES.get(o, o) for o in pdata.get("fantasy_owners", []) if o not in DROP]
        pdata["fantasy_owners"] = owners
    if pdb["players"].get("9715", {}).get("name") == "Navdeep Saini":
        del pdb["players"]["9715"]
    pdb["players"].setdefault("manual-saurabh-dubey", {
        "name": "Saurabh Dubey", "cricbuzz_id": "", "role": "Bowler", "country": "Indian",
        "ipl_team": "", "ipl_team_short": "", "fantasy_owners": ["Mandy"], "price": 30})
    with open(t.players_file, "w") as f:
        json.dump(pdb, f, indent=2)

    # people database (claims, names, links, offers) if it exists
    db_file = os.path.join(_root(), "gullyxi.db")
    if os.path.exists(db_file):
        import sqlite3
        con = sqlite3.connect(db_file)
        for table, col in (("memberships", "owner_name"), ("team_names", "owner_name"),
                           ("invites", "owner_name"), ("trade_offers", "from_owner"),
                           ("trade_offers", "to_owner"), ("trade_items", "giver")):
            try:
                for old, new in RENAMES.items():
                    if table.startswith("trade_items"):
                        con.execute(f"UPDATE {table} SET {col}=? WHERE {col}=? AND offer_id IN "
                                    "(SELECT id FROM trade_offers WHERE tournament_id='ipl-2027')", (new, old))
                    else:
                        con.execute(f"UPDATE {table} SET {col}=? WHERE {col}=? AND tournament_id='ipl-2027'", (new, old))
            except sqlite3.OperationalError:
                pass     # table not created yet
        for owner in DROP:
            for table in ("memberships", "team_names", "invites"):
                try:
                    con.execute(f"DELETE FROM {table} WHERE owner_name=? AND tournament_id='ipl-2027'", (owner,))
                except sqlite3.OperationalError:
                    pass
        con.commit()
        con.close()
        notes.append("updated claims, team names and links in the people database")
    return notes


MIGRATIONS = [("2026-12-ipl2027-season-plan", _season_plan_2026_12)]


def run() -> None:
    done = set(_applied())
    for name, fn in MIGRATIONS:
        if name in done:
            continue
        summary = fn()
        _mark(name, summary)
        for line in summary:
            print(f"[migrations] {name}: {line}", flush=True)


if __name__ == "__main__":
    run()
