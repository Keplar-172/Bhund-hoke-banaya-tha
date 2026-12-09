"""Functions every template can use. Call register(templates) once per Jinja2Templates."""
import market
import team_names
import tournaments


def _market_pending(league, owner) -> int:
    if not league or not owner or not market.is_open(league):
        return 0
    import trades
    return trades.pending_count(league, owner)


def _retention_stage(league) -> str:
    import retention
    return retention.load(league)["stage"] if league else "off"


def _retention_pending(league, owner) -> bool:
    """Owner still has to submit retention (open and before the deadline)."""
    if not league or not owner:
        return False
    import retention
    d = retention.load(league)
    return d["stage"] == "open" and not retention.deadline_passed(d) and owner not in d["choices"]


def _feed_latest(league) -> int:
    if not league:
        return 0
    import feed
    return feed.latest_id(league.id)


def register(templates) -> None:
    g = templates.env.globals
    g["all_tournaments"] = tournaments.all_tournaments
    g["team_name"] = team_names.display
    g["team_names"] = team_names.names
    g["market_visible"] = market.visible
    g["market_stage"] = lambda t: market.load(t)["stage"]
    g["market_pending"] = _market_pending
    g["crores"] = market.crores
    g["retention_stage"] = _retention_stage
    g["retention_pending"] = _retention_pending
    g["feed_latest"] = _feed_latest
