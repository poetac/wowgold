# 11: The play side: interface, macros, addons and technique (healing priest and Shadow priest, Forever)

Read Dec 25, 2026 by research agent 11. Grades as in the README: **T** Forever tooltip, **A** Blizzard post (A-copy =
quoted by a guide), **B** Forever guide, unchecked, **C** one site, a comment, or a page written before the beta,
**OWN** his records. **STD** = standard macro syntax of the shared WoW client that I wrote from my own knowledge and
that no Forever page I read shows; it is *unverified in Forever* until he presses it.

**Coverage limit.** The shared fetch budget ran out after 17 page reads (5 refusals after waiting). Read in full: Icy
Veins' two addon news pieces, kami-labs' restriction article and its macro page, RankedBoost's healing-addon,
raid-addon and Holy macro pages, Method's Shadow macro page and UI page, Timesaver's priest macro page,
ConquestCapped's addon page, the wiki's TOC page, HealKit's CurseForge page. **Not read** (site error or budget):
Method's Holy and Discipline "interface, addons and macros" pages, ConquestCapped's Holy rotation page, the
CurseForge pages of Clique, VuhDo, Grid2, Decursive, DBM, Full Mana Forever, ThreatClassic2; no Blizzard post was
opened directly (Blizzard's words below are quotes inside guides). No macro below was pressed in his client.

---

## 1. What Forever's client allows

### 1.1 The single biggest fact: Forever runs the modern client with Midnight's addon restrictions
| Fact | Source | Grade |
|---|---|---|
| Interface number **16001** (test realm 16002); TOC suffix `_Forever` (also `_Camelot`); install folder `World of Warcraft/_forever_/Interface/AddOns`; CurseForge game version 1.60.1 | https://warcraft.wiki.gg/wiki/TOC_format ; https://conquestcapped.com/guides/wow-forever/wow-forever-addons/ (Nov 14); our addon | B + OWN |
| Blizzard: addons "will be a part of the Forever experience", with "the same API restrictions introduced with Midnight". Blizzard on the WoW UI Discord: "WoW Forever shares Mainline WoW's UI architecture, including the vast majority of APIs available in 12.1.5." | https://www.icy-veins.com/wow-forever/news/addons-in-wow-forever-blizzard-devs-just-addressed-the-big-question/ (Sep 17) | A-copy |
| No lighter version for Forever; restrictions are kept in step with retail (a retail change reaches Forever a patch later) | https://kami-labs.fr/en/wow-classic/wow-forever-addons-restreints-comme-sur-midnight/ (Sep 16, relaying a Warcraft Tavern interview with Hazzikostas and Longdale, Sep 14) | C (relay) |
| The rule behind it: "displaying information is allowed. Telling the player what to do with it is not." | same, quoting Blizzard's "Combat Philosophy and Addon Disarmament in Midnight" (Nov 13, 2025) | A-copy |
| **The combat log is closed to addons.** In combat, health, aura and cooldown numbers are "secret": an addon may draw the bar or icon the game hands it but cannot read the number or calculate with it. In instances other players' casts and enemy names/ids are hidden, and addons cannot /say or /yell. The open world has almost no limits; out of combat everything is readable. | ConquestCapped addons (Nov 14); RankedBoost healing addons (Nov 10) https://rankedboost.com/world-of-warcraft/forever/addons/healing/ ; HealKit's own page ("Forever hides combat numbers from every addon") https://www.curseforge.com/wow/addons/healkit | B, three agree |
| **No WeakAuras.** Forks exist (ForeverAuras, Musca Auras, EverAuras); they share a folder name, so install one only; combat-log triggers never fire | Icy Veins Oct 30 https://www.icy-veins.com/wow-forever/news/no-weakauras-in-wow-forever-heres-what-to-use-instead/ ; ConquestCapped; Method Shadow page (Dec 4, recommends "Forever Auras") https://www.method.gg/wow-forever/class-guides/shadow-priest/interface-addons-and-macros | B |

What this means for a healer, concretely (B, RankedBoost and HealKit):
- **Still works in combat:** health bars, incoming-heal bars, range fading, aggro glow, his own HoT icons, dispellable
  debuffs **by type** (Magic, Disease), click casting, mouseover keys, a five-second-rule timer counted from his own casts.
- **Cannot exist in Forever:** sorting frames by lowest health, "X is below 40%" alerts, overheal percentages, a list
  of each debuff by name, an addon that picks the rank for the size of the hole, an addon that announces in /say,
  Recount-style log readers, and any Classic addon without a Forever file.
- So Classic's healer toolkit (HealComm, LibClassicDurations, Decursive's live list, NugRunning, combat-log
  Weakened Soul trackers) is **not** something to assume. The skill that replaces it is reading the default bars.

### 1.2 Built into the client (no addon needed)
| Feature | Where | Source | Grade |
|---|---|---|---|
| **Click casting** on unit frames | Key Bindings > Click Casting | Icy Veins Oct 30; ConquestCapped ("built-in raid frames with click casting"); README notes 01 (Warcraft Tavern) | B, three agree |
| **Mouseover cast and self-cast keys** (separate modifier keys for "cast on mouseover" and "cast on self"); Focus Target binds | Options > Combat | Method UI page (Sep 30) https://www.method.gg/wow-forever/understanding-wow-forevers-ui | B (beta-era page) |
| Raid frames (class colours, power bars) | Options > Interface; layout in Edit Mode (Escape menu) | Method UI page; Icy Veins Oct 30 | B |
| Health and mana as numbers on his own frames | Options > Interface (default: none) | Method UI page | B |
| **Cooldown Manager** (`/cdm` to choose spells; tracks cooldowns and his buffs, also trinkets and potions; off by default) | Options > Advanced Options, then Edit Mode | Icy Veins Oct 30 | B |
| Damage/healing meter, swing timer | Options > Advanced Options | Icy Veins; Method UI page | B |
| Aggro display, nameplate debuff options, friendly nameplates | Options > Nameplates | Method UI page; RankedBoost raid addons | B |
| Equipment Manager (gear sets for Holy and Shadow) | character panel | Method UI page | B |
| Group Finder | - | RankedBoost raid addons | B |
| Boss warnings / timeline built in | **unknown in Forever** (shown for retail; not in any Forever page read) | - | - |
| Cast bar latency segment, spell queue window setting, "cast on key down" | **unknown in Forever**: no page read covers them | - | - |

### 1.3 Macros in this client
| Construct | Seen in a Forever guide? | Grade |
|---|---|---|
| `#showtooltip`, `/cast [@mouseover,help,nodead][] Spell`, `[@player]` fallback, `[mod:shift]`, `[mod:ctrl]`, `[harm]` | Timesaver (Dec 16, patch 1.60.1) https://timesaver.gg/guides/wow-forever/priest/macros ; Method Shadow (Dec 4); RankedBoost (Dec 8) https://rankedboost.com/world-of-warcraft/forever/macros/priest/holy/ | B, three agree |
| `[@focus,...]`, `/focus` | Timesaver, RankedBoost | B |
| `/stopcasting` in front of an instant | Timesaver (Fade, Psychic Scream, Silence), RankedBoost (Holy Nova) | B |
| `/cancelaura Shadowform` in front of a heal | Timesaver | B |
| `/use 13`, `/use 14` (trinkets) chained with Inner Focus and a heal in one press | Timesaver | B |
| A fixed lower rank in a macro (Greater Heal top rank, Rank 1 with Ctrl) | RankedBoost describes it; I could not see the exact text. HealKit, NeoHeal, Lifesworn, SnapHeal also pin ranks per click | B for "possible", exact spelling **unknown** |
| 255-character limit per macro | Timesaver | B |
| `/castsequence reset=`, `/cast !Shoot`, `/stopmacro [channeling]`, `/startattack` | only kami-labs' macro page, last modified Sep 29 (before the beta: a template, not a test) https://kami-labs.fr/en/macros-wow-forever/?classe=priest | C |
| `@cursor` (only matters for ground-targeted spells; a priest has none worth it), `[known:]`, `/use <bag item name>`, `/cancelaura` of other buffs | not in any Forever page read | STD |
| An out-of-range mouseover makes the cast fail rather than fall through to the target | Timesaver | B |
| A macro cannot read health, mana, buffs or cooldowns (so no "only below 20%" line can exist) | property of the macro language in every client; nothing in Forever says otherwise | STD |

No Forever-only macro restriction was announced in anything I read. Blizzard's limits are on what addons read, not on
macro conditionals. **Unknown in Forever:** whether Inner Focus, trinkets and potions are off the global cooldown
(Timesaver's one-press Inner Focus macro implies yes, B).

**How to get a rank into a macro without guessing the spelling (STD, safe):** open the macro, open the spellbook,
show all ranks, and Shift-click the rank: the client writes the exact name itself.

### 1.4 What this means for our own addon (Goblin Ledger)
In combat it cannot read health, mana or the combat log either, and cannot speak in instances. Bags, gold, buffs
out of combat, XP and the character sheet are unaffected. A consumable check (section 2, last row) is a display-only
feature that fits both Blizzard's rule and the owner's.

---

## 2. Addons

He has no healer addon installed (survey of Dec 14: Auctionator, RestedXP, Accountant Classic, DungeonJournal,
WhatsTraining, Scrap, BetterFishing, Fishbringer, RareScanner, IRememberYou; `/mnt/project-files/WoW_Addon_Data_Survey.md`, OWN).
"Forever file" = the source says a Forever build exists; none was run by us.

| Need | Addon | Where | Forever file? | Why it matters / limits | Grade |
|---|---|---|---|---|---|
| **Raid frames + click casting, all in one** | **HealKit** (made for Forever) | https://www.curseforge.com/wow/addons/healkit | **Yes: 1.29.0, Dec 23, 2026, game 1.60.1; 1.8 M downloads** (read on its page) | Clicks on left/middle/right/4/5 with Shift, Ctrl, Alt **or Cmd** (Mac); **each binding is "highest rank" or a pinned rank** (the downranking helper); incoming heals in green; overheal in colour steps; his own Renew shown, other priests' fainter; dispellable debuffs glow by type; range fade; aggro glow. Does not mention Weakened Soul or Prayer of Mending | B (its own page) |
| same, older names | VuhDo; HealBot Continued; Grid2 (+Clique); Aptechka (+Clique); DandersFrames; SnapHeal; NeoHeal; Lifesworn; URF Forever | curseforge.com/wow/addons/vuhdo, /heal-bot-continued, /grid2, /aptechka, /danders-frames, /snapheal, /neoheal, /lifesworn, /urf-forever | Yes for all (RankedBoost, checked Nov 9) | VuhDo: set the game's Self Cast Key to None if Alt-clicks are bound. Grid2: its raid-debuff module was removed (addons cannot track each debuff). HealBot: "works with caveats" (ConquestCapped) | B |
| not available | **Cell** | curseforge.com/wow/addons/cell | **No** (newest file Jan 2026, as of Nov 9) | do not install a Classic build | B |
| Click casting on the default frames | **Built in** (Key Bindings > Click Casting); **Clique** | https://www.curseforge.com/wow/addons/clique | Clique: "Ready, full release since Nov" (ConquestCapped); RankedBoost's table is unclear | Clique adds per-spec profiles; bindings cannot change in combat | B |
| Incoming heal prediction | in HealKit / HealBot / the default frames (drawn by the game) | - | - | An addon can show the bar; it cannot read the number | B |
| Cast bar with latency | **unknown**: no Forever source read names one (Quartz status unknown) | - | - | Use the default bar; cancel by eye (4.1) | - |
| Downranking helper | HealKit / NeoHeal / Lifesworn / SnapHeal pinned ranks; search listings also show "MaxRank", "Rankle" (names only, not read) | CurseForge | Yes (first four) | Nothing can choose the rank for him: he binds 2-3 ranks and chooses | B / C |
| Weakened Soul, Renew, Prayer of Mending, Fear Ward, Inner Fire | **Cooldown Manager** (`/cdm`) for his cooldowns and his own buffs (Inner Focus, Fear Ward, Prayer of Mending cooldown, Dark Sacrifice, Cannibalize, trinkets, potions); **the default raid frame / HealKit** for his Renew and for debuffs on others | built in | - | Whether Weakened Soul shows on raid frames by default, and whether Inner Fire's charges show as a stack number, are **unknown: look in game**. A WeakAuras fork (ForeverAuras) can show his own buffs with the "modern aura trigger" only | B |
| Threat | **ThreatClassic2** (separate Forever file); built-in Aggro Display; Forever Meter has a threat mode; "Forever Threat" | curseforge.com/wow/addons/threatclassic2, /forever-meter | Yes | ThreatClassic2 has no healer mode. For a healer the frame's aggro glow plus Fade is the practical tool | B |
| Boss mods | **Deadly Boss Mods + DBM Dungeons**; BigWigs | curseforge.com/wow/addons/deadly-boss-mods, /deadly-boss-mods-dbm-dungeons, /big-wigs | Yes | **Sources conflict:** ConquestCapped (Nov 14): Blizzard gives no encounter data, "no timers or cast announcements in dungeons and raids" (DBM's author). RankedBoost (Dec 10): DBM raid modules arrived Dec 10 for Hyjal and two Barrow Deeps bosses, BigWigs' Onyxia module Dec 9, DBM Dungeons gives cast warnings and pull countdowns. Newer source wins weakly: install it, expect gaps, learn fights from a written guide | B, conflict |
| Five-second rule and mana ticks | **Full Mana Forever** (counts the five seconds from his own casts; shows live regeneration because mana is hidden from addons in combat) | https://www.curseforge.com/wow/addons/full-mana-forever | Yes (RankedBoost) | The one tool that teaches the rhythm of 4.3. Search listings also show FiveSecondRule, Forever Mana Regen Tick, Mana Tick Tracker Plus, Simple Mana Rule, Wand Tracker Ultimate (names only, not read) | B / C |
| Dispel helper | **Decursive** | https://www.curseforge.com/wow/addons/decursive | Yes | Shows afflictions he can remove; its full alert list only works out of combat; no addon can name each debuff. A frame glow by type (HealKit or default) plus a mouseover Dispel key does the same job | B |
| Meters | Details! (reads the game's own meter; no overhealing data); the built-in meter | curseforge.com/wow/addons/details | Yes | Recount has no Forever file. **Overhealing cannot be measured by any addon**, so cancel-casting is trained by feel | B |
| Consumable / buff reminders | Method Raid Tools (ready-check food and flask); ForeverBuffChecker; Shieldwall | curseforge.com/wow/addons/method-raid-tools, /foreverbuffchecker, /shieldwall | Files dated Oct 13 and Oct 16 (before launch); Shieldwall untested in raids | Raid leaders use these; for himself a line in our own addon ("Holy kit: Mageblood missing, oil 8 min left", read out of combat) is the better fit | B |
| Nameplates (Shadow: his DoTs on the mob) | default nameplate debuff options; Plater | curseforge.com/wow/addons/plater-nameplates | Yes (ConquestCapped) | Method's Shadow author uses only the Cooldown Manager with edited filters and nameplate debuffs | B |
| Bug catcher | BugSack + BugGrabber | CurseForge | listed | shows which addon throws errors after a patch | B |

**Do not install** (owner's rule 3, even where Blizzard allows it): "Forever Fishing: fishing automation"
(ConquestCapped's list) and the automatic parts of Leatrix Plus (auto-sell, auto-repair, auto-accept: Method calls
them "automation settings"). These act without a click; they are his call, not a recommendation.

**Mac and PC.** Key bindings and macros can be kept on Blizzard's servers (the client's settings sync, STD: check
that a macro made on the Mac shows on the PC); addon settings live in `WTF/.../SavedVariables` on each machine and
must be set up twice or copied. Bind clicks with **Shift and Alt only**: Ctrl-click is a right-click on many Mac
setups and Cmd does not exist on the PC (my reasoning, not a source).

---

## 3. Macros

Every macro is one press, one cast (or one cast with off-global-cooldown riders, marked **R**; the client's own
macro system allows riders, and whether they fit "one key press, one action" is the owner's call: each has a
plain two-key alternative). Grade B = the construct is shown in a Forever guide; STD = written from the shared
client's syntax, unverified. `[]` at the end means "my target, or myself if self-cast is on".

### 3.1 Healing (Holy, and the hybrid)
The pattern (B, Timesaver and Method): mouseover first, then target, then self.
```
#showtooltip Flash Heal
/cast [@mouseover,help,nodead][help,nodead][@player] Flash Heal
```
Copy it for **Greater Heal, Renew, Power Word: Shield, Prayer of Mending, Heal, Penance**. (`[help,nodead]` as the
middle step is STD; Method's own version is `[@mouseover,help,nodead][@player]`.) With HealKit or built-in click
casting he needs none of these: the click is the mouseover.

**Two ranks on one key** (B that it works; the rank text must be Shift-clicked from the spellbook, see 1.3):
```
#showtooltip
/cast [mod:shift,@mouseover,help,nodead][mod:shift] <Shift-click Greater Heal rank 1 here>
/cast [nomod,@mouseover,help,nodead][nomod] Greater Heal
```
**Depends on unverified Forever behaviour:** the exact rank text; which rank is worth pinning (rank 1, learned at 40,
keeps 85% of spell power at 60 on the community curve, C; at 53 every Greater Heal and Flash Heal rank he owns is whole).

**Cancel key for Greater Heal sniping** (B: `/stopcasting` is used in Forever macros; Escape and a step do the same):
```
/stopcasting
```
Put it on a key under a resting finger. Do **not** put `/stopcasting` at the top of the Greater Heal macro (a second
press would cancel his own cast). Do put it at the top of the emergency instants:
```
#showtooltip Power Word: Shield
/stopcasting
/cast [@mouseover,help,nodead][help,nodead][@player] Power Word: Shield
```
and the same for Fade (`/stopcasting` then `/cast Fade`; Timesaver, B) and Psychic Scream.

**Inner Focus pairings (R).** Timesaver's form, B:
```
#showtooltip Prayer of Healing
/cast Inner Focus
/cast Prayer of Healing
```
and the single-target form `/cast Inner Focus` then `/cast [@mouseover,help,nodead][help,nodead][@player] Greater Heal`.
Prayer of Healing heals the **target's** party (A), so in a raid target or hover a member of the hurt group; in a
5-man any target works. **Unverified:** that Inner Focus is off the global cooldown (if not, the first press gives
Inner Focus and the second the heal: still safe); Inner Focus's cooldown in Forever (not on any page read).
Two-key alternative: Inner Focus on its own key.

**Power Infusion** (Timesaver, B; only if he ever takes 31 Discipline; since Dec 15 it always lands on him too, A):
```
#showtooltip Power Infusion
/cast [mod:shift,@player][@mouseover,help,nodead][] Power Infusion
```

**Fear Ward on the tank** (mouseover, else focus, else target; Shift = himself). First two brackets B (Timesaver), the focus step STD:
```
#showtooltip Fear Ward
/cast [mod:shift,@player][@mouseover,help,nodead][@focus,help,nodead][] Fear Ward
```
Set the tank as focus before the pull: target the tank, `/focus` (B). 3-minute cooldown, lasts 3 minutes (A).

**Dispel and disease on mouseover** (Timesaver, B):
```
#showtooltip Dispel Magic
/cast [mod:shift,@player][@mouseover,exists,nodead][] Dispel Magic
```
```
#showtooltip Abolish Disease
/cast [mod:shift,@player][@mouseover,help,nodead][] Abolish Disease
```
(`exists` instead of `help` lets the same key strip a buff from an enemy under the cursor.) Cure and Abolish Disease
keep Shadowform (Nov 2 notes, A-copy).

**Trinkets** (B: `/use 13`, `/use 14` are the two trinket slots):
```
#showtooltip
/use 13
```
One key each. When he gets Second Wind (630 mana over 10 s, T) give it its own key and press it as soon as 630 mana
are missing. Whether his Guard Captain trinkets have a use effect: not read.

**Mana potion key** (STD: `/use <item name>` skips names he does not carry; all potions share one 2-minute cooldown, T):
```
#showtooltip
/use Major Mana Potion
/use Superior Mana Potion
/use Greater Mana Potion
```
The first one found fires and starts the shared cooldown, so the lines below it fail silently: one potion per press.
**Unverified:** the silent fall-through to the next line in this client.

**Rune key** (STD; Dark/Demonic Rune, Night Dragon's Breath, Whipper Root Tuber and Healthstone share a second
cooldown, T for each, B for the grouping): free items first.
```
#showtooltip
/use Night Dragon's Breath
/use Demonic Rune
/use Dark Rune
```
A rune costs 600-1,000 health (T): never under 50% health, and not in the same second as Dark Sacrifice.
Keep potion and rune on two keys. They can be stacked into one press (two different cooldowns, items are probably
off the global cooldown) but that spends a rune every time a potion is wanted, at 1g 40s each.

**Wand** (kami-labs, C, pre-beta; STD): the `!` keeps the wand going if pressed twice.
```
#showtooltip Shoot
/cast !Shoot
```
Stop it with the cancel key above, or by pressing any heal (a cast replaces the wand). **Unverified:** that `!Shoot`
behaves as a non-toggling start in this client; if a second press stops the wand, the `!` is not honoured.

**Will of the Forsaken** (removes charm, fear and sleep, 2-minute cooldown, no immunity afterwards, T): a bare
`/cast Will of the Forsaken` on a key he can reach while feared. Not a macro with anything else: it must be
pressable alone the instant a fear lands.

### 3.2 Shadow
**Opener set** (three keys, not one sequence; a cast sequence is C in Forever and gains nothing):
```
#showtooltip Power Word: Shield
/cast [@player] Power Word: Shield
```
```
#showtooltip Mind Blast
/cast [harm,nodead] Mind Blast
```
```
#showtooltip Shadow Word: Pain
/cast [@mouseover,harm,nodead][] Shadow Word: Pain
```
(the last is Timesaver's, B: it paints Pain on a second mob without changing target). Devouring Plague likewise.

**Mind Flay that cannot clip itself** (each tick is stronger than the last, T, so a second press that restarts the
channel loses the best tick). C (kami-labs) + STD:
```
#showtooltip Mind Flay
/stopmacro [channeling:Mind Flay]
/cast Mind Flay
```
**Unverified:** `[channeling:Name]` in this client. If it fails, the bare spell and discipline.

**Shadow Word: Death only as a finisher.** No macro can read the target's health, so the guard has to be the hand.
Put it behind a modifier so a stray press does nothing (STD):
```
#showtooltip Shadow Word: Death
/cast [mod:shift,harm,nodead] Shadow Word: Death
```
If the target lives he loses 30% of his maximum health (A-copy); under 20% target health Early Demise adds 30% crit
(T). Rule of thumb: press it only when the health bar is a sliver and a wand shot would also nearly do it.

**Emergency heal out of Shadowform** (Timesaver, B):
```
#showtooltip Flash Heal
/cancelaura Shadowform
/cast [@mouseover,help,nodead][@player] Flash Heal
```
and back in with plain Shadowform on its own key (it costs mana and a global cooldown, so leave form only when a
Shield, a potion or a bandage will not do). **Unknown in Forever:** whether Power Word: Shield and Renew can be cast
in Shadowform (the tooltip says "no healing spells"; test both). Fear Ward and disease cures do not drop the form (A-copy).

**Cannibalize after the kill** (7% health and mana every 2 s for 10 s, 2-minute cooldown, humanoid or undead corpse
within 5 yards, T). A bare key:
```
#showtooltip Cannibalize
/cast Cannibalize
```
Loot first only if the corpse despawns on loot (unknown); otherwise Cannibalize first while the wand's kill is still
warm and loot when the channel ends. **Unknown:** whether it works in Shadowform (README check 6) and whether damage
interrupts the channel.

**Dark Sacrifice with food and drink** (1,640 health over 15 s for 1,640 + Spirit mana, 10-minute cooldown, T):
out of combat, when both bars are low and Cannibalize is down. One key each is the safe form: Dark Sacrifice, then sit
and eat. A rider version (R, STD):
```
#showtooltip Dark Sacrifice
/cast Dark Sacrifice
/use Spotted Yellowtail
```
The food heals what the sacrifice burns, so the 15 seconds give about 1,640 + Spirit mana for nothing, and he does
not need the drink. **Unverified:** that the health drain does not break eating (in Classic only being hit does), and
that food can be used in the same press. Sage's Tea and smoothies are drinks, so they refill mana, not the health
the sacrifice burns: pair it with food, not tea.

### 3.3 Small utility
- Buff key (Timesaver, B): `/cast [mod:shift] Divine Spirit; [mod:alt] Shadow Protection; Power Word: Fortitude` (with `#showtooltip`).
- Inner Fire has charges (20, T): a plain key, and track it in the Cooldown Manager.
- Target-of-target is off by default (Options > Combat, B): turn it on so he sees who the boss is hitting.

---

## 4. Technique

### 4.1 Cast cancelling and pre-casting (B: Method, Icy Veins, ConquestCapped; Warcraft Tavern's mage guide disagrees on when the five seconds start)
- Start Greater Heal on the tank **before** the damage; at about 80% of the bar decide: if the heal would land on a
  full tank, press the cancel key and start again. A cancelled cast costs no mana and (B, contested) does not restart
  the five-second clock.
- What he can no longer do (1.1): read an overheal number afterwards. So practise with the incoming-heal bar: cancel
  when his own green bar would run past the end of the health bar.
- The cost of never cancelling, on guide numbers (B, RankedBoost: Greater Heal rank 5 costs 710, rank 1 370; unchecked
  tooltips): one fully wasted top-rank Greater Heal is 710 mana, a Major Mana Potion's worth every three.
- Pre-cast on the pull: Prayer of Mending about 2 s before the tank is hit (Method, B) if his Holy build has it.

### 4.2 The five-second rule with Meditation at 50%: what it is really worth (my arithmetic on B formulas)
Regeneration per 2-second tick: 12.5 + Spirit/4 when 5 s have passed without spending mana, half of that while
casting (Meditation 3/3, T for the 50%; the formula is B and fits one measurement). At 250 Spirit: 75 a tick
resting, 37.5 casting.
- A deliberate pause is weak: 5 s of standing still buys nothing extra (the clock is still running), and each
  further 2 s buys **+37.5 mana**. Ten seconds of not healing gains about 94 mana, a quarter of one Flash Heal. In
  Classic the same pause was worth six times more, which is why guides still preach it. **Do not stop healing to
  "get out of the five-second rule".**
- What is worth doing instead: (a) cancel instead of overheal (4.1); (b) Inner Focus on the most expensive cast
  (free, and B: it does not restart the clock); (c) when a lull comes anyway, wand rather than throw a Renew "to be
  useful": the Renew restarts the clock for 5 s (about 94 mana lost) on top of its own cost.
- mp5 from items and Mageblood never pauses (B), which is why Lesser Mageblood at 3.5s is the best value he has.
- **Check in game** with Full Mana Forever: do ticks double 5 s after the last *completed* cast, and does a cancelled cast leave them alone?

### 4.3 Rank selection
- At 53 (and at 60 for Greater Heal ranks learned at 46+ and Flash Heal ranks learned at 44+) every rank he would use
  keeps full spell power on the community curve (C). Heal rank 4 (learned 34) keeps about 55% at 60 and Heal rank 2
  about nothing: Method's "Heal rank 2/4" advice is Classic habit (notes 01).
- Practical set of four: **Flash Heal top rank** (fast, and Holy Binding heals him), **Greater Heal top rank** (big
  holes, cancelable), **Greater Heal lowest whole rank** (tank filler), **Renew top rank**. More ranks than that is
  more keys than the mana is worth: guide numbers put healing per mana of all Greater Heal ranks within 3% of each
  other at 500 healing (RankedBoost, B, no Forever penalty applied), so a low rank saves mana only by not overhealing.

### 4.4 Litany of Light (2/2: a heal different from the last refunds 10% of its base cost; B, Method)
- Pattern on a tank: Greater Heal, Flash Heal, Greater Heal, Renew (when it runs out), Greater Heal, Flash Heal. In a
  party: Flash on A, Greater on the tank, Flash on B is free alternation.
- Value: 10% of 710 is 71 mana a Greater Heal, 38 a Flash Heal: about 100 mana per pair, **more than a ten-second
  pause gives** (4.2). Never cast the same heal twice in a row when another would do.
- **Unknown in Forever:** whether Renew, Shield, Prayer of Mending or a different *rank* of the same spell counts as
  "different"; whether a cancelled cast counts as the last heal. One evening with the mana bar settles it (README check 4).

### 4.5 Holy Binding (passive, B: a Flash Heal on someone else heals him for half, no threat)
- It is his answer to raid-wide damage and to his own costs: Dark Sacrifice (1,640 health) and a Dark Rune (up to
  1,000) are paid back by four or five Flash Heals he was casting anyway. So: **Dark Sacrifice, then Flash Heals**, never Greater Heals, for the next 15 s.
- It does not trigger when he targets himself: when he and another are both hurt, heal the other.

### 4.6 Prayer of Mending (10 s cooldown, 30 s, 5 jumps, A-local; only with 31+ points in Holy)
- On the tank before the pull, again on cooldown; in a 5-man every bounce stays in the party (Method, B).
- **Unknown:** whether a second cast replaces the first, and whether its heal counts for Litany.

### 4.7 Shield and rage tanks
- Method skips Improved Shield and Soul Warding in the raid build "so tanks keep maximum aggro" (B): the claim is
  that absorbed damage gives a warrior no rage. **Unverified in Forever.**
- Until tested: no Shield on a warrior or bear on the pull; Shield when the tank already has threat and is spiking, on
  himself when he pulls healing aggro (then Fade), on a caster taking pushback, and freely on paladin tanks.
- Weakened Soul's length in Forever: not found. Read it off the debuff.

### 4.8 When to wand
Whenever no heal is needed for more than about 2 s, and always in the last seconds of a trash pack. It costs nothing,
does not restart the clock (B), and keeps the Spirit ticks at the full rate. A wand needs about half a second
standing still (C). Any heal key replaces it at once: there is no need to stop it first.

### 4.9 Mana cooldowns across a fight (ordered; T for each effect, the order is my arithmetic)
The rule for anything on a cooldown: **use it the moment the whole of it fits in the missing mana**, so the cooldown
restarts as early as possible.
1. **Inner Focus** before the pull on the first Greater Heal or Prayer of Healing (free cast; cooldown unknown: on cooldown thereafter).
2. **Dark Sacrifice** once about 2,000 mana are missing and the next 15 s look calm (1,640 + Spirit mana: the biggest single item, and free once Holy Binding or food repays the health). 10-minute cooldown: in a dungeon, about every other pull-set; in a raid, once a boss, early.
3. **Mana potion** when the deficit reaches the potion's top roll (900 Greater, 1,500 Superior, 2,250 Major): early enough that a second one fits in a fight longer than 2 minutes.
4. **Night Dragon's Breath** (free, 394-456 mana and health) or a **rune** (900-1,500 mana) on the other cooldown, health above half.
5. **Second Wind** (630 over 10 s) when he has it.
6. **Cannibalize in combat**: 35% of his mana and health in 10 s is larger than an average Major Mana Potion (1,800) from about 5,200 mana up. Needs a humanoid or undead corpse within 5 yards and 10 s without casting, so it fits trash packs and fights with adds (Blackrock Depths, Stratholme, Scholomance) when a second healer or a calm tank allows. **Unknown in Forever:** usable in combat at all, and whether a hit interrupts it. Test on a quest mob first.
7. Wand through every lull (4.8).
On a 5-minute boss at 250 Spirit this adds roughly: Dark Sacrifice 1,890 + two potions (Greater about 1,600, Major
about 3,600) + two breaths or runes (850-2,400) = **4,300 to 7,900 mana**, plus Litany (about 100 per pair of heals),
against about 5,600 from casting-rate Spirit regeneration (150 ticks of 37.5). The buttons roughly double what his
Spirit gives him in a fight, and the free ones (Dark Sacrifice, Night Dragon's Breath, Inner Focus) are a third of
that. This is the case for binding them now.

### 4.10 Dispel priority and positioning
- Order: what kills (a stun, fear or silence on the tank or on him; a heavy magic DoT), then crowd control on a
  damage dealer, then slows and minor DoTs when nothing needs a heal. Renew can beat dispelling a weak DoT (Icy Veins, B-).
- The frame can only tell him the **type** (1.1): learn per dungeon which Magic debuffs matter; no addon will list them.
- Stand at about 30 yards from the tank, in sight of the whole party, behind the mobs' backs when they cleave or
  breathe, away from other casters when a boss chains. Prayer of Healing's reach depends on Holy Reach (B).
- Fade at once when adds spawn or he sees the aggro glow on his own frame; Fear Ward on the tank before a fearing boss, Will of the Forsaken for himself (B).

### 4.11 Shadow questing
- **Pull:** Shield, Mind Blast, Shadow Word: Pain, (Devouring Plague on anything tough: it heals him, 24 s cooldown), Mind Flay to the end of every channel, wand to finish (README, B).
- **Wand the last 5 seconds of every mob** (my arithmetic, formula B): Spirit Tap doubles Spirit for 15 s and lets half
  of regeneration run while casting (T). At 200 Spirit a tick is 112.5 at the full rate and 56 at the casting rate. If
  the last 5 s of the kill were wand only, he is already past the five-second clock when the mob dies, so every tick
  until his next mana spend is at the full doubled rate instead of half: +56 mana per 2 s. Over the 6-8 s of looting
  and walking to the next mob that is about **170-225 mana a kill**; if he Cannibalizes or waits out the whole 15 s it
  is about 400 (790 instead of 394). If he casts until the mob dies, the first 5 s of Spirit Tap run at the half rate.
- **Chain inside Spirit Tap:** the next pull's first cast ends the full rate, so loot and walk first, cast second; the
  casting-rate half of doubled Spirit still equals his normal resting rate for the rest of the 15 s. Dark Inspiration
  (+15% Spirit for 10 s after Mind Blast or a full Mind Flay, T) stacks into the same window.
- **Two mobs:** Pain on both, Devouring Plague on the one that dies first so it jumps (T), Psychic Scream when both
  reach him, then finish the plagued one. Fear in the open, never near other camps.
- **Shadow Word: Death** only on a sliver (3.2). **Vampiric Embrace** on anything that lives longer than 15 s.
- **Leave Shadowform** only when Shield is on cooldown (Weakened Soul), Devouring Plague is down, and health is under
  about 35% with the mob above half: then Psychic Scream, cancel form, Flash Heal twice, re-enter. Otherwise finish the
  mob and Cannibalize: 35% health and mana in 10 s for nothing.
- **Between pulls:** Cannibalize on cooldown (every second or third humanoid/undead kill), Dark Sacrifice + food every
  10 minutes, drink only when both are down. On non-humanoid mobs (beasts, elementals) he has neither Cannibalize nor a reason to linger: carry more water there.
- **With the baby:** a mob at half health with Pain, Plague and Shield up dies to the wand alone. If he must walk away mid-pull, pressing Shoot and leaving is the safe exit; at camp, sit out of patrol paths rather than fight on.

---

## 5. Practice plan, 53 to 60 (about 18 days to Jan 12)

**Tonight, 20 minutes, no gold:**
1. Options > Combat: mouseover cast on, self-cast key, target of target. Options > Interface: raid frames with class colours and power bars; numbers on his own bars. Options > Advanced: Cooldown Manager on, `/cdm`: Inner Focus, Fear Ward, Dark Sacrifice, Cannibalize, Will of the Forsaken, Psychic Scream, potion; Inner Fire and Renew as buffs.
2. Decide: built-in click casting (nothing to install, same on both machines) or HealKit (pinned ranks per click, heal bars). Recommendation: **HealKit**, with left = Flash Heal, right = Greater Heal top, Shift-left = Renew, Shift-right = Greater Heal low rank, middle = Shield, Alt-left = Dispel Magic, Alt-right = Abolish Disease.
3. Keys: cancel (`/stopcasting`), Inner Focus, Fade, Fear Ward macro, potion, rune/breath, Dark Sacrifice, Cannibalize, Will of the Forsaken, wand, and Shadow Word: Death behind Shift.
4. Install Full Mana Forever and DBM + DBM Dungeons.

**Levels 53-55, questing in Shadow (every pull is a drill):** wand-finish every mob and watch the Spirit Tap ticks;
never clip Mind Flay; Cannibalize on cooldown; Dark Sacrifice + food every 10 minutes. Run the six in-game checks
of section 7 on quest mobs.

**Blackrock Depths (Holy; also his free gear: Pantaloons, Mantle of Lost Hope, Hands of the Exalted Herald, Second Wind):**
- Run 1: mouseover or click only. Never target a party member; keep the tank's target targeted.
- Run 2: cancel-cast. Every Greater Heal starts early; count the cancels (aim for one in four on trash).
- Run 3: Litany. Never the same heal twice running; watch the mana bar after each pair.
- Every run: Fear Ward on cooldown on the tank for the habit; dispel by glow; wand between packs; Cannibalize on dwarf corpses instead of drinking; Dark Sacrifice then Flash Heals.

**Levels 55-58, Alcaz Island Prison / Blackmaw Hold / Sunken Temple:** mana cooldown order (4.9) on every boss, in
order, even when not needed, so the keys are reflex. Shield discipline on warrior tanks. Use the built-in meter after
each boss for healing done (overheal cannot be shown).

**Levels 58-60, Stratholme and Scholomance (undead and humanoids: Cannibalize in combat; Reals from 55+ bosses):**
Inner Focus + Prayer of Healing on pack damage; Prayer of Mending before each pull if specced; one run healing with
potions and runes forbidden, to find out what cancel-casting and Litany alone sustain.

**Before Jan 12:** read each raid's healer notes (DBM may show nothing); set focus on the main tank as a habit; raid-frame layout for 10, 20 and 40 in Edit Mode; the same bindings on both machines.

---

## 6. Corrections to the README

1. **Missing and important:** the README says nothing about the client. Forever runs the modern (Midnight) interface
   with its addon restrictions: no WeakAuras, no combat log for addons, health/aura/cooldown numbers hidden in combat,
   no overheal data, no per-debuff lists. Classic addon advice (HealComm, Decursive lists, Recount, Cell) does not
   carry over. Add a "Client and addons" section.
2. README section 6 "Holy tricks: ... wand between heals" stands, but the usual reason given (get out of the
   five-second rule) is worth little with Meditation at 50%: about 37 mana per extra 2 s at 250 Spirit. The wins are
   cancel-casting, Litany alternation (about 100 mana a pair) and the cooldown buttons (4.9).
3. README section 6 "Shadow questing ... wand to finish": add the reason and size: finishing with the wand puts the
   start of Spirit Tap at the full doubled rate, about 170-225 mana a kill at 200 Spirit, up to 400 if he rests the 15 s
   (arithmetic on a B formula).
4. README section 2 lists Dark Sacrifice without the pairing: its health cost is repaid by Holy Binding (Flash Heals)
   in a dungeon and by food while questing; pair it with food, not with Sage's Tea or a smoothie (those are drinks).
5. Notes 01, trick 14 ("mouseover healing is built in: Options > Combat; click-cast bindings under Keybindings >
   Click Casting") is confirmed by three more Forever sources (B).
6. Boss mods: an earlier assumption that DBM "just works" is unsafe: sources conflict (no timers at all, Nov 14;
   partial raid modules, Dec 10).

## 7. Open in-game checks (only his client can settle these)

1. Does a macro line with a Shift-clicked lower rank cast that rank? (and what text does the client write)
2. `/cast !Shoot`: does a second press keep the wand going? `/stopmacro [channeling:Mind Flay]`: does it protect the channel?
3. Inner Focus + heal in one press: does the heal go off on the first press? Inner Focus's cooldown on its tooltip.
4. Potion key: with no Major or Superior in the bags, does the press fall through to Greater Mana Potion?
5. Cannibalize: in Shadowform? in combat? does a hit interrupt it? does looting first remove the corpse?
6. Dark Sacrifice + food in one press; does the drain break eating?
7. Five-second rule (Full Mana Forever or the mana bar): tick size casting, tick size 5 s after the last completed cast, and after a cancelled cast.
8. Litany of Light: refund after Greater Heal then Renew, Renew then Shield, Flash rank 7 then Flash rank 6, and after a cancelled cast.
9. Power Word: Shield and Renew in Shadowform: castable?
10. Does a Shield on a warrior tank cut his rage (ask one), and how long is Weakened Soul?
11. Raid frames: does Weakened Soul show by default; does Inner Fire show its charges; does his frame glow on aggro?
12. Do macros and key bindings made on the Mac appear on the PC?
13. Does DBM show any timer on the first Blackrock Depths boss?
14. Do the Guard Captain trinkets have a use effect?

## 8. Recommendations for Edgarr (by value per silver or per hour; all cost nothing unless said)

1. **Bind the mana buttons and use them by rule (4.9)**: Dark Sacrifice, potion, Night Dragon's Breath, Cannibalize, Inner Focus. On a 5-minute fight they add 4,300-7,900 mana to the 5,600 his Spirit gives while casting. 0s for the free ones.
2. **Wand the last 5 s of every Shadow kill** so Spirit Tap starts at the full doubled rate: about 170-225 mana a kill at 200 Spirit (up to 400 if he rests the 15 s), less drinking, faster levels. 0s.
3. **Install HealKit** (Forever build of Dec 23) or switch on built-in click casting tonight, and heal by mouseover from the next dungeon. 0s, 20 minutes.
4. **A cancel key, and cancel one Greater Heal in four**: each saved cast is 455-710 mana. 0s.
5. **Alternate heals for Litany of Light**: about 100 mana per pair; test what counts (check 8).
6. **Do not idle for the five-second rule**; wand in real lulls only.
7. **Dark Sacrifice then Flash Heals** (Holy Binding repays it) in dungeons; **Dark Sacrifice then food** while questing.
8. **Cooldown Manager** (`/cdm`) instead of hunting a WeakAuras replacement; skip the forks until 60.
9. **Full Mana Forever** for a week to learn the tick rhythm, then drop it if he likes.
10. **DBM + DBM Dungeons**, expecting gaps; read fights beforehand.
11. **Shift and Alt only** as click modifiers so Mac and PC behave the same.
12. For the project: a display-only "kit check" line in Goblin Ledger (missing elixir, oil minutes left, read out of combat) would be the consumable reminder no public addon does well under the new rules; it needs his in-game test before merging, as the standing decision says.
