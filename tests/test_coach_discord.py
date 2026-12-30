"""The coach on Discord (coach_discord.py): what earns a callout, that each state goes out once, and the card."""
from datetime import date, datetime, timezone
from types import SimpleNamespace

from wowgold import coach, coach_discord as cd, hold_sell
from wowgold.config import Settings

C = 10_000


class FakeStore:
    def __init__(self, vend=None):
        self.vend = vend or {}

    def read_json(self, path, default=None):
        return self.vend if path == "static/vendor_prices.json" else default

    def load_items_meta(self):
        return META


class FakePrices:
    def __init__(self, prices):
        self.prices = prices

    def price(self, h, name, day):
        return self.prices.get(name, 100)   # 1s a unit


class FakeDiscord:
    def __init__(self):
        self.state, self.posts, self.enabled = {}, [], True

    def _fresh(self, key, hours):
        return key not in self.state

    def _mark(self, key):
        self.state[key] = "x"

    def post(self, payload):
        self.posts.append(payload)
        return True


META = {101: {"name": "Thick Leather"}, 102: {"name": "Rugged Leather"}, 1: {"name": "Copper Rod"}}
STAGE1 = {}                                                   # every material at 1s


def r_of(**kw):
    r = {"as_of": date(2026, 12, 14), "house": 114, "gold": 25 * C, "level": 46, "price_day": "2026-12-12",
         "chars": [{"level": 46, "profs": [("Enchanting", 1, 75), ("Skinning", 279, 300)]}],
         "main_tailor": False, "kit_core": 23 * C, "kit_median": 25 * C, "moon": 45 * C, "moon_trend": -0.19,
         "cards": [], "callouts": [], "events": [], "pace": {7: {"per_day": 9 * C}}, "level_eta": {7: date(2026, 12, 30)},
         "cases": [], "trigger": {}, "kit_range": None,
         "hold_sell": {"rows": [
             {"good": "Thick Leather", "item": 101, "price": 522, "call": hold_sell.SELL_DAILY, "drift": -0.25,
              "houses": 7, "h_down": 6},
             {"good": "Rugged Leather", "item": 102, "price": 1400, "call": hold_sell.HOLD, "drift": 0.05,
              "houses": 7, "h_down": 1}]},
         "_px": FakePrices(STAGE1),
         "_inv": {"chars": {"a": {"bags": {"items": {"101": 51, "102": 40}}}}}}
    r.update(kw)
    return r


def keys(r, settings=None):
    return [c["key"] for c in cd.callouts(r, FakeStore(), META, settings or Settings({}))]


def test_training_level_and_costs():
    assert cd.training_level(45) is None
    assert cd.training_level(47) == 46
    t = cd.training(50)
    assert t["heal_cost"] == 5 * 20_000 and "Flash Heal 6" in t["heal"]


def test_callouts_now():
    k = keys(r_of(main_tailor=True))
    assert "coach:train:46" in k
    assert "coach:enchant:130" in k                 # about 3.2g of materials at 1s each: affordable
    assert "coach:held:101:SELL DAILY" in k         # 51 Thick Leather, 2g 66s, sell
    assert not any(x.startswith("coach:held:102") for x in k)   # a hold is not called out
    assert "coach:tailoring_trigger" not in k and "coach:kit_cheap:2026-12-08" not in k


def test_training_only_near_its_level():
    assert "coach:train:46" not in keys(r_of(level=47 + 1))   # 48 is its own level
    assert "coach:train:48" in keys(r_of(level=48))
    assert not any(x.startswith("coach:train") for x in keys(r_of(level=47, chars=[])) if x != "coach:train:46")


def test_enchanting_stage_needs_gold_and_level():
    assert "coach:enchant:130" not in keys(r_of(gold=10))


def test_enchanting_waits_for_the_tailoring_switch():
    """Dec 20: Enchanting 200 to 250 was "affordable" at 12g of his 17g 80s while the gold step put the 40g
    Tailoring switch ahead of it. Until the switch is done, its gold is spoken for."""
    assert "coach:enchant:130" not in keys(r_of(gold=25 * C))                  # 25g < 40g switch + 3g stage
    assert "coach:enchant:130" in keys(r_of(gold=45 * C))
    assert "coach:enchant:130" in keys(r_of(gold=25 * C, main_tailor=True))
    late = r_of(chars=[{"level": 55, "profs": [("Enchanting", 280, 300)]}], level=55, main_tailor=True, gold=100 * C)
    assert "coach:enchant:300" in keys(late)       # before 60 (owner, Dec 28); it waited for 60 until then


def test_enchanting_stage_counts_the_rank_it_needs():
    """Dec 17: 200 to 250 was "affordable" at 9g 69s for 7g 12s of materials, though it can't pass 225 without the
    5g Artisan rank the page listed beside it. The rank's fee is part of the stage's price. (Since Dec 30 the stages
    split at 225, so the stage that needs Artisan is 225 to 276.)"""
    from pathlib import Path
    cfg = Path(__file__).resolve().parents[1] / "config"
    at225 = dict(chars=[{"level": 47, "profs": [("Enchanting", 225, 225)]}], level=47, _config=cfg)
    cost = None
    for gold in (3 * C, 100 * C):
        got = [c for c in cd.callouts(r_of(gold=gold, **at225), FakeStore(), META, Settings({}))
               if c["key"] == "coach:enchant:276"]
        if gold == 3 * C:
            assert not got                    # 1s a material is about 1g 84s, under 3g, but Artisan is 5g more
        else:
            cost = got[0]["claim"]["cost"]
            assert "plus 5g for Artisan" in got[0]["text"] and "Jan 1 Mooncloth" in got[0]["text"]
    assert cost is not None and cost > 5 * C


def test_held_floor():
    s = Settings({"coach": {"held_min_copper": 30_000}})
    assert not any(x.startswith("coach:held") for x in keys(r_of(), s))


def test_plan_conditions():
    k = keys(r_of(gold=140 * C, kit_core=18 * C, moon=10 * C))
    assert {"coach:tailoring_trigger", "coach:kit_cheap:2026-12-08", "coach:mooncloth_floor"} <= set(k)
    k = keys(r_of(level=60, gold=950 * C))
    assert "coach:level60" in k and "coach:epic" in k
    k = keys(r_of(cards=[{"id": "P1", "status": "due to score", "decision": "x"}, {"id": "P2", "status": "open",
                                                                                     "decision": "y"}]))
    assert "coach:card:P1:due to score" in k and not any("P2" in x for x in k)


def test_card_lines():
    p = cd.card(r_of(), FakeStore(), META, Settings({}))
    text = p["embeds"][0]["description"]
    assert "**Gold** 25g" in text and "**Level** 46" in text
    assert "Enchanting 1 to 130" in text and "you have it" in text
    assert "51 Thick Leather" in text and "Rugged Leather" not in text
    assert "**Calls** " + coach.NO_CALLS in text


def test_send_once_per_state(monkeypatch):
    r = r_of(main_tailor=True)
    paths = SimpleNamespace(config=None, research=None)
    d, s = FakeDiscord(), Settings({"coach": {"discord_max_per_check": 2}})
    now = datetime(2026, 12, 14, 16, 0, tzinfo=timezone.utc)      # 9 am Phoenix
    n = cd.send(d, FakeStore(), s, paths, now, r=r)
    assert n == 3                                                  # the card and 2 of 3 callouts
    assert d.posts[0]["embeds"][0]["title"].startswith("Coach,")
    d.state.pop("coach:check")
    n = cd.send(d, FakeStore(), s, paths, now, r=r)
    assert n == 1                                                  # the third callout; the card not again
    d.state.pop("coach:check")
    assert cd.send(d, FakeStore(), s, paths, now, r=r) == 0       # nothing changed: nothing sent


def test_send_quiet_before_the_hour_and_when_off():
    d = FakeDiscord()
    early = datetime(2026, 12, 14, 13, 0, tzinfo=timezone.utc)    # 6 am Phoenix
    paths = SimpleNamespace(config=None, research=None)
    cd.send(d, FakeStore(), Settings({}), paths, early, r=r_of())
    assert not any(p["embeds"][0]["title"].startswith("Coach,") for p in d.posts)
    d2 = FakeDiscord()
    assert cd.send(d2, FakeStore(), Settings({"coach": {"discord": False}}), paths, early, r=r_of()) == 0
    assert d2.posts == []


def test_money():
    assert cd.g(25 * C + 600) == "25g 06s"
    assert cd.g(360) == "3s 60c"
    assert cd.g(None) == "unknown"


def test_held_needs_a_weeks_stake():
    # 51 units at 5s 22c falling 22% a week: about 5g 90s at stake. At -2% a week: 53s, under a 1g floor.
    r = r_of()
    assert "coach:held:101:SELL DAILY" in keys(r)
    r["hold_sell"]["rows"][0]["drift"] = -0.02
    assert "coach:held:101:SELL DAILY" not in keys(r, Settings({"coach": {"held_min_stake_copper": 10_000}}))
    assert "coach:held:101:SELL DAILY" in keys(r, Settings({"coach": {"held_min_stake_copper": 500}}))


def test_kit_cheap_once_a_raid_week():
    a = keys(r_of(kit_core=18 * C, price_day="2026-12-12"))     # Saturday: the week from Tuesday Dec 8
    b = keys(r_of(kit_core=18 * C, price_day="2026-12-14"))     # Monday: the same week
    c = keys(r_of(kit_core=18 * C, price_day="2026-12-15"))     # Tuesday: a new week
    assert "coach:kit_cheap:2026-12-08" in a and "coach:kit_cheap:2026-12-08" in b
    assert "coach:kit_cheap:2026-12-15" in c


def test_kit_cheap_names_two_weeks_only_with_a_raid_night():
    """Owner, Dec 28: "No rush to first raid". With no raid night set, a cheap kit is a few potions, not two weeks."""
    from datetime import date
    def card(**kw):
        got = cd.callouts(r_of(kit_core=18 * C, price_day="2026-12-12", **kw), FakeStore(), META, Settings({}))
        return next(c for c in got if c["key"].startswith("coach:kit_cheap"))
    assert "two weeks" not in card()["title"] + card()["text"] and "No raid night" in card()["text"]
    assert "buy two weeks" in card(raid_ready={"raid_start": date(2027, 1, 14)})["text"]


def test_rank_up_from_the_profession_files():
    from wowgold.config import Paths
    cfg = Paths().config
    assert cd.rank_up(cfg, "Enchanting", 1, 75, 46) is None              # Journeyman waits for 50
    j = cd.rank_up(cfg, "Enchanting", 50, 75, 46)
    assert j["name"] == "Journeyman" and "Undercity" in j["who"]
    assert cd.rank_up(cfg, "Enchanting", 125, 150, 46)["name"] == "Expert"
    assert "Uldaman" in cd.rank_up(cfg, "Enchanting", 200, 225, 46)["who"]
    assert cd.rank_up(cfg, "Enchanting", 200, 225, 30) is None           # Artisan needs level 35
    assert cd.rank_up(cfg, "Enchanting", 260, 300, 50) is None
    assert cd.rank_up(cfg, "Skinning", 279, 300, 46) is None             # no file: nothing said
    # Dec 26: Josef Gregorian teaches no recipe from 200 up (teaches_to 199) and still trains Expert (ranks_to 225)
    assert "Josef Gregorian" in cd.rank_up(cfg, "Tailoring", 126, 150, 20)["who"]
    assert "Tarren Mill" in cd.rank_up(cfg, "Tailoring", 200, 225, 40)["who"]
    r = r_of(chars=[{"level": 46, "profs": [("Enchanting", 75, 75), ("Skinning", 279, 300)]}], _config=cfg)
    assert "coach:rank:Enchanting:Journeyman" in keys(r)
    from wowgold.favor import Crate
    crate = Crate("Waylaid Crate: Expert Textiles", "expert", False, 15, "Heavy Leather", 20, 5000, 1600, 750)
    road = {"cost": 40_000, "crates": 4, "writs": 3, "rep": 9825, "favor": 165, "crate": crate}
    tgt = {"name": "Recipe: Wicked Smoothie", "favor": 90, "standing": "honored", "skill_ok": True, "why": "drink"}
    fa = {"road": road, "me": {"trade": None, "favor": None}, "targets": [tgt]}
    k = keys(r_of(favor=fa))
    assert any(x.startswith("coach:trade_honored") for x in k) and not any(x.startswith("coach:favor_buy") for x in k)
    assert not any(x.startswith("coach:trade_honored") for x in keys(r_of(favor=fa, gold=1)))            # can't afford it
    done = {**fa, "me": {"trade": {"standing": 6}, "favor": 120}}
    k = keys(r_of(favor=done))
    assert not any(x.startswith("coach:trade_honored") for x in k) and "coach:favor_buy:Recipe: Wicked Smoothie" in k
    poor = {**fa, "me": {"trade": {"standing": 6}, "favor": 50}}
    assert not any(x.startswith("coach:favor_buy") for x in keys(r_of(favor=poor)))


def test_professions_the_plan_holds_until_a_level_get_no_to_do():
    """Dec 25: the gold study found Enchanting past 225 does not pay before 60, and the to-do list still said to
    train Artisan and buy 200 to 250. settings capital.goals.professions_wait holds the named professions (Tailoring is not one: its climb to 300 is staged)."""
    s = Settings({"capital": {"goals": {"professions_wait": {"until_level": 60, "names": ["Enchanting"]}}}})
    assert cd.waits(s, "Enchanting", 53) and not cd.waits(s, "Enchanting", 60)
    assert not cd.waits(s, "First Aid", 53) and not cd.waits(Settings({}), "Enchanting", 53)
    r = r_of(gold=10**7)
    before = keys(r)
    assert any(k.startswith("coach:enchant:") for k in before)
    assert not any(k.startswith("coach:enchant:") for k in keys(r, s))
