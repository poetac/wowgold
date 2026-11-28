# Setup (one time, about 15 minutes)

Four things only you can do, because they create credentials. Nothing here costs money.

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
2. Name `wowgold-sync`, expiration 1 year, **Repository access: Only select repositories → poetac/wowgold**,
   **Permissions → Repository → Contents: Read and write**. Generate and copy it.
3. On your Mac, open Terminal and run this, then paste the token when it asks (twice; nothing shows as you paste).
   It goes into your login Keychain, not into any file or your shell history:

   ```bash
   security add-generic-password -U -s wowgold-sync -a github -w
   ```

## 5. Addon + sync

The addon and the sync files are already in your WoW folder (Claude put them there through the desktop app;
by hand: see `mac/README.md`). Two steps left:

1. In Terminal, start the background sync (once; safe to re-run):

   ```bash
   bash "/Applications/World of Warcraft/_forever_/WowGoldSync/install-agent.sh"
   ```

   It says whether it found the token from step 4.
2. In game: enable **WowGold** on the AddOns screen at character select (Auctionator stays on). On the Priest:
   visit the auction house once, open Cooking once, stay logged in about a minute (WowGold asks the game for the
   names of Forever's new items), then `/reload`. On the Mage: open Tailoring once, then log out. Opening a
   profession window is what syncs its known recipes; the sync uploads within seconds.

## Check it works

- **Actions** tab: the `collect` workflow runs every 20 minutes and should turn green within an hour.
- Discord gets a morning plan at 7:00 Phoenix time and alerts when something unusual happens.
- In game: `/wg` opens the plan; item tooltips show forecast and your bet targets (and how Auctionator's latest scan
  compares with the market). At the auction house, Auctionator's Shopping tab has a list **WowGold buys** with
  today's buys and max prices; WowGold replaces that list on every visit, so keep your own items in other lists.
  `/wg list` rebuilds it by hand.
- Keep scanning with Auctionator as you do now: its history is the toolkit's data until the Blizzard API secrets
  exist, and the sync uploads it every 6 hours (Auctionator itself forgets prices after 21 days).
