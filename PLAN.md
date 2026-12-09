# Change Plan

Status: **Draft v2** (23 Nov 2026). Goal: everything built and tested by **31 Dec 2026**, ready for IPL 2027.
Effort: S = under 30 min, M = about 1–2 h, L = half a day or more, XL = 2 days or more.

---

## A. User-requested changes

| # | Change | Section |
|---|--------|---------|
| A1 | Cut the data cost (RapidAPI is about ₹1000 a month) | E |
| A2 | Live player auction: each owner bids from their own phone, on the same Railway app | F, G |

---

## H. Accounts, leagues, social (agreed 24 Nov)
Full proposal: user accounts separate from teams; tournament vs league split (more leagues at no API cost); emails collected with consent (DPDP Act); league-private social feed built from match data plus WhatsApp share cards; Railway is fine for this.
Decisions: SQLite on the volume for now (DATABASE_URL switches to Postgres later); email log-in links later; no custom domain yet (emails are collected but not sent until there is one; adding a domain later takes about 30 minutes and needs no code change); second IPL league timing not decided.
- **H1. Owner accounts + join links:** ✅ Built 24 Nov. /admin/people (create, copy or WhatsApp a link; log-in link for a new phone; release; CSV export), /join/<token>, /account (edit, download, delete), /privacy. Database at data/gullyxi.db, included in /api/export-data.
- H2. My team pages. H3. Tournament/league split. H4. Feed + share cards. H5. Email sending (needs a domain).

## I. Trading window and market (agreed 24 Nov)
Decisions: trades go through instantly, and the admin can reverse within 24 hours. Money is in lakhs and shown in crores. Player prices count against purses, and the admin tops up purses for 2027 (amount to be decided). Trading is between owners only for now; retention and a free pool come later. No limits apart from purses staying at zero or above.
- **I1. Squad history:** ✅ built (squads.py). A match is scored with the squads in force when it started, so a rescore never moves earlier points. Deploys don't overwrite squads once they've been changed on the site.
- **I2. Market stages:** ✅ built. Off, scheduled, live, paused or closed, per tournament (market.json); owners see nothing while it's off.
- **I3. Trading window:** ✅ built. Offers, counter-offers, accept, decline and withdraw; purse checks; auto-cancel of clashing offers; inbox badge and banner; WhatsApp nudge; trade log; admin reverse; captain/vice-captain fallback; no trades during matches; purse top-up.
- Next: create the IPL 2027 tournament (2026 squads carried over), let owners pick their own C/VC, retention/free pool once decided, then the live auction (F).

## J. IPL 2027 season (rules from the documents sent to owners on 9 Dec: IPL-2027-Season-Plan-Detailed.pdf, IPL_2026_Fantasy_Auction_Roster_Updated.pdf)
Participants (10): Mandy, Sanket, Aishwarya (was "Shyam"), Priyanka, Aniket, Varun, Swapnil, Dipte (was "Anuj"), Tare (was "Sachit"), Yash. Harshul dropped. Entry fee 4.5k; prizes 20k / 12k / 7.5k / last 0.5k.
Dates: prep until 5 Dec; trading window 1 from 6 Dec to **25 Jan** 23:59:59 IST (extended, decided 10 Dec; was 16 Jan); retention deadline 17 Jan 23:59:59 (not submitting releases the whole squad). Trading continues after retention: apply retention promptly on 18 Jan (pause the market for that minute); trades after the deadline are fine because traded-in players are forced-retained and stale offers fail safely; mini auction in Feb; trading window 2 until about a week before the IPL; captains lock a week before the first match.
Money: purse = cash = 100 cr minus book value (10 cr top-up included); it changes only with trade cash, releases (+book value), auction buys and top-ups. A player's book value travels with him in trades; an auction price resets it.
Trades: at least 1 player each time (no cash-only trades), no limit on the number of trades, 24h fair-play reversal (if the admin is a party, three neutral owners decide), max squad 20 at all times, overseas ≤ 6 only at the final lock (decided 9 Dec). Players acquired in a trade stay with the new team for the season (no re-trade, no release). Replacement pairs can't be traded until retention.
Replacement pairs: Aishwarya Carse/Madushanka; Priyanka Curran/Shanaka; Aniket Ellis/Overton; Dipte Harshit Rana/Muzarabani. Options: both (book value paid again), original, replacement, or release (refund once).
Squad at the final lock: 16–20 players, overseas ≤ 6, at least 1 WK. Missing the minimum: the 3 cheapest players are re-auctioned. A maximum breached by an admin error: the lowest-book-value players are released.
Scoring: preset "ipl2027" (milestones 25/50/75/100/125/150 = +10/15/20/25/30/50; strike rate from 6 balls with a >250 tier; +3 per over started; dot +1; economy table ≤5 +20 … >11 −5). Manual: hat-trick +25, Mankad +20, orange/purple cap +100.
Injuries: before the season, pick an unsold player or the official replacement (first come, first served; the injured player's book value is refunded). After the start, official replacements only, at the same book value with no purse change.

- J1 Data migration (migrations.py): renames, Harshul, Mandy Saini→Saurabh Dubey, pairs, cash purses. ✅ Built 9 Dec; it runs on deploy.
- J2 Trade rules: cash purse, locks, max 20, auto-close at a set time, offers expire when a window closes. ✅ Built 9 Dec.
- J3 Squad-requirements checker (team page, trade preview, admin squad check). ✅ Built 9 Dec.
- J4 Retention and release (deadline, default full release, forced retains, pair options, apply → pool). ✅ Built 9 Dec.
- J5 Feed: posts, reactions, comments; automatic posts for matches, trades, retention, team names and windows. ✅ Built 9 Dec.
- J6 Mini auction: run offline/in person, with an admin console and an owner live view. See section L (draft, under discussion). Next.
- J7 Injury-replacement admin tool; orange/purple cap and manual bonus adjustments. Later.
- J8 To confirm: Saurabh Dubey's IPL team and Cricbuzz ID; Cricbuzz IDs for Carse, Curran, Ellis and Harshit Rana.

## K. Match awards (agreed 10 Dec)
Goal: give owners a reason to open the site after (and before) every match. Awards are computed from data we already have at scoring time (team points, player points, who played, captains, table positions), so they cost no API calls. They work for any tournament (WPL, IPL).

**Automatic awards after every match:**
- Core: 👑 Gully King (top score), 🦆 Sitting Duck (0 or less), 📣 Cheerleader (no player played), 🥄 Wooden Spoon (lowest, when not 0), 📸 Photo Finish (top two within 5 points, both get it), 🚀 Rocket (biggest climb in the table), 🪂 Free Fall (biggest drop), 🆕 New Leader (took first place).
- Captain: 🧢 Captain Fantastic (best-scoring captain), 🤦 Wrong Captain (captain ≤ 0 while another of their players scored 50+).
- Players: 💪 One-Man Army (one player > half the team's points), 🤝 Team Effort (most players with 25+), 🦆🦆 Duck Magnet (most ducks).
- Streaks: 🎩 Hat-trick (won 3 in a row), 🧊 Ice Cold (bottom 3 three matches running), 📈 Mr Consistent (top 3 five matches running).
- Trades: 😬 Buyer's Remorse (a traded-in player scored 0), 💸 Sold Too Soon (a traded-away player scored 75+ for his new team).
- Selection: 5–6 awards per match; Gully King always; rare ones (Cheerleader, Wrong Captain, streaks) always make the cut; at most 2 per owner. Thresholds and the list are admin-editable, so the group can add inside-joke awards.

**Awards people give:**
- Winner's pick: the Gully King gives one owner a fun badge (🤡 Clown of the Match, 🐐 Bakra, 🧂 Salt Shaker, 🫡 Respect, 🍵 Chai Break, or "Other": type their own title, length-limited, admin can delete) plus an optional one-line roast, until the next match starts. Posted to the Feed.
- Predict the King: before each match, owners guess the top team; correct picks earn 🔮 Oracle points, with a season prediction table. Picks lock at match start.
- Banter King (weekly, automatic): the Feed post with the most reactions that week.
- Season vote at the end: Best Trade, Worst Trade, Best Roast, Most Dramatic Owner, into the trophy cabinet.

**Where they show:**
- Feed: one "Match N awards" card post per match (reasons included, e.g. "Klaasen 0 as captain, Pooran 80 on the bench"), with reactions, comments and a WhatsApp share button.
- Feed side panel on desktop (Last match awards, Trophy race, Predict the King); a swipe strip at the top of the Feed on phones.
- Leaderboard: last match's badges as small emoji next to team names.
- Team page and profile: trophy cabinet with counts (👑 ×6, 🦆 ×3).
- Match details page: awards row at the top.
- Later: an image share card for WhatsApp.

**Build steps:**
- K1 Awards engine (awards.py): compute and store per match (DB table) when a match is scored; recompute on rescore without duplicates; backfill IPL 2026 / WWC 2026 for testing. M/L
- K2 Feed awards card + post hook (alongside feed.match_scored). M
- K3 Feed side panel / phone strip, leaderboard badges, trophy cabinet, match page row. M
- K4 Winner's pick (deadline = next match start, feed post). M
- K5 Predict the King + Oracle table. M
- K6 Banter King (weekly) and season vote. S/M
- K7 Admin: edit award list, names, thresholds, on/off per tournament. S/M

Decided 10 Dec: tone is fine (Wooden Spoon, Clown OK). Winner's pick offers the fixed badges plus an "Other" option to type their own badge title. Build after the mini auction (J6), ready for the IPL.

## L. Mini auction: offline, admin-run (discussion 10 Dec, draft)
Bidding happens in person or on a call. The site is the scoreboard and the record; **only the admin closes a player (SOLD/UNSOLD)**. Agreed 10 Dec: all 13 suggestions below are in.

**Who enters bids (decided 10 Dec):** owners tap a Bid button on their phone, *and* the admin can enter a bid for any team (for spoken bids or someone whose internet drops). This saves the admin typing every bid.
- The Bid button always says the next amount ("Bid 2.60 cr" = current + increment). The server accepts the first bid at that amount; a late tap gets "Already bid by Mandy". You can't outbid yourself. Max-bid guard blocks bids a team can't afford.
- Admin "Going once / twice" gives a short final countdown (e.g. 5 s); any bid cancels it. The admin presses SOLD only after it. The timer never sells on its own.
- House rule (to announce before the auction): **the auctioneer's screen is final.** If your bid isn't on screen, say it out loud before SOLD; the admin enters it. After SOLD, no appeals. Every bid is logged with time and who entered it (owner or admin), so disputes are settled from the log.
- Admin can remove a wrongly entered bid before SOLD.

**Admin console** (desktop):
1. A player pops up: next in set order (random within a set, as in the Excel), or one the admin picks. Shows role, country, IPL team, base price, set, last season's points, book value if released.
2. Timer starts when the player is shown; play / pause / reset; resets on each bid; length is an admin setting.
3. Bid increments are an admin setting: tiered by current price (IPL-style default: +5L up to 1 cr, +10L 1–2 cr, +20L 2–3 cr, +25L above 3 cr), editable any time.
4. SOLD (price + team) or UNSOLD. The player joins the team at once (squads.record_change, book value = auction price, purse reduced).
5. Checks at SOLD: purse enough, squad ≤ 20, max-bid guard (keep enough to fill the minimum squad at the lowest base price). Overseas ≤ 6 and WK are warnings only (final lock).
6. Undo last sale / edit a sale. Pause the auction / break.
7. Unsold players go back to the pool and come up again at the end (unsold round).
8. State saved after every action; a refresh or restart loses nothing.
9. Auction date/time is an admin setting (shown to owners as a countdown; the market stage "auction" goes live from it).

**Owner live view** (phone first, plus a TV/screen-share mode):
10. Current player card, current bid and leading team, timer, Bid button (if enabled).
11. All teams: purse, squad size, overseas count, slots left, max possible bid.
12. Their own purse and squad, with what they still need (e.g. "need 1 WK", "4 slots left").
13. Remaining pool (filter by set/role), sold/unsold lists, bid history and previous sales. Live updates (Server-Sent Events, polling fallback).

**Before / after:** retention applied first (J4); pool imported from the Excel format (`data/IPL Auction_1.xlsm`, sheet "Auction set": Team, Player Name, Type, Base price, Country, Auction set); a practice mode that can be reset. After: Feed post per sale and an auction summary; Excel export; then trading window 2.

**Reference Excel (last season, to be updated):** 10 sets in order: Marquee 1 (5), Marquee 2 (10), WK set 1 (≥100L), Player set 1 (200L), set 2 (150L), set 3 (125/100L), WK set 2 (<100L), set 4 (75L), set 5 (50L), set 6 (40/30L); 249 players. Unsold round kept the same base price.

**RTM (right to match), decided 10 Dec: keep it.** If a player an owner released at retention (J4) is bought by someone else, the old owner can pay the same final price and take him back, using an RTM card.
- Number of RTM cards per team: admin setting (0, 1 or 2). 0 = RTM switched off: no RTM prompt, nothing RTM shown to owners.
- Flow: admin presses SOLD → if the player has a previous owner with a card left, the site shows "RTM? Mandy can match 5.00 cr" to the admin and to that owner (owner taps Use RTM / Pass, or the admin enters the answer). Then the sale completes to the right team. Purse and max-bid checks apply to the RTM team too.
- Optional IPL-2025 "final raise" (winner raises once, old owner matches or passes): admin setting, default off.
- RTM is a new rule: announce it to owners before retention closes (17 Jan), since it affects what they release.

**Decided 10 Dec:**
- Owners can bid from their phones; the admin can also enter bids; only the admin closes (SOLD/UNSOLD).
- Timer length and "going" countdown: admin settings, changeable during the auction (default 15 s and 5 s).
- Unsold players come back at the end at a **lower base price**: admin setting (default 50% of base, rounded down to the bid step, not below the lowest base price, 30L), editable before the unsold round.

**Player pool builder (decided 10 Dec):** an admin feature on the site, with Excel download/upload for bulk edits. The final pool is known only after retention closes (17 Jan).
- Sources: (a) released players, added automatically when retention is applied (J4, auction_pool.json); (b) unowned IPL 2027 players: fetched once from Cricbuzz squads (~10 calls) when the real IPL squads are final, every player not in a fantasy squad; or (c) an Excel upload/paste as a backup.
- Base price: suggested from last season's base price in `data/IPL Auction_1.xlsm` (sheet "Auction set", matched by name). Players not in that list get the lowest base (30L) and are flagged "new: check price". Every price is editable by the admin.
- Sets: suggested with last season's pattern (marquee = admin ticks; WK set 1 ≥100L / WK set 2 <100L; player sets by base price 200 / 150 / 125–100 / 75 / 50 / 40–30). Admin can edit, rename and reorder sets.
- Admin pool page: filters (set, role, Indian/overseas, source), inline edit of set / base price / marquee, add/remove players, shuffle within each set, then lock the order before the auction.
- Excel round trip: download the pool in the same columns as the reference sheet (Sr. No. = auction order, Team, Player Name, Type, Base price, Country, Auction set, plus a hidden player ID to match rows). Edit order, prices, sets, add/remove rows, upload the same file. The site shows a preview of changes (added / removed / changed) before applying, and rejects unknown roles or missing prices with clear row errors.
- Owner "Auction pool" page: visible once retention is applied, marked "Provisional until <date>". Shows sets, players, role, country and base price, **not the order within a set** (the order stays admin-only until each player comes up). During the auction it becomes the remaining pool, with sold/unsold marked.

**Still to decide:** marquee picks and final base prices (after retention); bid steps (default above, admin-editable); auction date (admin setting).

## E. Data fetching on the free tier (A1)

**Diagnosis:** the cost comes from the number of calls. Each run makes list calls for both leagues, 5 runs a day, so about 300 calls a month before any scorecard. Each new match adds 2 more (`hscard` and `comm` for Man of the Match).
**Target:** about 130 calls a month during IPL. The current listing (`cricbuzz-cricket`) has a free Basic plan of 200 a month.

### E1. Schedule cache — M  ✅ **Done 24 Nov**
- Fetch the season fixture list once, store it in `data/<league>/schedule.json`, and refresh it weekly. The refresh is 1 call.
- On each run, pick only matches where start time + 4 h has passed, the match isn't processed yet, and its schedule entry isn't marked complete. Then fetch only those scorecards.
- If no match is due, the run makes **0 API calls**.
- **Files:** `cricbuzz_api.py`, `main.py` (auto-score), `web/routers/api.py`

### E2. Call budget guard — S  ✅ **Done 24 Nov**
- Count every API call in `data/api_usage.json`, per month and per key.
- Refuse calls above a configurable cap (default 180 a month), and show the usage on the admin page.

### E3. Second free key as overflow — S/M  🟡 **Built 24 Nov, response shape not verified: needs a free key on that listing**
- Test the `cricbuzz-cricket2` listing (free plan, 100 a day). If its `hscard` response has the same shape, use it automatically when key 1 reaches its cap.
- If the shape differs, write a small adapter, or drop this item.

### E4. Manual scorecard upload — M  ✅ **Done 24 Nov (Scoring admin page)**
- Admin page to upload a scorecard JSON for a match ID (or paste one). It is cached and scored exactly like an API result.
- This is the safety net for any match the API misses.

### E5. Retry Man of the Match — S  ✅ **Done 24 Nov**
- The `comm` call is made only when the scorecard has no MoM, and it's retried on the next run if MoM wasn't announced yet.
- Rescoring then adds the +30 once MoM is found.

### E6. Schedule the GitHub Action for match days only — S  ✅ **Cron on 24 Nov (3 runs a day; idle runs cost 0 calls)**
- With E1 in place, the Action can run often; empty runs cost nothing. Change the cron to cover IPL match windows (about 7:30 PM and 11:30 PM IST, plus the afternoon for double-headers) and turn it on only during the season.
- **Action for the user:** check which RapidAPI plan you're on, and move to Basic (free) once E1 and E2 are live.

---

## F. Live auction: owners bid from their own phones (A2)

> **10 Dec: superseded for IPL 2027 by section L** (offline auction; the admin enters bids). Phone bidding stays a possible later feature.

### F1. Owner accounts — M
- Move users out of hardcoded `config.py` into `data/users.json` on the Railway volume. Roles: `admin`, `owner` (linked to one fantasy team), `viewer`.
- Admin page to create owners, link each to a team name, and reset passwords. Passwords stay bcrypt-hashed.
- Optional: a per-owner join link with a one-time code, so nobody has to type passwords on a phone.

### F2. Auction rules config — S
- `data/<league>/auction_rules.json`. Every rule lives here, so finalising the rules later needs no code change:
  - `budget`, `squad_min`, `squad_max`
  - `role_min` (e.g. WK ≥ 1, BOWL ≥ 4 …), `overseas_max`
  - `base_price` (per player or per set), `bid_increments` (e.g. +25 up to 500, then +50 …)
  - `bid_timer_seconds` (e.g. 15 s, reset on every bid)
  - `max_bid_rule`: purse − (slots left − 1) × base price, so an owner can always complete the minimum squad
  - placeholders for `retentions` and `rtm`, depending on the final rules

### F3. Player pool and sets — M
- `data/<league>/auction_pool.json`: name, role, country, IPL team, base price, **set** (Marquee, Batters, Bowlers …) and order.
- Import from Excel/CSV through an admin upload. For testing, use the 2026 `players_data.json`.

### F4. Auction engine (server side) — L
- One authoritative state: current player, current bid, leading owner, timer end time, status (`waiting / live / paused / sold / unsold`), and each owner's purse and squad.
- **Bids:** `POST /api/auction/bid`, handled under one lock. The server validates each bid:
  - the amount equals current bid + the correct increment
  - the bidder has enough purse under the max-bid rule
  - the squad isn't full and the overseas cap isn't broken
  - the bidder isn't already the leader

  Two bids at the same moment: the first one wins, the second gets "outbid".
- **The timer runs on the server,** not on phones. When it runs out, the player is SOLD to the leader, or UNSOLD if there were no bids.
- **Every event is written to `data/<league>/auction_log.jsonl`.** State is rebuilt from the log after a restart or redeploy, so nothing is lost mid-auction.
- **Admin controls:** next player, pause/resume, sell now, mark unsold, **undo last sale**, re-auction unsold players (round 2), end auction.

### F5. Real-time updates — M
- **Server-Sent Events** (`GET /api/auction/stream`) push every state change to all phones. This is simpler than WebSockets and works through Railway's proxy. Bids go through the normal POST.
- On reconnect, the phone gets the full state again, so a dropped mobile connection recovers by itself.
- Fallback: if SSE is blocked, poll every 2 s.

### F6. Owner bid screen (mobile first) — L
- Shows the current player card (name, role, country, base price, set), the current bid, who is leading, and a countdown.
- **One big "BID ₹X" button** with the next valid amount pre-calculated. It's disabled with a reason when the owner can't bid ("purse", "overseas full", "you're leading").
- Shows my purse, my max bid, my squad by role, and the roles still needed.
- Feedback on every action: "You're leading", "Outbid by Priyanka", "SOLD to you ₹850".

### F7. Admin console and public board — M
- **Admin console:** controls from F4, the upcoming players queue, the live log, and every owner's connection status (online or offline).
- **Board** (for a TV or screen share, and for viewers): all teams with purse left and squad count, the last 10 sales, and the current lot.

### F8. Auction → league setup — S/M
- "Finalise auction" writes `teams_data.json` and `players_data.json` for the new season. Each owner's squad comes with prices and roles; budget = purse.
- Next step: each owner picks **C/VC on their phone** before a deadline, which locks it.
- Download the auction results as Excel: per team, plus the full sale log.

### F9. Test the auction — M
- Script `tools/simulate_auction.py`: 11 fake owners bidding at random over HTTP. It checks for race conditions, budget/overseas rules, undo, and recovery after a restart.
- **Dry run with real people:** a 15-minute mock auction on phones about a week before the real one.

---

## G. Season setup for IPL 2027

### G1. Add a new league config `ipl27` — S/M  ✅ **Done 23 Nov**
- Keep IPL 2026 and WWC 2026 viewable as archives. Add `IPL27_CONFIG` (`data/ipl27/`, `/ipl27`), so the 2027 data never mixes with the 2026 data.
- The home page lists all seasons, current one first.
- Generalise the league-specific bits that still check `== "wwc"` (rescore buttons, rules) so they work through the config. This overlaps with D2.

### G2. Scoring rules for 2027 — S
- Add `IPL27_RULES` to `scoring.py` once the rules are final. Base it on the IPL rules; the `ScoringRules` dataclass already supports variations.
- Rescore a few 2026 matches with the new rules as a test.

### G3. Load the real player pool — S
- After the real IPL 2027 auction (usually mid-December), import the final IPL squads as the pool (F3). Use one API call per team, or a CSV.

---

## B. Bug fixes (wrong behaviour on the live site)

### B1. WWC master sheet "View" link opens the IPL path — S  ✅ **Done 23 Nov**
- **Problem:** in the "Matches Processed" table, the View button points to `/dashboard/match/{id}`, so WWC matches open under IPL and fail.
- **Fix:** use `{{ league.dashboard_prefix }}/match/{id}`.
- **Files:** `web/templates/master.html`

### B2. Hardcoded "IPL" naming on WWC pages and Excel files — S/M  ✅ **Done 23 Nov**
- **Problem:** browser tab titles (master, history, match detail and others) and Excel headings ("IPL Fantasy Premier League 2026") are the same for both leagues.
- **Fix:** templates use `{{ league.name }}`. Excel export functions take the `cfg` they already receive and use `cfg.name` in titles.
- **Files:** `web/templates/*.html`, `leaderboard.py` (master, team points, summary, detailed, teams and analytics exports)

### B3. Teams Excel shows IPL-only columns for WWC — S
- **Problem:** the "Indian / Overseas" counts mean nothing for WWC.
- **Fix:** for WWC, replace them with a per-country count, or drop them.
- **Files:** `leaderboard.py` → `export_teams_to_excel`
- **Decision:** show a country breakdown, or drop the columns?

### B4. Match order differs between pages — S  ✅ **Done 23 Nov**
- **Problem:** History lists newest first, the Master Sheet matches table lists oldest first, and the Excel column order follows the order matches were stored.
- **Fix:** pick one order and use it everywhere. Proposal: the website shows newest first; Excel columns stay oldest to newest, left to right, because that reads naturally as a timeline.
- **Files:** `web/services.py`, `leaderboard.py`
- **Decision:** confirm the proposal.

---

## C. Operations

### C1. Auto-score still runs although both tournaments are over — S  ✅ **Done 23 Nov**
- **Problem:** IPL 2026 and the June–July WWC 2026 have finished. The GitHub Action still runs 5 times a day and calls the RapidAPI quota for nothing.
- **Options:**
  1. Disable the schedule and keep manual "Run workflow" (recommended).
  2. Cut it to one run a day.
  3. Leave it as it is.
- **Files:** `.github/workflows/auto-score.yml`
- **Decision:** which option?

### C2. Backups: real data exists only on the Railway volume — M  ✅ **Done 23 Nov**
- **Problem:** WWC scores, history and master sheet exist only on Railway. The local copy is stale: uncommitted IPL data changes and about 37 untracked scorecards.
- **Fix:**
  1. Take a final snapshot with `/api/export-data` (the zip), or with the existing `python main.py sync-data`.
  2. Choose a policy for data in git: either commit end-of-season snapshots, or git-ignore `data/` and keep zips elsewhere.
  3. Clean the local working tree so it matches that policy.
- **Decision:** should final tournament data be committed to git as an archive?

### C3. Single data source (Cricbuzz on RapidAPI) — L, deferred
- **Problem:** there's no fallback if the key or plan stops working. The ESPN/cricapi work was never finished.
- **Proposal:** park this until there's a next tournament. Revisit then (cricapi needs a free API key from the user).

---

## D. Cleanup / consistency

### D1. Remove the now-unnecessary "Refresh C/VC" — S  ✅ **Done 23 Nov**
- C/VC is now read live from the teams config, so the button and `POST /api/wwc/refresh-captains` are dead weight.
- **Files:** `web/routers/api.py`, `web/templates/history.html`

### D2. Make the admin tools work for both leagues — M  ✅ **Done 23 Nov**
- **Problem:** Rescore and Rescore All exist only for WWC.
- **Fix:** generalise to `POST /api/{league}/rescore/{id}` and `/api/{league}/rescore-all`, and show the buttons on both leagues' History pages. Optionally add a per-match "Rescore" button.
- **Files:** `web/routers/api.py`, `web/templates/history.html`, `main.py` (shared score function)

### D3. CLI breakdown view prints IPL rules for every league — S
- `show_detailed` in `leaderboard.py` hardcodes the 30-run milestone, ×0.5 dot balls and the WK duck rule. Make it read `ScoringRules`.
- CLI only, no effect on the website. Low priority.

### D4. Remove leftover files — S
- Candidates: `_find_ids.py`, `build_players_db.py` (one-off 2026 script; still points at the old root `teams_data.json`), `data/test_*_export.xlsx`, and `DEPLOY_NOW.md` (check whether it's still accurate).
- **Keep** `config_prod.py`: `app.py` loads it for production settings.
- **Decision:** confirm deletions.

---

## Timeline (to 31 Dec 2026)

| Week of | Work | Items |
|---|---|---|
| 23 Nov | Back up the 2026 data, quick wins, stop the wasted API calls | C2, B1, B2, B4, D1, C1 |
| 30 Nov | Free-tier data fetching, plus the new season setup | E1–E5, G1, D2 |
| 7 Dec | Auction backend: users, rules, pool, engine, real-time stream | F1–F5 |
| 14 Dec | Auction phone screen, admin console, board, finalise step | F6–F8 |
| 21 Dec | Simulated auction, mock auction with real people, fixes; load the real pool | F9, G3, B3, D3, D4 |
| 28 Dec | Buffer, final rules, IPL 2027 scoring rules | G2, E6 |

C3 (a second data provider) stays parked; E3 and E4 cover the same risk for now.

## Open decisions
- [ ] **Auction rules** (needed by 7 Dec for F2; placeholders are fine until then): budget, squad min/max, role minimums, overseas cap, base prices and sets, bid increments, timer length, retentions or RTM?
- [ ] **Number of owners for 2027**, and their names (for F1)
- [ ] **Auction date**, so we know the dry-run date
- [ ] F1: plain password per owner, or one-time join links?
- [ ] B3: country breakdown or drop the columns?
- [ ] D4: OK to delete the listed files?

## Decided
- 23 Nov: **WPL 2027** (season 14 Jan – 7 Feb 2027; real auction was 28 Oct) is our next tournament. The WPL auction is done **offline**; the user supplies managers, teams and prices (prices may be 0). The auction feature stays a generic base feature for later (IPL).
- 23 Nov: restructured into tournaments: `data/tournaments/<id>/tournament.json`, URLs `/<competition>/<season>` (old `/dashboard` and `/wwc` links redirect). One person = one login; team ownership is per tournament (F1).
- 23 Nov: B4: website lists newest first; Excel columns oldest to newest. Knockouts are ordered after the league stage and labelled Q1/Elim/Q2/SF1/SF2/Final.
- 23 Nov: C1: scheduled auto-score disabled until IPL 2027.
- 23 Nov: C2: final 2026 data committed to git as an archive.
- 23 Nov: owners bid from their own phones (so owner logins and real-time bidding are needed).
- 23 Nov: the auction runs on the same Railway app.
