# Setup (one time, about 15 minutes)

A few things only you can do, because they create credentials. Nothing here costs money.

## 1. Blizzard API client (lets the collector read the auction house)

1. Go to https://develop.battle.net/access/clients and sign in with your Battle.net account.
2. Click **Create Client**. Name: `wowgold`. Leave the redirect URL empty. "Intend to use this client for a
   service?" → **No**. Save.
3. Copy the **Client ID** and **Client Secret**.
4. In GitHub: **poetac/wowgold → Settings → Secrets and variables → Actions → New repository secret**:
   - `BLIZZARD_CLIENT_ID` = the client ID
   - `BLIZZARD_CLIENT_SECRET` = the client secret

## 2. Discord webhook (alerts and the morning plan)

1. In Discord, use a server you own (or create one: "+" → Create My Own → For me and my friends).
2. Pick a channel (e.g. `#wowgold`) → **Edit Channel → Integrations → Webhooks → New Webhook** → **Copy Webhook URL**.
3. Add it as a third repository secret: `DISCORD_WEBHOOK_URL`.

## 3. GitHub Pages (the dashboard)

**Settings → Pages → Build and deployment → Source: GitHub Actions.** The dashboard then lives at
https://poetac.github.io/wowgold/ (public, like the repo).

## 4. Token for the Mac sync (uploads what your characters hold)

1. GitHub → your avatar → **Settings → Developer settings → Personal access tokens → Fine-grained tokens →
   Generate new token**.
2. Name `wowgold-sync`, expiration 90 days (no "Workflows" permission, nothing but the two below), **Repository access: Only select repositories → poetac/wowgold**,
   **Permissions → Repository → Contents: Read and write**. Generate and copy it.
3. On your Mac, open Terminal and run this, then paste the token when it asks (twice; nothing shows as you paste).
   It goes into your login Keychain, not into any file or your shell history:

   ```bash
   security add-generic-password -U -s wowgold-sync -a github -w
   ```

   On a Windows PC the same token goes in with `windows\install-sync.ps1` (it asks), or later with
   `wowgold-sync.ps1 -SetToken` (windows/README.md).

## 5. Addon + sync

On Windows: `powershell -ExecutionPolicy Bypass -File windows\install-sync.ps1` from a clone does both steps below
except the in-game one (windows/README.md). On a Mac:

The addon and the sync files are already in your WoW folder (Claude put them there through the desktop app;
by hand: see `mac/README.md`). Two steps left:

1. In Terminal, start the background sync (once; safe to re-run):

   ```bash
   bash "/Applications/World of Warcraft/_forever_/WowGoldSync/install-agent.sh"
   ```

   It says whether it found the token from step 4.
2. In game: enable **Goblin Ledger** on the AddOns screen at character select (Auctionator stays on). On the Priest:
   visit the auction house once, open Cooking once, stay logged in about a minute (Goblin Ledger asks the game for the
   names of Forever's new items), then `/reload`. On the Mage: open Tailoring once, then log out. Opening a
   profession window is what syncs its known recipes; the sync uploads within seconds.

## 6. Discord bot (two-way): steer from your phone

The webhook from step 2 only talks. This bot, Nixxle, also listens: you type `status`, `wagers`, `accept 01`, or
tap ✅/❌ on its cards (docs/DISCORD.md). About 10 minutes, works from a phone browser too.

1. Go to https://discord.com/developers/applications → **New Application**, name it `Nixxle`, agree, **Create**.
2. **Bot** tab: under **Privileged Gateway Intents** turn on **Message Content Intent** (without it Discord hides
   what you type from the bot) → **Save Changes**. Then **Reset Token** → **Copy**. Paste it straight into a new
   repository secret named `DISCORD_BOT_TOKEN` (GitHub → poetac/wowgold → Settings → Secrets and variables →
   Actions). Never paste it anywhere else, including chat.
3. **OAuth2 → URL Generator**: tick the scope **bot**, then the permissions **View Channels**, **Send Messages**,
   **Read Message History**, **Add Reactions**, **Embed Links**. Open the generated URL, pick your server, **Authorize**.
4. In Discord: **User Settings → Advanced → Developer Mode** on. Then:
   - right-click (on a phone: long-press) the channel from step 2 → **Copy Channel ID** → secret `DISCORD_CHANNEL_ID`;
   - right-click your own name → **Copy User ID** → secret `DISCORD_OWNER_ID` (only this user can change things).
5. Wait up to ~10 minutes: Nixxle says hello in the channel. Type `help`.

## Check it works

- **Actions** tab: the `collect` workflow runs every 20 minutes and should turn green within an hour.
- Discord gets a morning plan at 7:00 Phoenix time and alerts when something unusual happens. With step 6,
  Nixxle answers `status` within ~10 minutes (the `discord` workflow in the Actions tab runs every ~5 minutes).
- In game: `/gl` opens the Quest Log; item tooltips show forecast and your bet targets (and how Auctionator's latest
  scan compares with the market). At the auction house, Auctionator's Shopping tab has a list **Goblin Ledger buys**
  with today's buys and max prices; Goblin Ledger replaces that list on every visit, so keep your own items in other
  lists. `/gl list` rebuilds it by hand.
- Keep scanning with Auctionator as you do now: its history is the toolkit's data until the Blizzard API secrets
  exist, and the sync uploads it every 6 hours (Auctionator itself forgets prices after 21 days).
