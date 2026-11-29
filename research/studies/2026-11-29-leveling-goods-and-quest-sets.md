# Leveling goods and quest sets: two ideas of the owner's, first look

Written 2026-11-29. Both ideas came from the owner that afternoon. This is what the data can say about them today,
what was put on the curated list because of them, and what to measure next.
Script: `research/studies/power_leveling_goods.py`. Data: `research/studies/data/power_leveling_routes.csv`
(the guides' shopping lists, per good and profession) and the price history on the data branch.

## 1. The goods professions are leveled on

**The idea.** Players at 60 with gold will level their alts' professions, the secondary ones too. The goods the
leveling guides buy should rise, and goods that several professions need should be the most resilient: a change
that hurts one profession or one class leaves the others buying.

**What the guides buy.** Wowhead's Forever leveling guides for eight professions (step tables, 1 to 300) and
metabot.gg's computed routes for four were turned into shopping lists: a bolt counted as its cloth, a grinding
stone as its stones, leather bought at the tier the recipe asks for. That is 130 goods, 23 of them sold by
merchants (thread, dye, vials, flux). A good counts for a profession when either route for it uses 10 or more.

Twenty-three goods are on the routes of two or more professions (units for one character, the larger route):

| Good | Professions | Units |
|---|---|---|
| Rugged Leather | 4 | Leatherworking 593, Blacksmithing 132, Tailoring 80, Engineering 11 |
| Mageweave Cloth | 4 | Tailoring 495, Blacksmithing 168, First Aid 89, Engineering 18 |
| Runecloth | 3 | Tailoring 2,370, First Aid 62, Engineering 25 |
| Wool Cloth | 3 | Tailoring 762, First Aid 144, Engineering 68 |
| Linen Cloth | 3 | Tailoring 236, First Aid 151, Engineering 49 |
| Medium Leather | 3 | Leatherworking 308, Engineering 34, Blacksmithing 12 |
| Silk Cloth | 2 | Tailoring 1,268, First Aid 123 |
| Mithril Bar | 2 | Blacksmithing 1,154, Engineering 175 |
| Thorium Bar | 2 | Blacksmithing 950, Engineering 165 |
| Steel Bar | 2 | Blacksmithing 821, Engineering 208 |
| Solid Stone | 2 | Blacksmithing 402, Engineering 364 |
| Thick Leather | 2 | Leatherworking 590, Blacksmithing 132 |
| Copper Bar | 2 | Blacksmithing 290, Engineering 278 |
| Bronze Bar | 2 | Blacksmithing 408, Engineering 126 |
| Rough Stone | 2 | Blacksmithing 332, Engineering 97 |
| Heavy Leather | 2 | Leatherworking 391, Tailoring 10 |
| Heavy Stone | 2 | Blacksmithing 286, Engineering 30 |
| Coarse Stone | 2 | Blacksmithing 172, Engineering 82 |
| Essence of Air | 2 | Blacksmithing 116, Tailoring 60 |
| Dense Stone | 2 | Blacksmithing 87, Engineering 82 |
| Spider's Silk | 2 | Leatherworking 50, Tailoring 16 |
| Iron Buckle | 2 | Leatherworking 27, Tailoring 22 |
| Black Pearl | 2 | Tailoring 20, Blacksmithing 12 |

The two guides disagree on routes (metabot's cheapest Blacksmithing route runs through Steel and Dark Iron,
Wowhead's through Mithril and 290 Azerothium Bars), and they agree on the overlap: cloth, bars, stones, leather.
Single-profession goods with a large place on a route: Heavy Scorpid Scale (420 per leatherworker), Azerothium Bar
(290 per blacksmith), Dream Dust (195 per enchanter), the six fish of the cooking route (Raw Brilliant Smallfish 49,
Longjaw Mud Snapper 51, Bristle Whisker Catfish 120, Mithril Head Trout 51, Spotted Yellowtail 51, Large Raw
Mightfish 25), Murloc Eye (31 per alchemist: the 270 to 300 recipe is the Major Discolored Healing Potion).

Counting every Forever recipe instead of the leveling routes, the reagents the most professions use are Essence of
Water (7 professions), Rugged Leather, Essence of Fire and Essence of Earth (6), then Thorium Bar, Thick Leather,
Enchanted Leather, Living Essence, Truesilver Bar, Shadowgem, Runecloth, Powerful Mojo and Mageweave Cloth (5).
Rugged Leather leads both lists.

**First check: have they held up?** House 114, the lowest listing per day on the 15 days with a full scan
(Nov 8 to 28), goods seen on nearly every scan with 20 or more listed. Early is Nov 8 to 15, late is Nov 22 to 28.

| Group | Goods | Price, early to late | Share that fell | Day-to-day swing | Worst fall from a peak |
|---|---|---|---|---|---|
| Several professions level on it | 23 | +2% | 43% | 0.28 | -52% |
| One profession levels on it | 66 | +2% | 45% | 0.41 | -67% |
| Raid consumables and their parts (on the list) | 73 | -32% | 79% | 0.58 | -83% |
| Other goods on the list | 136 | -7% | 62% | 0.43 | -71% |
| Everything else | 2,615 | -5% | 65% | 0.44 | -67% |

All numbers are medians over the group's goods; the swing is the standard deviation of a good's day-to-day log
change of its lowest listing. The 23 are deep markets (a median 5,468 units listed), so the same comparison was
run against 86 other goods at least as deep (2,866 or more listed): those fell 3% and swung 0.59.

What it shows: the goods professions are leveled on kept their price through three weeks in which most of the
market fell, and the ones several professions need had half the day-to-day swing of everything else, including
goods just as deep. That agrees with the idea's second half (resilience). The first half (a rise) is not in the
data yet: both leveling groups are about flat.

What it does not show: three weeks of a launch are not a market cycle. Inside the 23, the low and middle tiers
rose (Copper Bar +35%, Wool Cloth +29%, Mithril Bar +20%, Thick Leather +11%, Rugged Leather +57%) and the top
tier fell as the crowd reached it (Dense Stone -75%, Essence of Air -55%, Runecloth -41%): that is the leveling
wave (research/history/patterns.md, patterns 1 and 2), which the model already carries for goods under item level
35 (`lowlevel_mat`). The scans' lowest listing is one seller's price on a given day, which is noisy on thin goods;
the comparison is restricted to goods with 20 or more listed for that reason.

**What changed.** Nothing in the price model: the drift of `profession_leveling` stays at zero. Proposed to the
owner in the research update of that day: `profession_leveling` on the route goods that lacked it, a new tag
`multi_profession` on the 23 so the group can be scored, and nine route goods added to the list.

**What to measure next.** Rerun the script with later windows (`--early-until`, `--late-from`), first in the
Dec 16 session. The idea predicts that the 23 rise from here while raid goods keep falling outside the unlock
week, and that the gap in swing holds. If the leveling groups have risen 10% or more over three weeks while the
rest has not, that is the evidence for a positive `profession_leveling` drift; if the swing gap closes, the tag
has no use and should go.

## 2. Quest sets

**The idea.** Loose pieces of a quest set (Green Hills of Stranglethorn pages, Shredder Operating Manual pages)
are worth tracking, because whoever holds the scarce piece sets the price of the whole set.

**What the auction house holds** (house 114, market day Nov 28; sales are the hourly estimate):

| Set | Pieces | A full set at the lowest listings | Gold traded a day, all pieces | Copies listed per piece | Sold a day per piece |
|---|---|---|---|---|---|
| Green Hills of Stranglethorn | 15 pages | 60s | 133g (52g at the median house) | 108 to 311 | 65 to 194 |
| Shredder Operating Manual | 12 pages | 21s | 28g (14g) | 133 to 237 | 13 to 106 |
| Cuergo's map | 3 fragments | 77s | 121g (118g) | 66, 85, 126 | 127 to 154 |
| Advanced Armorsmithing, three volumes | 3 top halves, 3 bottom halves | 11g 27s | 124g (29g) | tops 5, 12, 19; bottoms 23, 40, 49 | tops 6 to 11; bottoms 2 to 6 |

No page is scarce today. Every Green Hills page sits at about 4s, and the thinnest (Page 20: 108 copies, about 160
sold a day) holds less than a day of sales: buying every copy would cost about 4g and the page would be back
within the day. The same holds for the Shredder pages and the map fragments. The Armorsmithing volumes are the one
set with the shape the idea needs: the top half of Volume I has 5 listings at 8g against 40 bottom halves at 12s.
Its buyers are armorsmiths only, and with five listings the sales figure may be relisting.

**What to watch.** A piece becomes holdable when its supply dries up while the others stay plentiful: for
Stranglethorn that is when the leveling crowd has left the zone and alts keep buying. The signal per set is the
piece with the fewest days of supply (copies listed over copies sold a day), and how far it stands below the rest.
The pieces are on the list from that day's research update, so their hourly rows are kept from then on. A set
view (cost of a full set, the thinnest piece, an alert when one piece falls under a day of supply while the rest
hold a week) is noted in docs/STATUS.md as the next step.
