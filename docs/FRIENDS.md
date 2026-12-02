# Friends: auction house sightings and bug reports

## For friends: install in 5 minutes

Goblin Scout is a tiny addon that remembers the auction house prices you see, and a small program that sends them
to the owner's Discord every 10 minutes. You need World of Warcraft: Forever and the **upload link** the owner sent
you privately (it starts with `https://discord.com/api/webhooks/`). Auctionator is welcome but not needed. No GitHub
account, no password.

First, download the project: <https://github.com/poetac/wowgold> > green **Code** button > **Download ZIP**.

### Windows

1. Right-click the downloaded zip > **Extract All** > Extract. (Running it from inside the zip doesn't work.)
2. In the extracted folder, open `friends` > `windows` and double-click **`install.cmd`**. If Windows warns about a
   file from the internet, click **More info > Run anyway** (or **Run**).
3. It finds the game by itself. If it can't, it asks for the folder: in Battle.net pick Forever, click the gear next
   to Play > **Show in Explorer**, click that window's address bar, copy, and paste it in (right-click pastes).
4. Paste your upload link when it asks (right-click, then Enter; only stars show). It checks the link with Discord
   without posting anything, sets up the background upload, and says **Done**.

### Mac

1. Open the downloaded zip (Safari usually unzips it into Downloads by itself, as `wowgold-main`).
2. Open **Terminal** (Cmd+Space, type Terminal, Enter). Type `bash ` (with a space), drag the file
   `friends/mac/scout-upload.sh` from the unzipped folder into the Terminal window, type ` install`, press Enter.
3. It finds the game by itself. If it can't, drag your **World of Warcraft** folder into the window and press Enter.
4. Paste your upload link when it asks (nothing shows while you paste; that is on purpose) and press Enter. It
   checks the link with Discord without posting anything, sets up the background upload, and says **Done**.

### Is it working?

- **At login** Goblin Scout says one line in chat: `Goblin Scout: on (version 0.3.0). It remembers the auction house
  prices you see...`. No line? On the character screen, click **AddOns** and tick Goblin Scout.
- **`/scout`** says how many sightings it recorded this session and holds in all, from when to when, and what the
  uploader last did (`Last upload: 2 h ago, sent fine`). The uploader's news reaches the game at your next login
  or `/reload`. **`/scout help`** lists the commands. Goblin Scout is also in the addon list under the minimap
  (the addon compartment): hover it for the same status.
- **What you get back**: item tooltips show the lowest price you saw for that item and when (`Scout: lowest seen
  4s 49c (2 h ago)`), and once you've seen it on a few days its usual price (the middle of your daily lows).
  `/scout price` and a shift-clicked item says the same in chat. It comes only from your own sightings on your
  computer. `/scout tips off` hides the tooltip line (`/scout tips on` brings it back).
- **On the computer**: double-click `check.cmd` (Windows) or run
  `bash "$HOME/Library/Application Support/GoblinScout/scout-upload.sh" check` (Mac). It sends nothing: it says
  whether the game folder, the addon, the link and the background upload are fine, and what the next run would
  send.
- **In the owner's Discord**: within about an hour of an upload, Nixxle says in its channel that it counted, under
  your alias only (`Scout uploads counted, thanks: ember 1,240 sightings...`). Type `scouts` there to see your
  sightings this week and when your last file came in. If it says your last file couldn't be read, run the check
  above.

| You see | What to do |
|---|---|
| `Uploads: none seen on this computer yet` | Normal before the first send: log out or `/reload`, wait 10 minutes, `/reload` again. |
| `Discord refused the upload link` | The owner switched the link off, or it was pasted incompletely: ask for a new one and run the installer again. |
| `there was no internet connection` | Nothing to do: it tries again every 10 minutes and sends everything it missed. |
| The installer says the folder has no `_forever_` folder | That is another WoW (Classic Era, retail). Start Forever once from Battle.net, then run it again. |
| Mac: `check` says it can't read the saved file | The game is inside Documents, Desktop or Downloads: allow `bash` in System Settings > Privacy & Security > Full Disk Access, or move the game to Applications. |

Running the installer again is always safe: it updates the addon and keeps your link (press Enter when it asks).

### What it collects, and what it never does

It sends one file, `WowGoldScout.lua`, which holds: item ids, the lowest price, the quantity and the number of
listings of what the auction house showed you, the time you saw it, your faction, the zone you stood in, a random id
for this install, and any bug report you write with `/scout bug`.

It never holds or sends your account name, your characters' names, your bags or gold, or the names of the sellers on
the auction house (it doesn't read them). It never searches, buys, posts or clicks anything in the game: it only
reads what the game already showed you. No other file leaves your computer. The file keeps 7 days and stays under
about 3 MB.

### How to stop

- **Pause** in game: `/scout off` (and `/scout on` to record again).
- **Stop sending**: double-click `uninstall.cmd` (Windows) or run
  `bash "$HOME/Library/Application Support/GoblinScout/scout-upload.sh" uninstall` (Mac).
- **Remove everything**: after that, delete the folder `Interface/AddOns/WowGoldScout` in the game's `_forever_`
  folder and the `GoblinScout` folder (Windows: `%LOCALAPPDATA%\GoblinScout`, Mac:
  `~/Library/Application Support/GoblinScout`).
- The owner can also switch your link off at any time; nothing on your side breaks when that happens.

### Reporting a problem

Type `/scout bug what happened` in game. It is sent with the next upload and filed for the owner. Leave other
people's names out of it: reports are public (signed only by your alias).

---

## For the owner

Two things friends can do for the project, and neither needs a GitHub account or the owner's token:

1. **Send sightings.** Goblin Scout, a small addon, remembers the auction house prices a player sees (browsing,
   searches, Auctionator's Full Scan) with the second they saw them. An uploader sends that file to a Discord
   webhook the owner made for that friend; Nixxle reads it from the scans channel and stores it under the friend's
   alias.
2. **Report bugs.** In game (`/scout bug ...`, or Goblin Ledger's **Report a bug...** button and `/gl bug`) or in
   Discord (`bug <what happened>` in Nixxle's channel). Nixxle files each report as a GitHub issue.

### What sightings add, and what they don't

The Blizzard API already gives the toolkit one full snapshot of every Forever house an hour (`docs/DATA.md`). A
friend's sightings add what happens **between** those snapshots, at the moments someone is looking: the lowest price
of what they browse or search, and the whole house when they run Auctionator's Full Scan. That is finer timing on
the goods people look at (a wall bought out at 6:20 shows at 6:20, not at 7:00), and an independent check on the
API's numbers. It is not a second complete feed: nobody scans every few minutes, and a sighting has no sales
count. The sightings land in `contrib/` on the data branch and nothing reads them into prices, forecasts or wagers
yet: whether and how they should is a research question (rule 5), answered by a study with `contrib.view()` and
`contrib.agreement()`, and decided by the owner.

### Why Discord webhooks, not GitHub

A WoW addon can't reach the internet, so something outside the game has to send its file. Every other way to write
into the repository needs a GitHub token, and a fine-grained token for `poetac/wowgold` with Contents write could
rewrite `main`, the data branch and the ledger. Handing one to a friend (or baking one into a script) is out.

A Discord webhook can only post messages into one channel. The owner makes one per friend, so each friend's
uploads are known by the webhook's id (attribution with no names), and deleting a webhook in Discord stops that
friend at once without touching anyone else. Nixxle already reads Discord every few minutes from GitHub Actions,
with the repository's own token, so the file never needs a token to reach the data branch. If a webhook link leaks,
the worst anyone can do is post into the scans channel, where a file only counts from a listed webhook and is checked
row by row.

### Setting it up (owner, once)

1. **A scans channel.** In the Discord server, make a private text channel (e.g. `#scout-uploads`). Let Nixxle see
   it: Edit Channel > Permissions > Nixxle: View Channel, Read Message History, Add Reactions. Copy its id
   (Developer Mode on, right-click the channel > Copy Channel ID) into the GitHub secret
   **`DISCORD_SCANS_CHANNEL_ID`** (repository Settings > Secrets and variables > Actions). Keep friends out of
   this channel and give nobody but yourself **Manage Webhooks** there: whoever has it can read every friend's
   webhook link and post as them, and members could download each other's files.
2. **A webhook per friend.** In that channel: Edit Channel > Integrations > Webhooks > New Webhook, name it after the
   alias you'll use (e.g. `scout-ember`), Copy Webhook URL. Send the URL to the friend privately.
3. **List them** in `config/contributors.yaml`: the alias (lower-case, no real names: the file is public) and the
   webhook's **id**, the first number in its URL (`https://discord.com/api/webhooks/<id>/<token>`). Never the token.
   `wowgold config check` refuses a pasted URL. If a link ever leaks, delete that webhook and make a new one.
   Optionally `discord_user` (their Discord user id; it is public here and points at their Discord account, so
   add it only with their yes) so a file they drop
   into the channel by hand counts too, and a `bug` they type is filed under their alias, and `ruleset` when they
   play another ruleset than `default_ruleset` (Normal): Forever's client names no realm, so the ruleset is what
   tells their Horde sightings from another ruleset's. Merge this before the friend's first upload: an upload from
   a webhook that isn't listed yet gets ❔ and is skipped (their next upload carries the same sightings again, since
   the addon keeps 7 days).
4. **Your own Scout.** `mac/install.sh` installs Goblin Scout next to Goblin Ledger, and the Mac sync uploads your
   `WowGoldScout.lua` with `WowGold.lua` (contributor `owner`). Run the installer again to get it.

To stop a friend: delete their webhook in Discord, or set `active: false` on their line. Their past sightings stay
(30 days, like every raw row) under their alias.

### The message to send a friend

> Want to help my auction house project? It's a tiny addon, Goblin Scout, that remembers the prices you see at the
> AH (nothing else: no names, no bags, no gold), shows you the lowest price you saw on item tooltips, and a small program that sends them to a Discord channel of mine
> every 10 minutes. Here's your personal upload link, keep it to yourself: `<paste their webhook URL>`
> Setup takes 5 minutes (Windows: double-click one file; Mac: one line in Terminal):
> https://github.com/poetac/wowgold/blob/main/docs/FRIENDS.md#for-friends-install-in-5-minutes
> In game, `/scout` says whether it works. If something breaks, type `/scout bug what happened`. `/scout off` pauses it.

### How the friend's side works

- **The addon** (`addon/WowGoldScout`) only listens to the auction house events the game sends when the player (or
  Auctionator, at their click) asks for something. Its file is capped (400 snapshots, 12 Full Scans, 7 days, about
  3 MB in all, oldest dropped first) so it always fits one Discord upload.
- **The uploader** (`friends/mac/scout-upload.sh`, `friends/windows/scout-upload.ps1` behind `install.cmd`,
  `check.cmd` and `uninstall.cmd`) runs every 10 minutes (launchd on a Mac, a scheduled task on Windows that opens no
  window). It sends a file only when it changed, copies it first so a file the game is still writing is never sent
  half, keeps the link in a file only that user can read and hands it to curl in a config file (never on a command
  line). After each try it writes `Interface/AddOns/WowGoldScout/Upload.lua` (a time, a size and one word) so
  `/scout` can tell the friend what happened. `check` asks Discord about the link without posting (a GET on a webhook
  returns its details, or 401/404 when it is gone).

## Reporting a bug

- **In game**: `/scout bug the prices stopped saving after a reload` (Goblin Scout), or in Goblin Ledger the settings'
  **Report a bug...** button or `/gl bug`. The report is saved with the addon's version, the client build and
  (Goblin Ledger) the page you were on, how old its data is and the last errors it caught. It is sent with the next
  upload and filed as an issue within minutes.
- **In Discord**: `bug <what happened>` in Nixxle's channel. Nixxle answers with the issue's link once it's filed.
  The Goblin Ledger report window shows the line to paste when there's no uploader on that computer.
- **On GitHub**: New issue > Bug report (the form asks the same questions).

The repository is public, so issues are too: a report names its sender only by alias (`owner`, a contributor's
alias, or `discord` for anyone else), and its text is quoted as written. Leave names out of what you write. To keep
the issue list readable, Nixxle files at most 5 reports a day from one sender and 25 in all.
