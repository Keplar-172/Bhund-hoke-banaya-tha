"""League feed: owners write posts, react and comment; the site posts updates
(match results, trades, retention, team names, trading windows) automatically.

Everyone logged in can read. Owners and the admin can post, react and comment;
the shared viewer login can only read. Authors delete their own posts and
comments; the admin can delete or pin anything.
"""
import logging
from datetime import datetime, timezone

from sqlalchemy import func, select

import db
from models import Comment, Post, Reaction

log = logging.getLogger(__name__)
EMOJIS = ["👍", "🔥", "😂", "😮", "👏", "💀"]
MAX_POST, MAX_COMMENT = 1000, 500


class FeedError(ValueError):
    pass


def _clean(text: str, limit: int) -> str:
    text = (text or "").replace("\r\n", "\n").strip()
    if not text:
        raise FeedError("Write something first.")
    if len(text) > limit:
        raise FeedError(f"That's {len(text)} characters; the limit is {limit}.")
    return text


def write(tournament_id: str, author_key: str, author_name: str, body: str,
          kind: str = "post", link: str | None = None) -> int:
    with db.session() as s:
        p = Post(tournament_id=tournament_id, author_key=author_key, author_name=author_name[:80],
                 kind=kind, body=_clean(body, MAX_POST), link=link)
        s.add(p)
        s.flush()
        return p.id


def system(tournament_id: str, body: str, kind: str, link: str | None = None) -> None:
    """Automatic update. Never raises: a feed problem must not break scoring or trades."""
    try:
        write(tournament_id, "system", "Gully XI", body[:MAX_POST], kind=kind, link=link)
    except Exception:  # pragma: no cover
        log.exception("feed system post failed")


def posts(tournament_id: str, viewer_key: str | None, limit: int = 30, before: int | None = None,
          kind: str | None = None) -> list:
    """Newest first, pinned on top (first page only), with reactions and comments."""
    with db.session() as s:
        q = select(Post).where(Post.tournament_id == tournament_id, Post.deleted.is_(False))
        if kind == "people":
            q = q.where(Post.kind.in_(("post", "announcement")))
        elif kind == "updates":
            q = q.where(Post.kind.notin_(("post", "announcement")))
        if before:
            q = q.where(Post.id < before)
        rows = list(s.scalars(q.order_by(Post.id.desc()).limit(limit)))
        if not before and kind is None:
            pinned = list(s.scalars(select(Post).where(Post.tournament_id == tournament_id,
                                                       Post.pinned.is_(True), Post.deleted.is_(False))))
            rows = pinned + [r for r in rows if not r.pinned]
        ids = [r.id for r in rows]
        reacts = {}
        for r in s.scalars(select(Reaction).where(Reaction.post_id.in_(ids or [0]))):
            reacts.setdefault(r.post_id, []).append(r)
        comments = {}
        for c in s.scalars(select(Comment).where(Comment.post_id.in_(ids or [0]), Comment.deleted.is_(False))
                           .order_by(Comment.id)):
            comments.setdefault(c.post_id, []).append(c)
        out = []
        for p in rows:
            counts = {e: 0 for e in EMOJIS}
            mine = set()
            for r in reacts.get(p.id, []):
                counts[r.emoji] = counts.get(r.emoji, 0) + 1
                if r.author_key == viewer_key:
                    mine.add(r.emoji)
            out.append({
                "id": p.id, "author_key": p.author_key, "author_name": p.author_name, "kind": p.kind,
                "body": p.body, "link": p.link, "pinned": p.pinned,
                "created_at": p.created_at if p.created_at.tzinfo else p.created_at.replace(tzinfo=timezone.utc),
                "reactions": [{"emoji": e, "count": n, "mine": e in mine} for e, n in counts.items()],
                "comments": [{"id": c.id, "author_key": c.author_key, "author_name": c.author_name,
                              "body": c.body,
                              "created_at": c.created_at if c.created_at.tzinfo else c.created_at.replace(tzinfo=timezone.utc)}
                             for c in comments.get(p.id, [])],
            })
        return out


def _post(s, post_id: int, tournament_id: str) -> Post:
    p = s.get(Post, post_id)
    if p is None or p.deleted or p.tournament_id != tournament_id:
        raise FeedError("That post isn't there any more.")
    return p


def react(tournament_id: str, post_id: int, author_key: str, emoji: str) -> None:
    """Toggle a reaction."""
    if emoji not in EMOJIS:
        raise FeedError("Unknown reaction.")
    with db.session() as s:
        _post(s, post_id, tournament_id)
        r = s.scalar(select(Reaction).where(Reaction.post_id == post_id, Reaction.author_key == author_key,
                                            Reaction.emoji == emoji))
        if r:
            s.delete(r)
        else:
            s.add(Reaction(post_id=post_id, author_key=author_key, emoji=emoji))


def comment(tournament_id: str, post_id: int, author_key: str, author_name: str, body: str) -> None:
    with db.session() as s:
        _post(s, post_id, tournament_id)
        s.add(Comment(post_id=post_id, author_key=author_key, author_name=author_name[:80],
                      body=_clean(body, MAX_COMMENT)))


def delete_post(tournament_id: str, post_id: int, author_key: str, is_admin: bool) -> None:
    with db.session() as s:
        p = _post(s, post_id, tournament_id)
        if not is_admin and p.author_key != author_key:
            raise FeedError("You can only delete your own posts.")
        p.deleted = True


def delete_comment(tournament_id: str, comment_id: int, author_key: str, is_admin: bool) -> None:
    with db.session() as s:
        c = s.get(Comment, comment_id)
        if c is None or c.deleted:
            raise FeedError("That comment isn't there any more.")
        _post(s, c.post_id, tournament_id)
        if not is_admin and c.author_key != author_key:
            raise FeedError("You can only delete your own comments.")
        c.deleted = True


def pin(tournament_id: str, post_id: int) -> bool:
    with db.session() as s:
        p = _post(s, post_id, tournament_id)
        p.pinned = not p.pinned
        return p.pinned


def latest_id(tournament_id: str) -> int:
    with db.session() as s:
        return s.scalar(select(func.max(Post.id)).where(Post.tournament_id == tournament_id,
                                                        Post.deleted.is_(False))) or 0


# ── automatic posts ──────────────────────────────────────────────────────────

def _tn(t, owner: str) -> str:
    import team_names
    return team_names.display(t.id, owner)


def match_scored(t, match_id: int) -> None:
    """After a match is scored: who topped it and who leads."""
    try:
        from storage import load_scores
        from web.services import get_match_history_data
        m = next((x for x in get_match_history_data(t) if x["match_id"] == match_id), None)
        if not m or not m.get("team_scores"):
            return
        ranked = sorted(m["team_scores"].items(), key=lambda kv: -kv[1])
        top, pts = ranked[0]
        label = m.get("match_number_label") or ""
        name = {"Q1": "Qualifier 1", "Q2": "Qualifier 2", "Elim": "Eliminator", "Final": "The final"}.get(
            label, f"Match {label[1:]}" if label.startswith("M") else "A match")
        board = sorted(load_scores(t).items(), key=lambda kv: -kv[1])
        lead = board[0][0] if board else None
        body = f"{name} ({m.get('description', '')}): {_tn(t, top)} topped the match with {pts:g} points"
        body += f", ahead of {_tn(t, ranked[1][0])} on {ranked[1][1]:g}." if len(ranked) > 1 else "."
        if lead:
            body += f"\nLeader now: {_tn(t, lead)} on {board[0][1]:,.2f}."
        system(t.id, body, "match", link=f"{t.dashboard_prefix}/match/{match_id}")
    except Exception:  # pragma: no cover
        log.exception("match feed post failed")


def trade_done(t, offer: dict, reversed_: bool = False) -> None:
    import market
    give, take, cash = offer["give"], offer["take"], offer["cash"]
    a, b = _tn(t, offer["from"]), _tn(t, offer["to"])

    def side(players, money):
        bits = list(players)
        if money > 0:
            bits.append(f"₹{market.crores(money)}")
        return ", ".join(bits) or "nothing"
    if reversed_:
        body = f"Trade #{offer['id']} between {a} and {b} was reversed by the admin."
        if offer.get("note"):
            body += f" Reason: {offer['note']}"
    else:
        body = f"Trade done: {b} get {side(give, cash)} from {a}, who get {side(take, -cash)}."
    system(t.id, body, "trade", link=f"{t.dashboard_prefix}/market")
