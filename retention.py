"""Retention and release (IPL 2027 season plan).

Owners choose Retain or Release for every player before the deadline; they can
change their mind until then. Not submitting means the whole squad is released.
Players acquired in a trade this season must be retained.
Injury-replacement pairs (the replacement in the squad, the injured original
in p["pair"]) have four options:
    both         keep both; the original joins at the same book value, which is
                 taken from the purse again
    original     keep the original instead of the replacement (same book value)
    replacement  keep the replacement
    release      release the slot; its book value is refunded once
A released player refunds his book value to the purse and goes to the auction pool.

State: data/tournaments/<id>/retention.json
    {"stage": "off|open|applied", "deadline": "<UTC ISO>",
     "choices": {owner: {"release": [...], "pairs": {replacement: option},
                         "submitted_at": ..., "by": ...}},
     "applied_at": ..., "results": {...}}
"""
import copy
import json
import os
from datetime import datetime, timezone

import squads
from storage import load_teams

PAIR_OPTIONS = {
    "both": "Keep both (book value paid again)",
    "original": "Keep the original only",
    "replacement": "Keep the replacement only",
    "release": "Release both (refund once)",
}


class RetentionError(ValueError):
    pass


def _path(t) -> str:
    return os.path.join(t.data_dir, "retention.json")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(t) -> dict:
    try:
        with open(_path(t)) as f:
            d = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        d = {}
    d.setdefault("stage", "off")
    d.setdefault("deadline", "")
    d.setdefault("choices", {})
    return d


def save(t, d: dict) -> None:
    tmp = _path(t) + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, indent=1)
    os.replace(tmp, _path(t))


def deadline_passed(d: dict) -> bool:
    return bool(d.get("deadline")) and _now_iso() >= d["deadline"]


def can_edit(t) -> tuple[bool, str]:
    d = load(t)
    if d["stage"] == "applied":
        return False, "Retention has been applied; the results are below."
    if d["stage"] != "open":
        return False, "Retention isn't open yet."
    if deadline_passed(d):
        return False, "The retention deadline has passed. Your last saved choices count."
    return True, ""


def forced(p: dict) -> str | None:
    """Why this player must be retained, or None."""
    if p.get("acquired_in_trade"):
        return "Acquired in a trade this season, so he must be retained."
    return None


def plan(team: dict, choice: dict | None) -> dict:
    """What would happen to one team: kept/released players, refund, extra cost,
    new purse and squad. choice None = not submitted (everything released)."""
    import trades
    release = set((choice or {}).get("release", []))
    pairs = (choice or {}).get("pairs", {})
    kept, released, added = [], [], []
    refund = extra = 0
    for p in team.get("players", []):
        price = p.get("price", 0) or 0
        must = forced(p)
        if p.get("pair"):
            opt = pairs.get(p["name"], "release") if choice is not None else "release"
            if must:
                opt = "replacement" if opt == "release" else opt
            orig = {**p["pair"], "price": price, "cricbuzz_id": p["pair"].get("cricbuzz_id", "")}
            base = {k: v for k, v in p.items() if k != "pair"}
            if opt == "both":
                kept.append(base); kept.append(orig); added.append(orig["name"]); extra += price
            elif opt == "original":
                kept.append(orig)
                released.append({**base, "note": f"replaced by original {orig['name']}"})
            elif opt == "replacement":
                kept.append(base)
                released.append({**orig, "note": "original not retained", "no_refund": True})
            else:
                released.append(base); released.append({**orig, "no_refund": True})
                refund += price
            continue
        if choice is None and not must:
            released.append(p); refund += price
        elif p["name"] in release and not must:
            released.append(p); refund += price
        else:
            kept.append(p)
    purse_before = trades.purse(team)
    purse_after = None if purse_before is None else purse_before + refund - extra
    return {"kept": kept, "released": released, "added": added, "refund": refund,
            "extra": extra, "purse_before": purse_before, "purse_after": purse_after}


def submit(t, owner: str, release: list, pairs: dict, by: str) -> dict:
    ok, reason = can_edit(t)
    if not ok:
        raise RetentionError(reason)
    team = load_teams(t).get("teams", {}).get(owner)
    if team is None:
        raise RetentionError("No such team.")
    names = {p["name"] for p in team["players"]}
    release = [n for n in release if n in names]
    pairs = {k: v for k, v in pairs.items() if k in names and v in PAIR_OPTIONS}
    choice = {"release": release, "pairs": pairs}
    result = plan(team, choice)
    import squad_rules
    max_squad = squad_rules.rules_for(t).get("max_squad")
    if max_squad and len(result["kept"]) > max_squad:
        raise RetentionError(f"You'd keep {len(result['kept'])} players; the maximum squad is {max_squad}.")
    if result["purse_after"] is not None and result["purse_after"] < 0:
        raise RetentionError("Keeping both players of a pair would take your purse below zero.")
    d = load(t)
    d["choices"][owner] = {**choice, "submitted_at": _now_iso(), "by": by}
    save(t, d)
    return result


def summary(t) -> list:
    """Admin view: one row per team."""
    d = load(t)
    rows = []
    for owner, team in load_teams(t).get("teams", {}).items():
        ch = d["choices"].get(owner)
        res = plan(team, ch)
        rows.append({"owner": owner, "submitted": ch is not None,
                     "submitted_at": (ch or {}).get("submitted_at"),
                     "kept": len(res["kept"]), "released": len([r for r in res["released"] if not r.get("no_refund")]),
                     "refund": res["refund"], "extra": res["extra"], "purse_after": res["purse_after"]})
    return rows


def apply(t) -> dict:
    """Admin, after the deadline: apply every team's choices (or full release).
    Returns {owner: plan}. Released players go to the auction pool."""
    d = load(t)
    if d["stage"] == "applied":
        raise RetentionError("Retention was already applied.")
    import trades
    teams = copy.deepcopy(load_teams(t).get("teams", {}))
    pool_add, results = [], {}
    for owner, team in teams.items():
        res = plan(team, d["choices"].get(owner))
        team["players"] = res["kept"]
        if team.get("purse") is not None:
            team["purse"] = res["purse_after"]
        trades.fix_captains(team, owner)
        for p in res["released"]:   # every released player goes to the auction pool
            pool_add.append({"name": p["name"], "role": p.get("role"), "country": p.get("country"),
                             "book_value": p.get("price", 0), "from_owner": owner,
                             "cricbuzz_id": p.get("cricbuzz_id", ""), "source": "released"})
        results[owner] = {"kept": [p["name"] for p in res["kept"]],
                          "released": [p["name"] for p in res["released"]],
                          "added": res["added"], "refund": res["refund"], "extra": res["extra"],
                          "purse_after": res["purse_after"],
                          "submitted": d["choices"].get(owner) is not None}
    squads.record_change(t, teams, "Retention and release applied")
    import auction_pool
    auction_pool.add(t, pool_add)
    d["stage"], d["applied_at"], d["results"] = "applied", _now_iso(), results
    save(t, d)
    import feed
    import market
    import team_names
    released = sum(len(r["released"]) for r in results.values())
    lines = [f"Retention is done: {released} players go to the mini auction pool."]
    for owner, r in results.items():
        lines.append(f"{team_names.display(t.id, owner)}: kept {len(r['kept'])}, released "
                     f"{len(r['released'])}, refund ₹{market.crores(r['refund'])}")
    feed.system(t.id, "\n".join(lines), "retention", link=f"{t.dashboard_prefix}/retention")
    return results
