from common import *
n2i=name2id()
L=["Mooncloth","Felcloth","Runecloth","Bolt of Runecloth","Mageweave Cloth","Bolt of Mageweave","Strange Dust","Soul Dust","Vision Dust","Dream Dust","Illusion Dust",
"Lesser Mystic Essence","Greater Mystic Essence","Lesser Nether Essence","Greater Nether Essence","Lesser Eternal Essence","Greater Eternal Essence",
"Small Glimmering Shard","Large Glimmering Shard","Small Glowing Shard","Large Glowing Shard","Small Radiant Shard","Large Radiant Shard","Small Brilliant Shard","Large Brilliant Shard","Nexus Crystal",
"Major Mana Potion","Greater Mageblood Elixir","Mageblood Elixir","Mageblood Potion","Flask of Distilled Wisdom","Greater Cleric's Elixir","Dark Rune","Sage's Tea","Lesser Mana Oil","Major Mender's Potion","Elixir of the Sages","Greater Fire Protection Potion","Brilliant Mana Oil",
"Thorium Bar","Thorium Ore","Arcane Crystal","Black Lotus","Kingsblood","Gromsblood","Sungrass","Golden Sansam","Dreamfoil","Mountain Silversage","Plaguebloom","Icecap","Arthas' Tears","Blindweed","Ghost Mushroom","Purple Lotus","Firebloom","Arcanite Bar","Truesilver Bar","Mithril Bar"]
for n in L: print(n, n2i.get(n.lower()))
