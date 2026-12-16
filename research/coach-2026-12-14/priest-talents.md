# Priest talents, spells and ranks on Forever (checked 2026-12-14)

Game facts for coaching a Holy priest from the 40s to raiding. Grades as in `facts.md`: A official Blizzard /
B Forever-specific database or guide / C community post. Every source was opened on Dec 13-14 (most were cached
copies of Dec 7-13). The owner's own plan, written from these, is his Claude Doc "Priest talent plan, level 47 to
60 and raiding" (Dec 14).

## 1. What Forever changed for priests
- **Prayer of Healing heals the target's party** (and pets), not the caster's (A: Blizzard class deep dive, Sep 30).
- **New talents** (B: wowclassicforever.info talent calculator; wowcalc.net changes page):
  - Prayer of Mending: Holy tier 7, 1 point, requires Spirit of Redemption. 10 s cooldown, 30 s duration, heals on
    the next damage or non-periodic heal taken, jumps up to 5 times within 20 yards (cooldown/duration A).
  - Penance: Discipline tier 5, 1 point; a 2 s channel, 12 s cooldown, damage or healing each second (A).
  - Holy Binding: Holy tier 4, 1 point, **passive**: a Flash Heal on someone else heals the priest for 50% of it,
    no threat (B). Blizzard's Sep 30 preview described a castable 1.5 s "Binding Heal"; the live talent data and
    the guides read on Dec 13 describe the passive. Trust the in-game tooltip over either.
  - Also new: Twin Disciplines, Holy Precision, Soul Warding, Renewed Hope, Divine Aegis, Power in Light (Disc);
    Twilight Focus (was Healing Focus), Litany of Light (Holy); Improved Mind Flay, Dark Inspiration, Devouring
    Contagion, Early Demise (Shadow).
- **Changed:** Meditation keeps 50% of regeneration while casting (was 15%); Mental Strength is +10% Intellect
  (was max mana) at tier 2; Spiritual Healing is 3 ranks and boosts all spells; Spiritual Guidance also adds damage;
  Improved Healing also covers Penance and Prayer of Mending; Shadowform blocks every healing spell (B).
- **Removed as talents:** Improved Prayer of Healing, Healing Focus, Lightwell, Divine Spirit, Unbreakable Will,
  Force of Will, Improved Fortitude (B). Divine Spirit and Lightwell are trainer spells.
- **Talent spells have trainer ranks** (Penance 3-4, Prayer of Mending 2-3, Holy Nova, Mind Flay) (B: method.gg).
- **Dec 15 tuning** (A, live since the Dec 15 maintenance: announced by Kaivax, Dec 12,
  https://us.forums.blizzard.com/en/wow/t/wow-forever-class-tuning-incoming-december-15/2447984; confirmed live in the
  hotfix post of Dec 15, https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-15-2026/2403040/26,
  checked Dec 16 by the patch watch, docs/notes/patch-2026-12-16.md): Penance base healing
  +100%; Soul Warding cuts Power Word: Shield's cost 60% (was 15%); Power Infusion always buffs the priest too, and
  Shield benefits from it. Discipline points are worth more after it: recheck the raid build before a reset at 60.

## 2. Builds the guides agree on (level 60)
| Build | Split | Source | Note |
| --- | --- | --- | --- |
| Raid, Holy | 17/34/0 | Timesaver (Dec 12), RankedBoost (Dec 11); Warcraft Tavern 18/33/0 | Meditation, Mental Strength, Twin Disciplines, Spiritual Healing/Guidance, Prayer of Mending |
| Dungeon | 21/30/0 | Timesaver (Dec 12) | Penance and Improved Shield instead of Prayer of Mending and Twilight Focus |
| Battleground, Holy | 19/32/0 | Timesaver (Dec 12) | two shield talents (Improved Shield, Soul Warding) |
| Battleground, Discipline | 31/20/0 | Skill Capped (Nov 19) | Power Infusion; a poor raid healer |
| Leveling, Holy hybrid | 14/32/5 | Timesaver (Dec 4 order) | Spirit Tap and Meditation first, Prayer of Mending at 58 |

No source counts what logged top raid healers run; "the raid build" means the guides' agreement, not logs.

## 3. Respec and dual spec (B/C)
- Dual Talent Specialization: level 40, at the class trainer (A); **50g** (B: player reports via Timesaver, Dec 7).
- Talent reset: 1g, 5g, 10g, rising toward 50g; the price decays weekly (decay A, amounts C).

## 4. Low spell ranks (B/C)
- Ranks "far below your level" get less spell power and a lower chance to trigger talents (A: character-sheet
  tooltip and Oct 1 notes; Nov 2 notes removed the proc penalty for most talents except some ranks over 12 levels
  below). The curve is a community measurement to level 30: full bonus for about 17 levels after the rank is
  learned, then about 5% less per level (C). At 60 Heal (last rank at 34) and Lesser Heal are poor; downrank with
  Greater Heal (40, 46, 52, 58, 60) and Flash Heal (44, 50, 56) ranks.

## 5. Trainer costs, 44 to 60 (B: method.gg)
One price a level, whatever the spell: 44 1g 60s, 46 1g 70s, 48 1g 80s, 50 2g, 52 2g 40s, 54 2g 50s, 56 2g 60s,
58 2g 70s, 60 2g 80s. Books, not trainers: Prayer of Fortitude (48), Prayer of Shadow Protection (56), and at 60
Greater Heal 5, Renew 10, Prayer of Healing 5, Prayer of Fortitude 2. Sorted for a healer who quests (heals and buffs
always, damage ranks while questing, utility and untaken talent spells skipped), 44 to 60 is about 69g to train,
16g that can wait for 60, and 51g to skip.

## Sources
- https://worldofwarcraft.blizzard.com/news/24301514 (Blizzard, Priest and Warrior deep dive, Sep 30)
- https://wowclassicforever.info/talent/priest/ ; https://wowcalc.net/en/forever/wiki/changes/priest
- https://timesaver.gg/guides/wow-forever/priest/holy/talents ; https://timesaver.gg/guides/wow-forever/priest/holy/pvp ;
  https://timesaver.gg/blog/wow-forever-dual-spec-respec-cost
- https://rankedboost.com/world-of-warcraft/forever/build/priest/holy-healing/ ;
  https://www.warcrafttavern.com/forever/guides/holy-priest/ ;
  https://www.skill-capped.com/wowarticles/forever/guides/discipline-priest-pvp-guide/talents/
- https://www.method.gg/wow-forever/all-class-spells/priest ; https://warcraft.wiki.gg/wiki/Priest_abilities_(Forever)
- https://games.gg/world-of-warcraft/guides/wow-forever-downranking-how-to-downrank-spells-and-what-changed/ ;
  https://realmlist.org/resources/briefings/forever-downranking-nerf/
- https://wow.gg/guides/wow-forever-class-tuning-15-16-12-26 ;
  https://foreverchanges.pro/patch-notes/class-changes/announced-2026-12-12
