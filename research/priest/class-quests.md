# Priest-only quests on Forever: what they unlock and where Edgarr stands (checked 2026-12-26)

Owner, Dec 26: "I want to do the same for any priest quests that unlock priest abilities or gear that can't be
unlocked other ways." This page lists every quest Forever's client limits to priests, what each gives, whether the
thing can be had any other way, and whether Edgarr (Undead, level 53) has done it.

**Sources.** The quest list is every quest with the priest bit in its class mask in Polestar's `forever-db`
(github.com/fitzforge/polestar, built from Forever's client: 127 quests, most of them the same quest once per race or
trainer). Item stats and content phase are wowsims/forever `db.json` (Forever's item data), and the reward tooltips
read on `nether.wowhead.com/forever/tooltip/item|quest/<id>` on Dec 26 (grade **T**). What he has done is his synced
"quests done" list (`wowgold quests`, Dec 26 02:51 UTC sync, 726 quests) and his quest log (grade **OWN**). Prices
are house 114, Dec 26 17:15 UTC. Grades as in `README.md`: **T** tooltip, **B** a Forever guide, **C** one site or a
comment, **D** the simulator's item data (Forever's, but not read on a tooltip).

## The short answer

| Quest | Level | Unlocks | Only by this quest? | Edgarr |
|---|---|---|---|---|
| Hallowed Scroll, In Favor of Darkness, Garments of Darkness | 1-5 | Acolyte's Sacrificial Robes | yes (no value now) | done (OWN) |
| Touch of Weakness | 10 | the spell's first rank (Undead racial) | yes: rank 1 comes only from the quest (B, ConquestCapped Dec 23) | done (OWN) |
| Dark Sacrifice | 20 | the spell's first rank (Undead racial; Forever's replacement for Devouring Plague) | yes (B) | done (OWN) |
| Cenarion Aid, Of Coursers We Know, The Ichor of Undeath | 52 | lead to Blood of Morphaz | yes | done (OWN) |
| **Blood of Morphaz** | 52 (min 50) | Blessed Prayer Beads, Circle of Hope, Woestave, all three (T; server quest record) | yes, all three are BoP and quest-only (D) | **in his log, not done** |
| **Holy Bologna: What the Light Won't Tell You** | 60 (book needs 54) | Royal Seal of Eldre'Thalas (T) | yes, trinket is BoP; the book is sold on the house | not started |
| The Valthalak chain's priest steps, then Mokvar's four quests (An Earnest Proposition, Just Compensation, Anthion's Parting Words, Saving the Best for Last) | 58-60 | Forever's tier 0.5 for priests, Vestments of the Virtuous (D) | yes | not started; at 60 |
| Armaments of War (Silithus, after The Calling) | 60 (min 58) | Cenarion Reservist's Pants and Desert Bloom Gloves, priest versions (T) | yes | not started; at 58+ |
| A Warning, The Balance of Light and Shadow (Eris Havenfire) | 60 | Splinter of Nordrassil, a part of Benediction (T) | yes, but useless now | **not possible**: Benediction also needs The Eye of Divinity, which has no source in Forever (no Molten Core; D: phase 2, no source) |
| Eye of Zuldazar, Paragons of Power (Zandalar), Oracle (AQ40), Infinite Wisdom (AQ20), Faith (Naxxramas), Prophetic Aura, Atiesh | 60 | raid-tier priest items | yes | **not in the game now**: all are phase 2 in Forever's item data (D); Forever's raids are Barrow Deeps, Hyjal Summit and Onyxia |

The other 100 or so priest quests are the same Touch of Weakness and Dark Sacrifice quests from other trainers (one
counts for all), and the other races' racial spells (Hex of Weakness and Shadowguard for trolls; Desperate Prayer,
Divine Grace, Confounding Flash, Contingency Plan, Elune's Grace, Feedback, Starshards for Alliance races). None of
those can be had by an Undead.

**No priest quest teaches a spell he lacks.** Both of his racial spells are done. Every other priest spell is trained.

## 1. Blood of Morphaz: finish it on the Sunken Temple run

- In his quest log now (8257). The three Azshara steps are done. What is left: kill **Morphaz** in the Sunken Temple
  (he roams with Hazzas), then turn the blood in to **Greta Mosshoof in Felwood** (not Ogtinc). Quest XP about 12,770
  at 51-53 (ForeverDB, player-recorded).
- **All three rewards** (settled Dec 27, `research/consistency-2026-12-27.md`): the server's own quest record (EG Link,
  build 1.60.1.71619) lists the beads, the ring and Woestave as fixed rewards, not as choices; ForeverDB's 6 players'
  confirmations and ConquestCapped's Dec 23 update agree. Polestar's "choice" was wrong.
- The rewards (T):
  - **Blessed Prayer Beads**, trinket, priest only: healing +11, damage +4, +7 Shadow resistance; use: heal your
    target for 583-713, usable while silenced, 5 min cooldown. The pick for Holy: 11 healing in a trinket slot plus a
    free emergency heal. Whether Shadowform blocks its use is unchecked (Shadowform blocks the heal spell list, not
    potions).
  - **Woestave**, wand, priest only: 51.3 dps Shadow, +3 Stamina, Shadow damage +11. About his current wand's 50 dps
    plus 11 Shadow damage: a small Shadow upgrade. The Torch of Austen on the house (56.8 dps) is still the better wand.
  - **Circle of Hope**, ring, priest only: Holy damage +21, +6 Shadow resistance. Smite and Holy Fire only: no use to
    either of his specs. Vendor it (1g 27s 22c, T) if the quest gives all three.

## 2. Royal Seal of Eldre'Thalas: settled Dec 29, not worth its price now

- The book **Holy Bologna: What the Light Won't Tell You** (18362) drops in Dire Maul and is **not bound**: the tooltip
  says Unique, priest only, requires level 54, begins a quest (T). On 114 on Dec 26: 12 listed, cheapest **44g** (35-48g
  Dec 20-26, 60-70g Dec 10-12).
- Turn the book in to Lorekeeper Javon in Dire Maul's library (Polestar). **The book is all it takes** (settled Dec
  29: the server's quest record has one objective, the book; min level 54). On Dec 28 the cheapest
  book was 29g (average 34g).
- **Royal Seal of Eldre'Thalas** (T): trinket, priest only, BoP, healing +22, damage +7, +15 Nature resistance, and
  **+16 Spirit in Cavernous or Underground areas**. Barrow Deeps and Onyxia's Lair are Cavernous (see
  `research/endgame/`), so it is near its best in two of his three raids.
- Verdict (Dec 29, scored in `preraid-path.md` section 6): **skip the book**; free Mindtap Talisman and Burst of Knowledge do
  as much or more. Buy it only if neither drops. If the book drops on his Dire
  Maul East run, keep it, do not sell it. Not before 54 in any case.

## 3. Keep the Devout pieces: Forever's tier 0.5 runs through them

- Forever's priest tier 0.5 is **Vestments of the Virtuous**, given by **Mokvar in Orgrimmar** in four priest quests
  after the Valthalak chain (D, Polestar). The quests take the Devout set in: An Earnest Proposition (Devout Bracers, 15
  Silithus Venom Samples, 20g), Just Compensation (**Devout Belt and Devout Gloves**), Anthion's Parting Words (Devout
  Sandals, Skirt, Mantle), Saving the Best for Last (Devout Crown and Robe) (T, quest tooltips).
- **He wears the Devout Belt and has the Devout Gloves in his bags.** Do not sell or vendor either: they are the
  second quest's whole price.
- The whole chain is about 496g and is judged "skip until about three raid weeks in" in `research/endgame/README.md`.
  Nothing here changes that.

## 4. Armaments of War: two priest pieces from Silithus, at 58+

- Chain (Polestar; Cenarion Hold, Silithus): Dearest Natalia (Commander Mar'alith) -> Glyph Chasing (three hive
  rubbings) and Breaking the Code (three silithid brains) -> Unraveling the Mystery -> The Calling (Crystal Unlocking
  Mechanism) -> **Armaments of War** (Geologist Larksbane). Quest min level 58 is player-seen on ForeverDB; the order
  and the rest are QuestieDB's, not yet confirmed on Forever.
- Priest rewards, both given (Polestar; tooltips read Dec 26, T): **Desert Bloom Gloves** (ilvl 63, BoP, healing +51,
  damage +17, +5 Sta, +5 Int, +5 Spi) and **Cenarion Reservist's Pants** (ilvl 63, BoP, healing +29, damage +10, +13 Sta,
  +25 Nature resistance). The gloves are among the best healing gloves he can get before raids. **It can be
  finished** (Dec 29: 67 priests seen wearing the gloves in the simulator's logs, EV-0260; 2% of level 60 Holy priests on
  RankedBoost), but The Calling is a raid quest: its text says "Assemble an army". Do it only with a guild or zone group.

## 5. Not quests, but priest-only and seen on the way

- **Penitent's Cinch** (priest only, level 60 belt: healing +23, damage +8, Sta 14, Spi 24; T) is sold by Pix Xizzix,
  the Undermine Trader, for 100 Reals (players' recorded vendor window).
- **Twisted Bough of the World Tree** (priest, shaman, druid; healing +176 staff; T) drops from Nythus the Dreambound in
  Hyjal Summit. Its use: "Commune with slumbering druids within the Stormrage Barrow Dens" (T), so it is upgraded in
  Barrow Deeps into Bough of the World Tree (healing +184) and then Taldramir, the Whispering Wood (healing +188, and a
  wisp heal-over-time proc) (T). How many steps and what each asks is unchecked.
- **Truefaith Vestments** (priest only robe, Tailoring) is a craft, not a quest; its pattern source is not on this page.

## In-game checks
1. Answered Dec 27: all three items (server quest record).
2. Does Holy Bologna ask for a Pristine Black Diamond and 2 Large Brilliant Shards? (Read the quest before buying.)
3. Can Blessed Prayer Beads be used in Shadowform?
