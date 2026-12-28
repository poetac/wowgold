# Healing the leveling dungeons: Sunken Temple to Blackrock Spire (2026-12-27)

A card per dungeon for the Holy priest (Edgarr, level 53 at 89% on Dec 27, Felwood) to glance at while playing:
the quests to carry in, what he can remove, the pulls and bosses that kill healers, where mana goes, and the drops
worth a Need roll. The order and the XP behind it are `route-53-60.md` and `hyjal-route.md`; this page does not
change them. The playable copy is the project document "Healer cards: leveling dungeons 53-60"
(https://claude.ai/artifact/2cXRaWwETFBNJD8VGEazpb).

**Grades.** **CL** = seen in Forever's own combat logs (EG Link, players' logs on Forever builds up to 1.60.1.71619,
CC BY 4.0, Efficient Games): which spells each mob and boss really casts, and how often. **DB** = Forever's client
data for build 1.60.1.71619 (wago.tools tables `Spell`, `SpellCategories`, `SpellEffect`): the dispel type, the
mechanic and the text of each spell. **Q** = the server's quest record (EG Link `quests.enUS`). **T** = a Forever
tooltip (`nether.wowhead.com/forever/tooltip`), drop chances included. **OWN** = his Dec 27 sync (quest log, bags,
gear). **B** = how the fight worked in Classic, from memory or guides, **not checked in Forever**: treat as likely,
not known. Every spell named below with a dispel type is DB; every "casts" is CL. How it was built and the tables
behind it: `notes-2026-12-27-dungeons/`.

**Dec 28**: which drops to chase, how many runs each costs and when to stop running a dungeon are in
`dungeon-plan-preraid.md`; its points win over the "Roll on" lines below where they differ (Embrace of the Wind
Serpent is a 1.93% drop, not a target).

## Rules that hold in every dungeon
- **He removes Magic and Disease only** (README section 2). Curse and Poison belong to a mage, druid or shaman
  (druid and shaman for poison): say so at the start of the run. Dispel Magic also strips **enemy** Magic buffs
  (Shadow Shield, Renew, Bloodlust, Regrowth): worth it on a healer mob that will not die soon.
- **Holy spec** for every run: Shadowform bars every heal (README section 2). The switch is a 5-second cast.
- **Fear, charm and sleep**: Will of the Forsaken frees *him* (2-minute cooldown). Fear Ward goes on the **tank**
  before a fearing boss (3-minute cooldown). Dispel Magic frees anyone else from a Magic fear, sleep, hex or charm.
- **Stuns**: he has 15 **Free Action Potions** (5 bags, 10 bank; OWN). 30 s immune to stuns and roots, 2-minute
  cooldown, and it does not remove a stun already on him (T). Drink one before the bosses marked **FAP**.
- **Mana** (his bar is about 4,700 on his sheet, world buffs included): **Cannibalize** on a humanoid or undead corpse
  gives back 35% of health and mana in 10 s (README section 2): after every fight in Sunken Temple, Blackrock Depths,
  Blackmaw Hold and Lower Spire, where nearly every mob is a troll, dwarf, orc, ogre or furbolg. Drinks: 56 Morning
  Glory Dew and 35 Sage's Tea (3,525 mana in 30 s each, the tea also feeds). Dark Sacrifice (1,305 health into
  1,305 + Spirit mana, 10-minute cooldown) before a boss, then Cannibalize or a bandage. Potions (Greater 17, Superior
  10, Major 10; OWN) on bosses only. Inner Focus makes the next spell free: save it for a Greater Heal in a burn.
- **Undermine Reals**: every recorded Sunken Temple and Blackmaw Hold boss loot window held one (players then 49 to
  54); Drakkisath, Wyrmthalak and King Gordok drop 3, the Emperor 2 (wowgold PR 215, player records). Likely below
  60, not proven. Loot every boss.
- **Loot.** "Gain" is the Holy score at 53-55 (README section 11 weights: healing 1, Spirit 1.48, Int 0.89, mp5
  2.98) over the best he owns on Dec 27, in healing-power points. That counts the Earthenweave Mantle and Devout
  Gloves (level 54) waiting in his bags and Theka's Last Breath in the bank (OWN): **put those on with the Holy spec
  for a run** (the mantle is +15 over the Rotgrip Mantle he quests in). A cloth piece another cloth wearer also wants: Need
  only above about +10, else Greed. Drop chances are Wowhead's Forever tooltip (T).
- **Healers die to splash, not to bosses**: stand at the edge of range, never in front of a dragon or a beast (cones,
  wing flaps, breath), and step out of every fire.

## Sunken Temple (level 50 to 55 mobs; full quest XP through 55)
**Carry in** (OWN): Into the Depths and Secret of the Circle (they show "ready" in his log but are not: the altar and
the statue circle are inside), The God Hakkar (Egg of Hakkar in his bags), Blood of Morphaz (Morphaz drops the
blood). **Pick up first**: Jammal'an the Prophet (Atal'ai Exile, Hinterlands, Q), Zapper Fuel (Larion, Un'Goro,
RestedXP has it), The Temple of Atal'Hakkar (Fel'zerul, Stonard, needs the Pool of Tears chain). Essence of Eranikus
drops from the Shade and is turned in inside.

**His dispels here** (DB, CL): Atal'ai Deathwalker **Fear** and Shadow Word: Pain (both Magic); Nightmare Wyrmkin
**Sleep** (Magic; 100 casts in 62 kills); Atal'ai Witch Doctor **Hex** (Magic, a frog for 10 s); Hakkari Bloodkeeper
Corruption; Zul'Lor's Frailty; **Avatar of Hakkar's Cause Insanity** (Magic charm, 6 s: dispel the charmed player);
**Shade of Eranikus's Deep Slumber** (Magic, 15 s, the target cannot be hurt or act). **Not his**: Spawn of Hakkar's
Acid of Hakkar (Poison), Jammal'an's Hex of Jammal'an and Avatar's Curse of Tongues (Curse), Ogom and Hukku curses.

**Dangerous**
- **Witch Doctors**: 499 Lightning Bolts and 89 Healing Waves in 115 kills (CL). Kill or interrupt first.
- **Hakkari Sapper**: Mana Burn (CL). It will aim at him; ask for it to be killed first.
- **Deathwalkers** fear, and a Spirit rises when each dies (CL: one Spirit per Deathwalker death).
- **Dragon bosses** (Hazzas, Morphaz, Weaver, Dreamscythe): Acid Breath (a Nature damage over time, no dispel) and
  Wing Flap (knockback in a cone, DB): heal from the side, never in front.
- **Jammal'an** (54) with Ogom: Healing Wave (interrupt), Earthgrab Totem (roots, kill it), Flamestrike (move), and
  Hex of Jammal'an, a Curse that transforms a party member and raises their damage by 400% (DB). Classic guides say
  the hexed player turns on the group (B): get the curse removed fast or step away from them.
- **Avatar of Hakkar** (event, B): Hakkari Bloodkeepers come in waves; their blood puts out the flames that summon
  the Avatar. Lash (stun), Cause Insanity (dispel it), Curse of Tongues. The Egg of Hakkar is used during this event.
- **Shade of Eranikus** (55): Deep Slumber on the party (dispel the **tank** first), Acid Breath, War Stomp (stun;
  **FAP**), Thrash on the tank. The hardest heal in the dungeon.
- **Atal'alarion** (statue event): Ground Tremor stun and Sweeping Slam knockback (CL). Stay at range.

**Mana**: trolls everywhere, Cannibalize after each pull; drink before each dragon and before the Shade.

**Roll on**: Embrace of the Wind Serpent, chest (Avatar, epic, 1.9%, gain +40); Featherskin Cape (Avatar, 30%, +11); Dragon's Eye, neck (Shade, 29%, +8); Kilt of the Atal'ai
Prophet (Jammal'an, 30%, +7). Gloves of the Atal'ai Prophet lose to his Devout Gloves (-7): Greed. **Quest rewards**: Rainstrider Leggings from Jammal'an's quest (+12); Blood of Morphaz
gives all three (Blessed Prayer Beads, a trinket with a 583-713 heal on use, Woestave wand for Shadow); Gemburst Circlet loses to his Bad
Hat (-22), so take it only to sell or skip.

## Blackrock Depths (level 48 to 59 mobs; front half full XP through 57, deep half through 58)
**Carry in** (OWN): Disharmony of Flame, KILL ON SIGHT: Dark Iron Dwarves, Ribbly Screwspigot, Fragment of the
Firelands (Magmus, about one kill in four), Lost Thunderbrew Recipe, The Heart of the Mountain. **Pick up in Kargath
first** (Q): Commander Gor'shak (Galamav, after Disharmony of Flame, which he holds), The Last Element (Vivian
Lagrave), The Rise of the Machines (Theodora; it starts outdoors), and A Taste of Flame (Cyrus, Burning Steppes).
**No Shadowforge Key** in his bags or bank (OWN): Dark Iron Legacy (Franclorn's ghost on the way in) gets one, or
someone in the group must have one for the deep half (B). The Love Potion starts inside.

**His dispels here** (DB, CL): Twilight's Hammer Torturer and Gerstahn's Shadow Word: Pain; Roccor's, Loregrain's and
Ambassador's Flame Shock; Senators' **Slow** and Frost Nova; Shadowforge Citizen and Twilight Emissary Frost Nova and
Frostbolt slows; Doomforge Arcanasmith's Arcane Explosion slow; Plugger's Immolate and **Banish** (a party member
is banished: dispel it); **Ok'thor's Polymorph** (Ring of Law); Bloodhound Mastiff's Expose Weakness; Twilight's Hammer
Ambassador's **Amplify Damage** (+% damage taken, dispel off the tank). Enemy buffs worth stripping: Gerstahn's and
Hate'rel's Shadow Shield, Fineous's Seal of Reckoning, Grebmar's and the Ambassador's Bloodlust, the Emissary's Fury of
Ragnaros. **Not his**: Senators' and Guzzling Patrons' **Curse of Agony**, Verek's and Stilgiss's Curse of Blood,
Incendius's Curse of the Elemental Lord (-100 fire resistance), the Ambassador's Curse of Weakness, Hedrum's and the
Cave Creepers' poisons (Paralyzing Poison is a stun).

**Dangerous**
- **Anvilrage Guardsmen and Wardens** in the prison halls: Hooked Net roots him in place (400 casts, CL); Wardens Shield
  Bash interrupts. Stand where the tank can reach him if he is netted. Bloodhound packs Rend (bleed).
- **Shadowforge Senators** (Lyceum and the city): Holy Smite, Fireball, Shadow Bolt, Curse of Agony and Frost Nova
  from each one, in groups (CL). The deadliest trash in the place: crowd control, burn one at a time.
- **Anvilrage Medics** (Mind Blast, Heal, Prayer of Healing) and **Officers** (Holy Light, Divine Shield): interrupt
  the heals or the fight drags on his mana.
- **Gerstahn** (52): Psychic Scream (fear: Fear Ward the tank, WotF himself), Mana Burn on him, Shadow Shield.
- **Ring of Law**: one of six random bosses. Gorosh: Whirlwind and Mortal Strike (healing on the tank -50%, CL);
  Hedrum: poisons and a poison stun; Ok'thor: Polymorph and Slow (dispel both).
- **Lord Incendius** (55): Fire Storm (a pillar of fire, move), Fiery Burst, Mighty Blow knockback (CL, DB).
- **Bael'Gar**: Spawns of Bael'Gar (adds). **Phalanx**: Thunderclap, Fireball Volley, Mighty Blow.
- **Hurley Blackbreath** (in the Grim Guzzler, B: drinking his ale summons him): Flame Breath cone.
- **Golem Lord Argelmach** (57): Chain Lightning and Shock on the group, Lightning Shield (strip it); Ragereaver golems
  around him enrage.
- **The Seven** (one at a time): Hate'rel Mana Burn on him, Vile'rel heals (Mind Blast, Power Word: Shield: strip it),
  Gloom'rel Recklessness, Seeth'rel frost roots, Doom'rel summons a Voidwalker and banishes.
- **Ambassador Flamelash** (57): Burning Spirits walk to him and stack Burning Spirit; kill them on the way.
- **Magmus** (57): Fiery Burst (area fire, 1,754 base) and War Stomp (**FAP**). Fragment of the Firelands drops here.
- **Emperor Dagran Thaurissan** (59, Avatar of Flame: immune to magic) with **Princess Moira** (Mind Blast, Heal,
  Renew on him). The Royal Rescue asks to free her (Q); Classic guides say she must not die for it (B, unchecked in
  Forever): interrupt her heals, do not kill her, and decide that before the pull.

**Mana**: dwarves are humanoid, so Cannibalize after almost every fight; drink before Lyceum, the Seven and the Emperor.
Fire everywhere: his Frost Protection Potions do nothing here.

**Roll on**: Hands of the Exalted Herald (Moira, 22%, +10, but only if she dies); Senior Designer's Pantaloons
(Fineous or Angerforge, 21%, +25); **Burst of Knowledge**, trinket (Flamelash, 24%, +24: 8 mp5 and 150 off every
spell for 10 s, +14); Mantle of Lost Hope (Roccor, 22%, +4); Bloodclot Band (Gorosh, Ring of Law, 33%, +17); Soot
Encrusted Footwear (Panzor, a rare, 26%, +17); **Second Wind**, trinket (Argelmach, 22%, +5 plus its use: 630 mana over 10 s,
doubled in Mountainous areas); Thaurissan's Royal Scepter, off hand (Emperor, 18%, +12); Spritecaster Cape (Grebmar,
26%, +8); Verek's Loyal Wraps (Verek, 30%, +7). The Hammer of Grace (Chest of the Seven) is a side-grade (-8).
**Quest rewards**: Eye of Orgrimmar ring (The Princess Saved?, +9), Lagrave's Seal ring (The Last Element, +10),
Raincaster Drape (The Rise of the Machines, +7); Lost Thunderbrew Recipe also hands over 5 Superior Healing and 5
Greater Mana Potions (Q).

## Blackmaw Hold (Forever's own dungeon, Azshara; level 55 to 60 mobs; full quest XP through 59)
Everything below is CL and DB: there is no Classic version to fall back on, and no guide was read.

**Carry in** (OWN): Get to the Roots of It (10 Nordrassil Root Caps, found inside) and Claws That Rend, Tusks that
Gore (Claws of the Great Bear and Tusks of the Unbroken: Bonesnout is the tusked boss, by name). **Pick up**: Blackmaw
Magic (Blackmaw Ritual Totem; 97198 for Horde) and Blackmaw Pouches (Ekkal, Ruins of Eldarath, Azshara; Q). The Twin
Bears, A Lost Memento and Blackmaw Reclamation need Timbermaw Neutral; he is Hostile (-3,125, OWN): skip them.

**His dispels here**: **Disease is everywhere**: Festering Swarmers' Dark Plague (214 casts, CL), Flesh Maggots' Maggot
Slime (842 casts; only lowers attack power, so cure it on melee when free), Bloated Grizzly's Corpse Explosion (a
knockback and a Nature damage over time). Magic: Legashi Summoner **Fear** and Shadow Word: Pain, Depraved and
Moontouched Owlbeasts' Moonfire, Blackmaw Shaman Flame Shock, **Varrox's Fear** (one target, 4 s). Strip Blackmaw
Druids' Regrowth. **Not his**: Legashi Subjugator **Curse of the Satyr** (turns a random player into a satyr, casting
speed -50%, 5 minutes: if it lands on him, get a mage or druid), Blackmaw Headhunter Poisoned Shot.

**Dangerous**
- **Blackmaw Champion**: Slam (stun) and Terrifying Roar (fear around it, CL). Fear Ward the tank; WotF himself.
- **Legashi Plaguebringer** conjures Festering Swarmers (disease); **Swarming Imps** explode on death (Soulburst,
  Shadow damage around them, DB): do not stand in the melee pile when they die.
- **Bloated Grizzly**: Ravage stuns, Corpse Explosion knocks back everyone near it.
- **Withermaw** (58): a Flesh Maggot every 2.5 s from Writhing Mass (DB), Maul on the tank, Intimidating Roar
  (the target is paralysed with fear and everyone near it flees; fear, so Fear Ward and WotF should work, untested).
- **Bonesnout the Unbroken** (58): Stomp (stuns everyone in range for 2 s) and Trample: stay out of melee range.
- **Impaan the Imprisoner** (57): summons imps three at a time and throws a dozen differently named Shadowbolts,
  each about 30% of the target's health (DB, read as a percentage).
- **Blackmaw Behemoth** (59) with **Clawbert**: **Vicious Maul** hits the tank for 30% of its health and bleeds 10%
  a second for 10 s (DB): the tank-killer, pre-shield and heal hard through it. Thunder Roar stuns everyone near it
  for 3 s (**FAP**), Bestial Roar cuts damage by 20% for 15 s, Whirlwind. Clawbert heals itself to full (Restore,
  interrupt) and Best Served Cold has the Behemoth absorb Clawbert's powers (DB): kill order unknown, ask the group.
- **Elder Shaman Bloodmane** (59): two spirit wolves, Chain Lightning, Purge (a 3 s stun that removes a buff). A
  Profane Totem is immune until **Elder Bramblesnap** purifies it (DB); Bramblesnap was never killed in 6 runs (CL),
  so he is probably a friendly helper to keep alive (unchecked).
- **Unbound Spirit** (59): Fire Nova on all players within its range, Fireball.
- **Varrox Bleakhoof** (60, last): **Nightmare Detonation** marks a player for 10 s, then deals half of each nearby
  player's health and leaves a pool (DB): the marked player runs away from the group. **Crimson Wrest** drags players
  to Varrox for 6 s (no mechanic, so WotF probably does nothing). Fear (dispel it), Shadow Bolt Volley.

**Mana**: furbolgs are humanoid (Cannibalize); satyrs and imps are demons (no). Drink before Behemoth and Varrox.

**Roll on**: almost nothing for Holy. Lucky Shovelnose Tuft, trinket (Bonesnout, 32%, +7, 11 Spirit). For Shadow:
Robes of Dark Summons (Impaan, 31%), Trousers of the Ebon Giant (Behemoth, 32%), Cowl of Dark Ambition (Unbound
Spirit, 31%). Rares: Mopes's Staff of Sorrow (55%, Shadow staff).

## Dire Maul East (level 54 to 58 mobs; full quest XP through 59)
**Pick up first** (none in his log, OWN): **Lethtendris's Web** (Talo Thornhoof, Camp Mojache, from 54, Q; its reward
is **Lorespinner**, a 124-healing dagger: +14 over his Charstone Dirk and off hand together), Pusillin and the Elder
Azj'Tordin (Azj'Tordin, Lariss Pavilion, Feralas, from 54), Shards of the Felvine (Rabine Saturna, Moonglade; first A
Reliquary of Purity, the reliquary in Southwind Village, **Silithus**, Q). Pusillin drops the Crescent Key (other
wings).

**His dispels here**: Warpwood Tangler **Entangling Roots** (62 casts, Magic), Phase Lasher Slow and Ice Nova (Magic),
Fel Lash Arcane Explosion, Wildspawn Felsworn Fear and Shadow Word: Pain, **Zevrim's Intense Pain** (Magic, 200 Shadow
damage every 3 s for 15 s on players near him: dispel it), **Hydrospawn's Submersion** (-Stamina) and **Riptide**
(disarm, Magic), Lethtendris's Immolate, **Alzzin's Wither** (Disease: 800 + Nature damage over 21 s and -100
Strength; his to remove). Strip: Felsworn Shadow Shield, Warpwood Guardian Regrowth, Alzzin's Thorns and Wild
Regeneration, Lethtendris's Enlarge. **Not his**: Lethtendris's Curse of Tongues and Curse of Thorns, Alzzin's
Enervate (Poison, 200 mana a second for 10 s on him), Carrion Swarmer stings.

**Dangerous**
- **Pusillin** runs through the wing (B) and casts Fireball and Blast Wave; at the end he drinks Spirit of Runn Tum
  (he grows and attacks 20% faster, DB). Heal through the burst, do not chase alone.
- **Whip Lasher** packs (Lash of Pain, 163 casts) and **Phase Lashers**, whose volley changes school (Shadow, Fire,
  Frost, Nature; CL).
- **Zevrim Thornhoof** (57): **Sacrifice** stuns a player and drains 300 health a second for 8 s (no dispel, DB) and
  Intense Pain. Heal the sacrificed player through it.
- **Hydrospawn** (57): Massive Geyser knocks up, Riptide disarms, Submersion; Hydrolings add.
- **Lethtendris** (57) with her imp: Void Bolt, Shadow Bolt Volley, curses.
- **Alzzin the Wildshaper** (58): changes into a wolf (Mangle, Vicious Bite) and a tree, Wither, Enervate drains
  mana: start his fight full.

**Mana**: satyrs, imps and plants: few humanoid corpses, so drink more here.

**Roll on**: **Quel'dorai Channeling Rod**, staff (Lethtendris, 24%: 124 healing, 18 Int, 8 mp5; +14 over dagger and off
hand); Whipvine Cord, belt (Alzzin, 17%, +12). Lorespinner with his off hand scores the same as the Rod (177 against
177), and Lorespinner is a sure quest reward: Need the Rod only if no caster in the group wants it. Shadow: Energetic Rod (Alzzin), Obsidian Bauble (Pusillin), Lethtendris's Wand.

## Lower Blackrock Spire (level 53 to 60 mobs; full quest XP through 59)
**Pick up in Kargath and Flame Crest** (none in his log, OWN; Q): Blood and Thunder then Warlord's Command (Warlord
Goretooth: Omokk, Voone and Wyrmthalak plus the Important Blackrock Documents), Operative Bijou and the two after it
(Lexlort), The Pack Mistress (Halycon), Kibler's Exotic Pets and En-Ay-Es-Tee-Why (Kibler, Flame Crest), Mother's
Milk (Ragged John, Burning Steppes) and Urok Doomhowl (read Warosh's scroll). The Final Tablets come after God Hakkar's
follow-up, The Lost Tablets of Mosh'aru. For the raid track: the Seal of Ascension (Vaelan, inside) and the Drakefire
Amulet chain start here (`config/raid_ready.yaml`).

**His dispels here**: Smolderthorn Shadow Priest **Hex** (Magic) and their own Dispel Magic on his buffs; Spire Spiders'
and Mother Smolderweb's **Crystallize** (a cone stun, Magic: dispel the tank); Firebrand Grunt, Darkweaver, Invoker
and Legionnaire **Mark of Flames** (fire damage taken +1,000 for 2 minutes, DB: dispel it on the tank before fire
lands); Firebrand Dreadweaver **Plague Cloud** (Disease); Gizrul's **Infected Bite** (Disease, 3 minutes); Spirestone
Ogre Magus Slow; Bloodaxe Summoner Frost Nova; Shadow Hunter Vosh'gajin's **Hex**. Strip: Ogre Magus and Battle Mage
Bloodlust, Smolderthorn Seer Lightning Shield, Scarshield Acolyte Renew. **Not his**: Curse of the Firebrand (750
Fire every 60 s for 5 minutes), Smolderthorn Seer Shrink, Vosh'gajin's Curse of Blood, **Mother's Milk** (Poison).

**Dangerous**
- **Scarshield Spellbinders**: Counterspell on him (61 casts) and Mana Burn; Smolderthorn Shadow Priests Mana Burn
  too. Stay out of their line or get them killed first.
- **Bloodaxe Evokers**: Blast Wave and Flamecrack (a stun). **Spirestone Reavers**: War Stomp.
- **Highlord Omokk** (59): Knock Away and Enrage; ogre packs around him.
- **Shadow Hunter Vosh'gajin** (58): Hex (dispel), Curse of Blood.
- **War Master Voone** (59): Throw Axe stuns (**FAP**), Snap Kick.
- **Mother Smolderweb** (59): Crystallize (dispel the tank), spiderlings, Mother's Milk. The Mother's Milk quest needs
  the poison **on** the quest holder when he walks back to Ragged John (Q): nobody cures it.
- **Urok Doomhowl** (60, summoned with Omokk's head at the tribute pile, B): waves of ogres, then Intimidating Roar
  (fear: Fear Ward the tank) and Rend.
- **Quartermaster Zigris** (59): Stun Bomb and Hooked Net (**FAP**), drinks healing potions.
- **Halycon** (59): Rend and Thrash. **Gizrul the Slavener** (60): Infected Bite (cure it), Fatal Bite heals him.
- **Overlord Wyrmthalak** (60): Cleave, Sweeping Slam knockback, Demoralizing Shout; Bloodaxe Veterans join (B).

**Mana**: orcs and ogres are humanoid: Cannibalize after each pull.

**Roll on**: **Rosewine Circle**, ring (Urok, 24%, +27); **Ogreseer Tower Boots** (Spirestone Lord Magus, a rare, 30%,
+24); Wolfshear Leggings (Gizrul, 24%, +19); Butcher's Apron, back (Spirestone Butcher, a rare, 47%, +11); Hands of
Power (Zigris, 10%) and Freewind Gloves lose to his Devout Gloves. Briarwood Reed, trinket (Jed Runewatcher, a
rare, 35%, +5; doubled in marsh and swamp). **Quest rewards**:
Wyrmthalak's Shackles (Warlord's Command, +9); Bijou's report offers only Freewind Gloves for him (-3).

## Upper Blackrock Spire (59 to 63 mobs; only with a group that knows it)
One player needs the Seal of Ascension (Q). Forever's logs record it as a normal-difficulty instance (CL); the
group size was 10 in Classic and is not checked in Forever. Nothing here pays quest XP once he is 60.
- **Dispels**: Pyroguard Emberseer's and Rage Talon Fire Tongues' Flame Buffet (Magic, stacking fire damage taken),
  Gyth's **Freeze** (a Magic stun cone), The Beast's Immolate, Drakkisath's Thunderclap slow, Blackhand Summoners'
  Frost Nova. **Not his**: Blackhand Dreadweavers' **Veil of Shadow** (a Curse: healing received -75% for 15 s, 137
  casts) and Curse of Thorns. A mage or druid is essential here.
- **Danger**: Blackhand Incarcerators **Encage** a player (30 s stun); Blackhand Elites and Iron Guards Backhand and
  Shield Slam stuns; **The Beast**: Terrifying Roar (fear: Fear Ward the tank), Flamebreak knockback, Fireballs;
  **General Drakkisath**: Conflagration (a 10 s burning panic that scorches players near the target), Flamestrike,
  Cleave; the Rend and Gyth waves.
- **Roll on**: Faith Healer's Boots (Rend, 16%, +20), Devout Robe (Drakkisath, 10%, +18) and Devout Mantle (Solakar,
  19%, even with his Earthenweave Mantle): his Devout Belt, Bracers and Gloves make these set pieces (3 pieces +18 healing, T), and the Devout set is what
  the Virtuous (T0.5) quest needs (`class-quests.md`).

## Checks for him in game (most useful first)
1. Does Will of the Forsaken break Withermaw's Intimidating Roar and Varrox's Crimson Wrest?
2. Is Elder Bramblesnap friendly, and does Clawbert die before or after the Behemoth?
3. Does the Royal Rescue fail if Moira dies (Forever)?
4. Hex of Jammal'an: does the hexed player attack the group?
