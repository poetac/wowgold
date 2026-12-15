# The private sync repository (optional)

Until this is set up, the Mac sync uploads your SavedVariables (`WowGold.lua`, `WowGoldScout.lua`, `Accountant_Classic.lua`) to the public
repository's `data` branch and your `Auctionator.lua` to its public `sync-auctionator` release, with one token that
can write the public repository. That token is the weak spot: whoever steals it can push code to `main`, and that
code runs in Actions with the Blizzard and Discord secrets. And those files are public: your bags, gold, ledger,
posting history and shopping lists.

With the private sync repository:
- uploads go to a **private** repository, `poetac/wowgold-sync`, that holds nothing else;
- the Mac's upload token can write **only that repository**; a second token on the Mac can only **start** the
  public repository's workflows (Actions: write), which can't change code or read secrets;
- the collect workflow reads the uploads with a **read-only** token for the private repository, into a folder
  outside the data branch, so they are never committed to it. Uploads already on the data branch leave it on the
  first run after the switch, and the weekly squash drops them from its history.

A stolen Mac token then means a bad upload at worst, never your secrets. Nothing changes until you do steps 1-4:
without the repository variable `SYNC_REPO` everything works as before.

What stays public: what the pipeline derives from the uploads (the plan, wagers, `ledger/inventory.json` on the
data branch, which names your characters). That is a separate decision.

## Setting it up (about 15 minutes)

1. **The repository.** github.com > New repository: owner `poetac`, name `wowgold-sync`, **Private**, tick **Add a
   README file** (the uploads need a `main` branch to land on). Nothing else.
2. **The upload token (Mac).** Settings > Developer settings > Personal access tokens > Fine-grained tokens >
   Generate new token: name `wowgold-sync`, expiration 90 days, Repository access: Only select repositories >
   `poetac/wowgold-sync`, Repository permissions: **Contents: Read and write**. In Terminal (paste it when asked;
   this replaces the old one in your Keychain):
   ```bash
   security add-generic-password -U -s wowgold-sync -a github -w
   ```
3. **The start token (Mac).** Another fine-grained token: name `wowgold-dispatch`, expiration 90 days, only
   `poetac/wowgold`, Repository permissions: **Actions: Read and write**, nothing else.
   ```bash
   security add-generic-password -U -s wowgold-dispatch -a github -w
   ```
4. **The read token (GitHub).** A third fine-grained token: name `wowgold-sync-read`, expiration 1 year (you'll get
   an email before it ends), only `poetac/wowgold-sync`, **Contents: Read-only**. In `poetac/wowgold`: Settings >
   Secrets and variables > Actions > **Secrets** > New repository secret `SYNC_READ_TOKEN` = that token; then the
   **Variables** tab > New repository variable `SYNC_REPO` = `poetac/wowgold-sync`.
5. **Point the Mac at it.** From the repository folder:
   ```bash
   SYNC_REPO=poetac/wowgold-sync bash mac/install.sh
   ```
   (It remembers the setting; later re-installs keep it.)
6. **Check.** After your next `/reload`, `poetac/wowgold-sync` has `sync/<alias>/WowGold.lua`, and the next collect
   run's log shows "moved: ..." in the step "Fetch the owner's uploads from the private sync repository".
7. **Clean up** once that worked:
   - delete the old token that could write `poetac/wowgold` (Settings > Developer settings > Fine-grained tokens);
   - delete the release `sync-auctionator` in `poetac/wowgold` (Releases > sync-auctionator > Delete), now that the
     Auctionator file goes to the private repository's own release;
   - optionally delete the older `backup-YYYY-MM` releases: their bundles hold the uploads as they were on the
     data branch.

## If something goes wrong
- The step fails with "SYNC_REPO is set but the secret SYNC_READ_TOKEN is not": step 4's secret is missing. The run
  goes on and reads uploads from the data branch as before.
- The Mac log (`WowGoldSync/sync.log`) says `upload ... failed: HTTP 404`: the upload token can't see
  `poetac/wowgold-sync` (step 2), or the repository has no README (step 1). `HTTP 403` on `collect-tick`: the start
  token is missing Actions: write (step 3).
- Until the Mac's first upload lands in the private repository, the run keeps reading the data branch's copies.
- To go back: delete the variable `SYNC_REPO`, remove the line `SYNC_REPO=...` from `WowGoldSync/config`, and run
  `bash mac/install.sh` again.
