"""The lab: a tournament of simulated betters (docs/LAB.md).

  panel    one bar per market day per item (lowest listing, typical price, listings, sales), item groups, days to
           the next event that moves each item; scan spikes blanked; nothing from after a day leaks into it
  genome   strategy families, their parameters, random genomes, mutation and crossover
  signals  what each family wants to buy at the close of a day (features shared across betters)
  engine   a better's book: limit orders, fills, exits, the AH cut, equity marked to market
  evolve   fitness, the luck band from the random controls, the next generation
  lab      load and save the population on the data branch, bootstrap, step day by day, summaries for the site

Nothing here touches the game or real gold.
"""
