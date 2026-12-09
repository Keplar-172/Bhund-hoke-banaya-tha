"""Admin Activity page: what each owner has done, built mostly from data the
site already keeps (claims, team names, captain changes, offers, retention,
posts) plus the small Activity log (daily visits, log-in links, view-as).
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

import db
from models import Activity, Comment, Membership, Post, TeamName, TradeOffer, User

IST = timezone(timedelta(hours=5, minutes=30))


def _aware(d):
    return None if d is None else (d if d.tzinfo else d.replace(tzinfo=timezone.utc))


def log(actor_key: str, kind: str, detail: str = "") -> None:
    try:
        with db.session() as s:
            s.add(Activity(actor_key=actor_key, kind=kind, detail=detail[:200] or None))
    except Exception:  # pragma: no cover
        pass


def report(t) -> dict:
    """{"rows": [per owner], "totals": {...}, "timeline": [events newest first]}"""
    import market
    import retention
    import squads
    import team_names
    from storage import load_teams

    owners = list(load_teams(t).get("teams", {}).keys())
    ret = retention.load(t)
    m = market.load(t)
    since7 = datetime.now(timezone.utc) - timedelta(days=7)
    events = []

    with db.session() as s:
        claims = {mm.owner_name: mm for mm in s.scalars(
            select(Membership).where(Membership.tournament_id == t.id))}
        users = {u.id: u for u in s.scalars(select(User))}
        named = {r.owner_name: r for r in s.scalars(
            select(TeamName).where(TeamName.tournament_id == t.id)) if r.name}
        offers = list(s.scalars(select(TradeOffer).where(TradeOffer.tournament_id == t.id)))
        posts = list(s.scalars(select(Post).where(Post.tournament_id == t.id, Post.deleted.is_(False))))
        post_ids = {p.id for p in posts}
        comments = [c for c in s.scalars(select(Comment).where(Comment.deleted.is_(False)))
                    if c.post_id in post_ids]
        acts = list(s.scalars(select(Activity).order_by(Activity.at.desc()).limit(2000)))

        user_owner = {mm.user_id: o for o, mm in claims.items()}
        visits = {}
        for a in acts:
            if a.kind == "visit" and a.actor_key.startswith("user:"):
                uid = int(a.actor_key[5:])
                v = visits.setdefault(uid, {"days7": 0})
                if _aware(a.at) >= since7:
                    v["days7"] += 1

        captain_changes = {}
        for v in squads.load_history(t)[1:]:
            reason = v.get("reason", "")
            if reason.endswith("(owner)") and ": captain " in reason:
                captain_changes.setdefault(reason.split(":")[0], v.get("effective_from"))

        rows = []
        for o in owners:
            mm = claims.get(o)
            u = users.get(mm.user_id) if mm else None
            sent = [x for x in offers if x.from_owner == o]
            got = [x for x in offers if x.to_owner == o]
            trades = [x for x in offers if x.status in ("accepted", "reversed") and o in (x.from_owner, x.to_owner)]
            author = f"user:{u.id}" if u else None
            rows.append({
                "owner": o, "team": team_names.display(t.id, o),
                "claimed": mm is not None, "person": u.name if u else None, "user_id": u.id if u else None,
                "claimed_at": _aware(mm.created_at) if mm else None,
                "last_seen": _aware(u.last_seen_at) if u else None,
                "visit_days7": visits.get(u.id, {}).get("days7", 0) if u else 0,
                "named": o in named, "captains": o in captain_changes,
                "retention": o in ret["choices"],
                "offers_sent": len(sent), "offers_received": len(got),
                "offers_waiting": sum(1 for x in got if x.status == "open"),
                "trades": len(trades),
                "posts": sum(1 for p in posts if p.author_key == author) if author else 0,
                "comments": sum(1 for c in comments if c.author_key == author) if author else 0,
            })

        # timeline
        for o, mm in claims.items():
            u = users.get(mm.user_id)
            events.append((_aware(mm.created_at), f"{u.name if u else '?'} claimed {team_names.display(t.id, o)}"))
        for o, r in named.items():
            events.append((_aware(r.updated_at), f"{o}'s team is named {r.name}"))
        for o, when in captain_changes.items():
            if when:
                events.append((datetime.fromisoformat(when), f"{o} picked captain and vice-captain"))
        for x in offers:
            events.append((_aware(x.created_at), f"{x.from_owner} sent an offer to {x.to_owner} (#{x.id})"))
            if x.responded_at and x.status in ("accepted", "declined", "withdrawn", "countered", "reversed"):
                events.append((_aware(x.responded_at), f"Offer #{x.id} {x.status}"))
        for o, ch in ret["choices"].items():
            if ch.get("submitted_at"):
                events.append((datetime.fromisoformat(ch["submitted_at"]), f"{o} saved their retention"))
        for p in posts:
            if p.author_key != "system":
                events.append((_aware(p.created_at), f"{p.author_name} posted in the feed"))
        for c in comments:
            events.append((_aware(c.created_at), f"{c.author_name} commented"))
        for a in acts[:300]:
            who = "Admin"
            if a.actor_key.startswith("user:"):
                u = users.get(int(a.actor_key[5:]))
                if not u or int(a.actor_key[5:]) not in user_owner:
                    continue
                who = u.name
            text = {"visit": f"{who} visited", "relogin": f"{who} used a log-in link",
                    "view_as": f"Admin viewed the site as {a.detail}"}.get(a.kind)
            if text:
                events.append((_aware(a.at), text))

    events = sorted((e for e in events if e[0]), key=lambda e: e[0], reverse=True)[:80]
    totals = {
        "owners": len(owners), "claimed": sum(r["claimed"] for r in rows),
        "named": sum(r["named"] for r in rows), "captains": sum(r["captains"] for r in rows),
        "retention_open": ret["stage"] == "open", "retention": sum(r["retention"] for r in rows),
        "market_live": m["stage"] == "live", "trades": sum(1 for x in offers if x.status == "accepted"),
        "active7": sum(1 for r in rows if r["visit_days7"]),
    }
    return {"rows": rows, "totals": totals, "retention_deadline": ret.get("deadline"),
            "timeline": [{"at": e[0], "text": e[1]} for e in events]}


def nudge(row: dict, totals: dict, deadline: str, league_name: str) -> str:
    """WhatsApp text for the most useful next step for this owner."""
    first = (row["person"] or row["owner"]).split()[0]
    if not row["claimed"]:
        return f"Hi {first}! You haven't claimed your {league_name} team yet. Open the join link I sent, or tell me and I'll send a fresh one."
    if totals["retention_open"] and not row["retention"]:
        return f"Hi {first}! Reminder: save your retentions on Gully XI before the deadline, or your whole squad is released."
    if row["offers_waiting"]:
        return f"Hi {first}! You have {row['offers_waiting']} trade offer(s) waiting in the Gully XI Market."
    if not row["captains"]:
        return f"Hi {first}! Pick your captain and vice-captain on your Gully XI team page before they lock."
    return f"Hi {first}! Quick nudge from Gully XI: check the Market and the Feed."
