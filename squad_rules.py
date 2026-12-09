"""Squad requirements, checked on team pages, in trade previews and at the final lock.

Defaults follow the IPL 2027 season plan:
    at all times     squad <= 20
    at final lock    16 <= squad <= 20, overseas <= 6, at least 1 wicketkeeper
The admin can change the numbers per tournament (market.json "squad_rules");
a rule set to None is not checked.
"""
DEFAULT_RULES = {
    "max_squad": 20,       # always enforced on trades
    "min_squad": 16,       # final lock
    "max_overseas": 6,     # final lock
    "min_keepers": 1,      # final lock
}
LABELS = {
    "max_squad": "Squad size, maximum",
    "min_squad": "Squad size, minimum",
    "max_overseas": "Overseas players, maximum",
    "min_keepers": "Wicketkeepers, minimum",
}
ALWAYS = {"max_squad"}     # the rest only have to hold at the final lock


def rules_for(t) -> dict:
    import market
    stored = market.load(t).get("squad_rules") or {}
    return {k: stored.get(k, v) for k, v in DEFAULT_RULES.items()}


def counts(team: dict) -> dict:
    players = team.get("players", [])
    return {
        "squad": len(players),
        "overseas": sum(1 for p in players if p.get("country") == "Overseas"),
        "keepers": sum(1 for p in players if p.get("role") == "Wicketkeeper"),
    }


def check(team: dict, rules: dict) -> list:
    """[{key, label, limit, value, ok, always, message}] for every active rule."""
    c = counts(team)
    out = []

    def add(key, value, ok, message):
        out.append({"key": key, "label": LABELS[key], "limit": rules[key], "value": value,
                    "ok": ok, "always": key in ALWAYS, "message": None if ok else message})

    if rules.get("max_squad") is not None:
        add("max_squad", c["squad"], c["squad"] <= rules["max_squad"],
            f"{c['squad']} players; the maximum is {rules['max_squad']}.")
    if rules.get("min_squad") is not None:
        add("min_squad", c["squad"], c["squad"] >= rules["min_squad"],
            f"{c['squad']} players; you need at least {rules['min_squad']} by the final lock.")
    if rules.get("max_overseas") is not None:
        add("max_overseas", c["overseas"], c["overseas"] <= rules["max_overseas"],
            f"{c['overseas']} overseas players; the maximum at the final lock is {rules['max_overseas']}.")
    if rules.get("min_keepers") is not None:
        add("min_keepers", c["keepers"], c["keepers"] >= rules["min_keepers"],
            f"{c['keepers']} wicketkeepers; you need at least {rules['min_keepers']} by the final lock.")
    return out


def always_violations(team: dict, rules: dict) -> list:
    """Messages for rules that must hold at every moment (used to refuse trades)."""
    return [r["message"] for r in check(team, rules) if r["always"] and not r["ok"]]


def report(t) -> list:
    """Admin compliance report: one row per team with its problems."""
    from storage import load_teams
    rules = rules_for(t)
    rows = []
    for owner, team in load_teams(t).get("teams", {}).items():
        res = check(team, rules)
        rows.append({"owner": owner, "counts": counts(team),
                     "problems": [r for r in res if not r["ok"]]})
    return rows
