# Weekly forecast backtest: one line per run

dev = houses 111 113 116 117 120 (miss = median |error|; skill vs naive_last [95% CI]); forward = houses 114 and 124 on days after a model's freeze (forward.json).

- 2026-12-02 forward v2: nothing to score (no closed origin day after 2026-12-02 with its targets; archives end 2026-11-30)
- 2026-12-02 dev: origins 2026-11-28..2026-11-30 (3 days); +0.25d v2 6.7% / last 6.7% / legacy 10.9%, skill -0.003 [-0.12, +0.03]; +0.5d v2 11.5% / last 13.0% / legacy 15.0%, skill +0.107 [+0.07, +0.13]; +1d v2 16.7% / last 20.0% / legacy 20.1%, skill +0.154 [+0.12, +0.19]; +2d v2 19.8% / last 25.0% / legacy 21.8%, skill +0.191 [+0.14, +0.34]; no targets yet for +3, +5, +7d ([2026-12-02.md](2026-12-02.md))
