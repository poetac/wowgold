# Friends: auction house sightings and bug reports

Two things friends can do for the project, and neither needs a GitHub account or the owner's token:

1. **Send sightings.** Goblin Scout, a small addon, remembers the auction house prices a player sees (browsing,
   searches, Auctionator's Full Scan) with the second they saw them. An uploader sends that file to a Discord
   webhook the owner made for that friend; Nixxle reads it from the scans channel and stores it under the friend's
   alias.
2. **Report bugs.** In game (`/scout bug ...`, or Goblin Ledger's **Report a bug...** button and `/gl bug`) or in
   Discord (`bug <what happened>` in Nixxle's channel). Nixxle files each report as a GitHub issue.

## What sightings add, and what they don't

The Blizzard API already gives the toolkit one full snapshot of every Forever house an hour (`docs/DATA.md`). A
friend's sightings add what happens **between** those snapshots, at the moments someone is looking: the lowest price
of what they browse or search, and the whole house when they run Auctionator's Full Scan. That is finer timing on
the goods people look at (a wall bought out at 6:20 shows at 6:20, not at 7:00), and an independent check on the
API's numbers. It is not a second complete feed: nobody scans every few minutes, and a sighting has no sales
count. The sightings land in `contrib/` on the data branch and nothing reads them into prices, forecasts or wagers
yet: whether and how they should is a research question (rule 5), answered by a study with `contrib.view()` and
`contrib.agreement()`, and decided by the owner.

## Why Discord webhooks, not GitHub

A WoW addon can't reach the internet, so something outside the game has to send its file. Every other way to write
into the repository needs a GitHub token, and a fine-grained token for `poetac/wowgold` with Contents write could
rewrite `main`, the data branch and the ledger. Handing one to a friend (or baking one into a script) is out.

A Discord webhook can only post messages into one channel. The owner makes one per friend, so each friend's
uploads are known by the webhook's id (attribution with no names), and deleting a webhook in Discord stops that
friend at once without touching anyone else. Nixxle already reads Discord every few minutes from GitHub Actions,
with the repository's own token, so the file never needs a token to reach the data branch. If a webhook link leaks,
the worst anyone can do is post into the scans channel, where a file only counts from a listed webhook and is checked
row by row.

## Setting it up (owner, once)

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

## The message to send a friend

> Want to help my auction house project? It's a tiny addon, Goblin Scout, that remembers the prices you see at the
> AH (nothing else: no names, no bags, no gold) and a script that sends them to a Discord channel of mine every
> 10 minutes. Here's your personal upload link, keep it to yourself: `<paste their webhook URL>`
> Setup takes 5 minutes: https://github.com/poetac/wowgold/blob/main/docs/FRIENDS.md#installing-it-a-friend-about-five-minutes
> If something breaks, type `/scout bug what happened` in game. `/scout off` pauses it any time.

## Installing it (a friend, about five minutes)

You need World of Warcraft: Forever and the upload link the owner sent you. Auctionator is recommended (its Full
Scan button is what sends the most useful sighting) but not required.

1. Download the project: <https://github.com/poetac/wowgold> > green **Code** button > **Download ZIP**, and unzip
   it.
2. **Mac**: open Terminal, type `bash ` (with the space), drag `friends/mac/scout-upload.sh` from the unzipped folder
   into the window, type ` install`, press Enter. Paste the upload link when it asks (nothing shows while you paste).
   **Windows**: in the unzipped folder, open `friends\windows`, Shift+right-click an empty spot > Open PowerShell
   window here, and run `powershell -ExecutionPolicy Bypass -File .\scout-upload.ps1 -Install`. Paste the link when
   it asks.
3. Start the game (or `/reload`). At the auction house, browse and search as you always do; press Auctionator's Full
   Scan now and then if you like. `/scout` in chat says what it holds.
4. That's it. When you log out or `/reload`, the game saves the file and the uploader sends it within ten minutes.
   Nixxle puts a ✅ on it in the scans channel once it counted.

What leaves your computer: one file, `WowGoldScout.lua`. It holds item ids, prices, quantities, the time, your
faction and the zone you stood in, and any bug reports you wrote. No account name, no character names, no bags or
gold, and never the names of the sellers on the auction house (the addon doesn't read them).

`/scout off` pauses it, `/scout on` starts it again. To remove it: `bash scout-upload.sh uninstall` (Mac) or
`scout-upload.ps1 -Uninstall` (Windows), then delete `Interface/AddOns/WowGoldScout`.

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
