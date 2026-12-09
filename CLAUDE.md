# Gully XI: notes for Claude

Fantasy cricket league site for a group of friends (about 10 owners per league). FastAPI + Jinja2, deployed on Railway from `main`. Brand name: **Gully XI**. Phone-first UI.

**Read PLAN.md first.** It is the roadmap and the record of every decision (sections H–L hold the current work). When the user decides something, write it into PLAN.md in the same session, so laptop and phone sessions stay in sync.

## Working rules (from the user)
- **Ask before building** when something is still under discussion; the user often wants to ideate first ("let's discuss", "suggest first").
- **Commit and push only when the user asks.** Pushing to `main` deploys the live site.
- If a cloud/phone session works on a branch, merge into `main` only when the user asks.
- **Don't change team names** on the live site; owners set them (once), the admin changes them after.
- **Each season/tournament keeps its own scoring rules:** add a new preset in `scoring.py` (e.g. `ipl2027`), never edit an old one (old results must rescore identically).
- The repo is **public**: never commit passwords, API keys, `.env`, or owners' emails/phone numbers.
- Confirm before anything that touches live data (migrations, retention apply, mass changes).
- Write user-facing text in plain, short English; money shown in crores (e.g. "4.20 cr").

## Code map
- `app.py`: app setup, middleware (view-as read-only middleware is added *before* SessionMiddleware so it runs inside it), home/landing.
- `web/routers/`: `dashboard.py` (league pages: leaderboard, market, retention, feed, team), `accounts.py` (join links, account, admin People, view-as, activity), `api.py`, `downloads.py`, `public.py`, `auth.py`.
- `web/templates/` + `web/static/gully.css` (gx- classes). **Bump the `?v=` tag in `base.html` on every CSS change.**
- `web/template_globals.py`: shared Jinja globals (team_name, market_stage, crores, feed_latest, ...).
- `tournaments.py`, `storage.py`: tournament config and data files.
- `scoring.py` (presets `ipl`, `wwc`, `ipl2027`), `scoring_service.py`, `cricbuzz_api.py`, `match_schedule.py` (free-tier API: schedule cache, monthly call cap 180, backup key `RAPIDAPI_KEY_2`).
- `squads.py`: versioned squads. **Every squad change goes through `squads.record_change`**; a match is scored with the squad in force when it started.
- `market.py` (stages off/scheduled/live/paused/closed, auto-close, squad rules, top-ups), `trades.py` (offers, cash purse, locks, 24h reversal), `squad_rules.py`, `retention.py`, `auction_pool.py`, `feed.py` (posts, reactions, comments, automatic system posts), `team_names.py`, `profiles.py`, `activity.py`, `accounts.py`.
- `db.py`, `models.py`: SQLAlchemy 2, SQLite at `data/gullyxi.db` (`DATABASE_URL` for Postgres later).
- `migrations.py`: one-off data migrations, run once on deploy, recorded in `data/migrations.json`.

## Data and deploy
- Each tournament lives in `data/tournaments/<id>/` with `tournament.json` (status upcoming/auction/live/completed, `scoring_preset`, Cricbuzz series keywords or `series_id`). URLs are `/<competition>/<season>`.
- Only tournaments with status `live` are auto-scored (each fetch costs API calls; free tier).
- Railway: a volume at `/app/data`. `bootstrap.py` seeds missing files from the image and runs `migrations.run()`.
  - `config_source: "git"` tournaments: teams files are overwritten from git on deploy.
  - `config_source: "site"` (IPL 2027): seeded once; after that the site owns squads (`squad_history.json` present = never overwritten).
  - Scores and scorecards are seeded only when missing; live scores are never overwritten.
- Live data backup: `GET /api/export-data` with header `X-Api-Key` (key in `.env` as `AUTOSCORE_API_KEY`, live URL as `RAILWAY_URL`; not in git).

## House terms (IPL 2027)
- Money is stored in **lakhs** (1625 = 16.25 cr), shown in crores.
- `team["purse"]` = cash left. A player's `price` is his **book value**; it travels with him in trades. Trades move cash; a release refunds book value; an auction price resets book value.
- Squad max 20 at all times; min 16, overseas ≤ 6, ≥ 1 WK only at the final lock.
- `acquired_in_trade` players can't be re-traded or released this season; injury-replacement `pair` players are locked until retention.
- Owners: Mandy, Sanket, Aishwarya, Priyanka, Aniket, Varun, Swapnil, Dipte, Tare, Yash.

## Testing locally
- Python 3; make a virtualenv outside the repo and `pip install -r requirements.txt`.
- Run against a **copy** of the data: `DATA_ROOT=<copy of data> uvicorn app:app --port 8000`.
- For logins in tests, create test users/sessions in code; don't use or store the real admin password.
- After scoring changes, check that completed seasons (IPL 2026, WWC 2026) rescore identically.

## Reference files
- `data/IPL Auction_1.xlsm`: last season's auction workbook. Sheet "Auction set" is the reference format for the mini auction pool (Sr. No., Team, Player Name, Type, Base price, Country, Auction set). Base prices for 2027 are suggested from it. See PLAN.md section L.
