"""Each goal number has one source (config/settings.yaml) and every screen reads it (Dec 14 consistency review,
docs/notes/consistency-2026-12-14.md): the epic mount and the Tailoring switch on the coach page and the Discord coach."""
import re
from datetime import date
from pathlib import Path

import yaml

from wowgold import coach, coach_discord as cd
from wowgold.config import Settings

ROOT = Path(__file__).resolve().parents[1]
C = 10_000


def real_settings() -> Settings:
    return Settings(yaml.safe_load((ROOT / "config" / "settings.yaml").read_text(encoding="utf-8")))


def test_settings_state_the_forever_prices():
    n = coach.goal_numbers(real_settings())
    assert n["epic_from_settings"] and n["epic_gold"] == 900 and n["epic_list_gold"] == 1000   # Honored Undercity
    assert n["trigger_gold"] == 95 and n["trigger_skill"] == 230                              # Mooncloth at 230


def test_fallbacks_match_settings():
    # a settings file without the keys gives the same numbers, so a test fixture can't drift from the real plan
    n, f = coach.goal_numbers(real_settings()), coach.goal_numbers(Settings({}))
    assert (f["epic_gold"], f["epic_list_gold"], f["trigger_gold"], f["trigger_skill"]) == \
        (n["epic_gold"], n["epic_list_gold"], n["trigger_gold"], n["trigger_skill"])
    assert not f["epic_from_settings"]


def test_settings_change_reaches_both_screens():
    s = Settings({"capital": {"reserve_goals": [{"id": "riding60", "gold": 700}],
                              "goals": {"tailoring_switch": {"gold": 50, "to_skill": 230}}}})
    r = {"as_of": date(2026, 12, 14), "gold": 60 * C, "level": 46, "main_tailor": False, "chars": [],
         "hold_sell": {}, "cards": [], **coach.goal_numbers(s)}
    page = coach.callouts(r)
    assert any(x.startswith("Tailoring trigger reached") and "(trigger 50g)" in x for x in page)

    class Store:
        def read_json(self, path, default=None):
            return default
    disc = cd.callouts(r, Store(), {}, s)
    trig = [c for c in disc if c["key"] == "coach:tailoring_trigger"]
    assert trig and "the trigger is 50g" in trig[0]["text"] and "to 230" in trig[0]["text"]
    r60 = dict(r, level=60, gold=750 * C)
    assert any(c["key"] == "coach:epic" and "700g" in c["text"] for c in cd.callouts(r60, Store(), {}, s))


def test_no_hard_coded_goal_numbers_in_the_readers():
    # the readers print what settings say: no literal mount price or switch gold in their text
    for f in ("coach.py", "coach_discord.py"):
        src = (ROOT / "src" / "wowgold" / f).read_text(encoding="utf-8")
        body = "\n".join(line.split("#")[0] for line in src.splitlines())
        assert not re.search(r"1,000g, (or )?900g|\b1100g\b|\b135g\b", body), f


def test_income_sim_gates_on_saved_gold_and_pays_the_net_cost():
    from wowgold import income60
    d0 = date(2026, 12, 14)
    setup = {"gold": 95, "cost": 34, "min_level": 0}
    r = income60.simulate(d0, 90 * C, 60, d0, 0.0, 70 * C, 70 * C, False, setup, None, None, 1000 * C)
    # 90g today, 10g a day at 60: 95g is reached on day 1 (100g), the switch takes 34g, not 95g
    assert r["switch"] == date(2026, 12, 15)
    no_cost = income60.simulate(d0, 90 * C, 60, d0, 0.0, 70 * C, 70 * C, False, dict(setup, cost=95), None, None,
                                1000 * C)
    assert r["mount"] < no_cost["mount"]
