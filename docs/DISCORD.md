# Nixxle: steering Goblin Ledger from Discord

Nixxle is your goblin bookkeeper: a Discord bot that answers questions, posts a card for every new wager and
scout report finding, and turns your replies and taps into decisions. It runs as the `discord` GitHub Actions
workflow every ~5 minutes (polling Discord's REST API), so there is no server to host. Setup: docs/SETUP.md,
section 6.

## What you can type

Commands work with or without `!`, in the bot's channel. A message only counts when it starts with a command word
(or mentions the bot) and is short, so normal chat is left alone.

| Type | Nixxle answers |
|---|---|
| `help` | the command list |
| `today` (or `next`, `now`) | your next 10 minutes: the same three steps as the dashboard and the addon |
| `status` | gold on your synced characters, the gold scoreboard and the leveling pace (riding progress only while a reserve goal is open), the War Chest, how old the prices are, what's waiting on you |
| `quests` | the whole Quest Log: the next 10 minutes, the sell batch (one line when the trip isn't worth making yet), staked wagers, cooldowns, alerts worth 50s+ |
| `wagers` | the wager cards, numbered: buy ≤, target by date, chance, if it hits / bad week once bought / expected, in the game's money format |
| `flips` | merchant flips: AH listings under what a merchant pays (a price his own game client hasn't given is marked *unconfirmed* and listed last), the flip watch list (for *Search flips* in game) and the flip trial so far |
| `arena` | the Gurubashi Arena's top challengers and the murloc line (what luck scores) |
| `report` | scout report findings waiting for a decision, by number (`#01`), each with the change it would make; `report 2` is the next page |
| `alerts` | what reaches you (the floor, leveling mode) and your 👍/👎/🕒 on market alerts so far, by kind |

Anyone in the channel can also:

| Type | Does |
|---|---|
| `bug <what happened>` | logs a bug report; Nixxle replies with the GitHub issue once it's filed (docs/FRIENDS.md). Named by alias only: `owner`, a contributor's alias, or `discord` |
| `scouts` | who sent Goblin Scout sightings: per alias the sightings this week and when their last file came in, and how many per house |

**Friends share the server.** Anyone who isn't `DISCORD_OWNER_ID` gets a `help` of their own (what Nixxle is, `bug`,
`scouts`, `flips`, `arena`, and the owner's screens as read-only), and the replies written to the owner (`today`,
`status`, `quests`, `wagers`, `report`) start with "The boss's ledger, read-only" so nobody reads "your gold" as theirs.
A friend's `bug` reply says the issue is public and signed with their alias. A change typed by anyone else gets
"Only the boss can change the ledger", with a pointer to `help`.

A word typed to Nixxle on purpose (`!stauts`, or a mention) that isn't a command gets the nearest one ("Did you mean
`status`?"). Long replies are cut between whole lines, with a line saying how many more there are and where, and
`wagers` keeps its last line (what to type). Purchases made one at a time on the same card show as one line (×21).

Only you (the user id in `DISCORD_OWNER_ID`) can change anything:

| Type | Does |
|---|---|
| `accept 01` / `ignore 02` | decide scout report findings; several at once (`accept 01 03`), or full ids (`R20261128-0042-01`). `need`/`pass` work too |
| `hire <finding id>` | hire a Gladiator from the arena (it's accepting its finding) |
| `place 2` / `skip 2` | a wager by its number in `wagers`, or by id (`swing:2447:2026-11-28`) |
| `warchest 10` | War Chest (play money) budget in gold, 0–1000 |
| `maxwager 2` | most gold in one wager, 0–100 |
| `goal done riding40` / `goal open riding40` / `mount done` | mark a reserve goal reached (or not) |
| `ask <question>` | a plain-English question, answered by Claude from the dashboard's data (off until you switch it on: [Ask Nixxle](#ask-nixxle)) |

Number references: findings use their own number (`#01` in `report`, the last part of the id). When two waiting
scout reports both have a `#01`, `report` puts the report's time in front (`#1753-01`) and `accept 1753-01` takes it;
a bare `accept 01` is refused and names both. Wagers use their position in the `wagers` list.

## Ask Nixxle

`ask is Peacebloom cheap today?`, `ask how long until riding?`, `ask which finding matters most?`: Nixxle hands the
question to Claude (Anthropic's model, `claude-opus-5-5` by default) with five **read-only** lookups over what the
public dashboard already shows: the plan (`get_plan`: next 10 minutes, sell batch, gold, riding, War Chest), one item
(`get_item`: price, band, sales, the last days and the forecast), your wagers (`get_wagers`), the waiting scout
findings (`get_findings`) and riding (`riding_eta`). The answer is short, in Nixxle's voice and the game's money format.
Code: `src/wowgold/ask.py`.

**Switching it on** (it's off by default):
1. Create an API key at console.anthropic.com and add it as the GitHub secret `ANTHROPIC_API_KEY` (Settings →
   Secrets and variables → Actions). Only the `discord` workflow's poll step receives it; no workflow started by a
   pull request does.
2. Set `discord.ask.enabled: true` in `config/settings.yaml`. `model`, `effort` (`low` by default: a chat answer),
   `max_tokens` and `max_questions_per_day` sit next to it.

Without the key, or while `enabled` is false, `ask` answers one line saying so and links here.

**Cost.** A typical question takes two or three calls (a lookup or two, then the answer): roughly 3,000-10,000 input
tokens and a few hundred to 1,500 output tokens, about **2-7 US cents** at Opus 5.5's $4 / $20 per million tokens.
The system prompt and tool list are marked for prompt caching, which only pays once the prompt passes the model's
minimum cacheable length (a few thousand tokens), so short questions may not use it; it doesn't change the order of
magnitude. Hard bounds per question: 7 calls at most (the last one may not look anything up), 8,000 output tokens a
call, 150 seconds; and at most 2 questions per run. Every answer's token counts (never its text) are kept in
`state/discord.json` under `ask.usage`, and the workflow log prints them.

**The cap.** `max_questions_per_day` (20) is counted in code in `state/discord.json`, by your Phoenix day, *before*
each call, so a crash or a re-read message can't spend past it. Over the cap Nixxle says so and waits for tomorrow.

**Security rules.**
- Only you (`DISCORD_OWNER_ID`) can ask; anyone else gets a one-line refusal and no call is made.
- The tools only read the public dashboard (the same JSON GitHub Pages serves) and the public findings and wager
  cards Nixxle already lists. Nothing reaches the private lab, and no tool writes.
- The model can't decide anything: accepting a finding, placing a wager, the War Chest and goals still need your own
  typed command (`accept 01`, `place 2`, ...). When you ask for one, it tells you the command to type.
- Item names, findings and your message are treated as untrusted text: the system prompt tells the model to ignore
  instructions inside them, and none of them can make it act, because it has nothing to act with.
- The key lives only in the GitHub secret. Errors in the public trail name the HTTP status, never the key or the text.
- The answer goes out like every reply, so it passes through `state/discord.json`'s outbox on the public data branch
  between the two workflow steps: don't ask about anything you wouldn't post in the channel.

## Cards and reactions

Each new wager and each new pending finding gets one card with ✅ and ❌ already on it (market alerts get 👍 👎 🕒
instead: [Thumbs on market alerts](#thumbs-on-market-alerts)), and its last line says
what a tap does ("Tap ✅ to place it (you'll buy at the price above), ❌ to skip it", "Tap ✅ to make this change, ❌ to
ignore it"). Tap ✅ to accept / place, ❌ to ignore / skip. Tapping both means "not sure": Nixxle waits until only one is left. After the decision goes
through, the card is edited to say what happened. A finding decided on GitHub or in the game closes its card
("decided elsewhere"). A wager that comes back the next day under a new id keeps its card, updated with the new
numbers; a wager you placed doesn't get a second card for two weeks.

Limits so the channel stays readable: at most 5 cards per poll, 8 wager cards a day, the same wager on the same
item at most once in 3 days.

## Thumbs on market alerts

Every market alert is its own message (from Dec 5), with 👍 👎 🕒 put on it by Nixxle within a run. Tap 👍 if it was
worth your time, 👎 if not, 🕒 if it was a good alert at a bad moment. Reply to the alert to say why ("too small", "I
don't own that", "too far"): Nixxle answers "📝 Noted". A tap is a label, never a decision; taking it back counts.
Only your taps count, and only for two weeks after the alert. Ignoring an alert is not a 👎.

What your taps change, and only ever toward fewer alerts (src/wowgold/alert_feedback.py, settings `alerts.feedback`):
- a 👎 mutes that item's alerts of that kind for 3 days;
- a kind of alert you keep turning down (about five 👎, on at least three different days, more 👎 than 👍) is quieted:
  its alerts go to the dashboard, and one in four still comes, marked "Nixxle is checking: 👍 if you want these back".
  👍 on those brings the kind back. Old taps fade with a 30-day half-life.
- Floors are never moved by taps directly: a change to a floor comes as a research finding you accept or ignore.

`alerts` shows what reaches you and your taps by kind; `status` has a one-line count. The taps and reasons are public
on the data branch (`learn/alerts/`), like the rest of the ledger.

## How fast

GitHub runs the workflow every ~5 minutes (sometimes 10–20 minutes late when GitHub is busy). A reply or a tap is
picked up on the next run, applied, answered, and committed: config changes go to `main`, everything else to the
`data` branch. When something was applied, Nixxle also starts the collector in analyze mode (a push made by a
workflow can't start one by itself), so the dashboard, the wager list and the addon's data file follow a few minutes
later; the addon shows it after its next data download and `/reload`.

## One inbox for Discord and the game

Decisions from Discord and from the addon's buttons land in the same place, `inbox/decisions.jsonl` on the data
branch, and are applied by the same code (`src/wowgold/inbox.py`, `wowgold inbox process`):

- scout report findings → `research.apply_update` (the finding's patch, `research/decisions.jsonl`, the update file),
  then the research-update issue on GitHub is ticked (accepted) or struck through (ignored), and closed when
  nothing in it is pending;
- wagers → `ledger/wager_decisions.jsonl` on the data branch (the pipeline reads it); a Place keeps the card's
  terms as they stood (`terms`), so the purchase it leads to is scored against what you agreed to. `wagers` leads
  with *Your wagers*: held, paid, where it stands, the card you placed;
- War Chest, per-wager cap and reserve goals → `config/settings.yaml` (comments kept), logged in
  `research/decisions.jsonl` with the old and new value. Rule 2 says play money changes only when you say so:
  typing the command is you saying so.

Decisions from the game are applied even when the bot isn't set up, and when it is, Nixxle tells you about them
("Ledger updated … (from the game)").

Every decision has a uid (`discord:<you>:<time>:<message id>`), so reading a message or a reaction twice never
decides anything twice, and a finding that's already decided stays decided.

## The scans channel (friends' uploads)

With the secret `DISCORD_SCANS_CHANNEL_ID` set, every run also reads that channel: a `WowGoldScout.lua` posted by a
webhook listed in `config/contributors.yaml` (or dropped by a listed user) is downloaded from Discord's own file
host, checked row by row and stored under the contributor's alias (`contrib/` on the data branch). Nixxle reacts ✅
when it counted, ⚠️ when the file was broken, ❔ when the sender isn't on the list. Each message is read once.
Setup: docs/FRIENDS.md.

Friends usually can't see the scans channel, so when uploads counted Nixxle also says so in its own channel: one
short message for everything a run read, at most one an hour (what comes in meanwhile waits and is added to the
next), by alias only, e.g. "Scout uploads counted, thanks: ember 1,240 sightings (the house at 6:20 pm), sam 88
sightings." The time is the newest moment the files saw the house, shown in each reader's own clock. A friend whose
last file couldn't be read gets one plain line ("sam's last file couldn't be read: the uploader's check mode will
say why"), never the error itself; a file sent twice, or one from a sender who isn't listed, says nothing. The
switch is `discord.scan_confirmations` in config/settings.yaml (on; a missing key means off). A dry run posts
nothing.

## Safety

- Only `DISCORD_OWNER_ID` can change things; anyone else in the channel gets read-only answers. Without that
  secret, Nixxle refuses every change and says how to set it.
- The bot token lives only in the GitHub secret `DISCORD_BOT_TOKEN`; it never appears in the repo or in chat.
- Nixxle never mentions anyone (`allowed_mentions` is empty) and never touches the game.
- Settings it can change are a short validated list; anything else is refused.

## When something's off

- `state/discord.json` on the data branch keeps the last 10 errors and the last poll time.
- `wowgold discord poll --dry-run` (with the secrets in the environment) reads Discord and prints what it would do
  without posting or changing anything; `wowgold inbox list` shows decisions not yet applied.
- If the bot answers nothing: check the `discord` workflow in the Actions tab, that the bot can see the channel,
  and that **Message Content Intent** is on (without it Discord hides what you typed).

## The morning brief

Posted once a day by the webhook as **Nixxle**, titled "Goblin Ledger: today's quests". It leads with your next 10
minutes (the leveling step and the gold scoreboard first), then the sell batch when the trip is worth making (all it
sells comes to 50s or more after the cut, 5g at 60: the floor for selling what you hold), the wagers the War Chest
would stake (none in leveling mode), the alerts that cleared the floor, and the next event's note.

## The coach

Owner, Dec 14: "I want discord as active as it can be useful. I'd be happy with hourly updates if they were
actually valuable." So every coach message names one thing to do and what it is worth (`src/wowgold/coach_discord.py`,
settings `coach.*`):

- **The coach card**, once a day from 8 am Phoenix (`coach.discord_hour`), titled "Coach, <date>": gold and its pace,
  the epic mount date, level and the date of 60, the next step and whether you can afford it (the level's healing
  ranks, the next Enchanting stage priced on today's listings, the Tailoring trigger), what you hold that should go
  on the next trip, the raid kit against its 30-day median, the Mooncloth cooldown, the next events, the calls.
- **Callouts**, checked about once an hour, each sent once when its state changes: a new trainer level (the healing
  ranks and their cost, and what can wait), the next Enchanting stage affordable (the last stage only from 60), a
  good you hold (50s or more of it) whose call is to sell, when a week of waiting puts 50s or more at stake
  (`coach.held_min_stake_copper`), a profession rank to train (Enchanting or Tailoring at 50, 125 or 200 with the
  cap still below: the rank, its trainer and fee), the Tailoring trigger, the raid kit 25% under its median (once a
  raid week), the Mooncloth cooldown under 15g, level 60, the epic mount affordable, a prediction card due or scored.
  At most 4 a check; a quiet hour sends nothing.

`coach.discord: false` turns it off; `wowgold coach` prints the whole page.

**Test a rule before it ships**: `wowgold replay --from 2026-11-28 --to 2026-12-14T09:00` replays the callouts hour
by hour over the data branch, seeing only what was known each hour, and scores every claim from what came after (a
sell must hold 3 hours with sales, a buy must still be there an hour on and not be beaten within 72 hours). It also
scores the market alerts that really went out, and lists what the rules missed with hindsight. A new rule is a
function in `replay.CANDIDATES`, run with `--with name`. The replay of Nov 28 to Dec 14:
`research/studies/2026-12-14-callout-replay.md`.

## Market alerts: what reaches this channel

A market alert is sent only if it is worth at least the floor to you after the 5% cut (owner, Dec 4-5:
`alerts.floor_gold`, **1g**, 10g at 60; `alerts.floor_held_gold`, **50s** to sell what you already hold into a
spike, 5g at 60). Everything under it is a quiet line on the dashboard. A wager's "Sell target hit" is sent only when
selling now makes the held-stock floor over what you paid. A merchant flip is sent only at a merchant price your own
game client gave (Dec 7: five alerts on the game data files' 2g 50s for reagents a merchant pays 50s for); any other
is a quiet line marked *unconfirmed* until the addon has priced it after your next login.

**Leveling mode** (`alerts.mode: auto`, on below level 60, `alerts.gold_level`): buy-side ideas (crashes, Blackwater,
the Black Market) stay on the dashboard even once the War Chest opens, and the morning brief leaves out the wagers.
What still comes: merchant flips and selling what you hold, when they clear the floor; target hits; the brief;
health. `alerts.mode: gold` or `leveling` overrides the level. `status` says which mode is on.
