"""The callout replay (replay.py): it reads only what was known at each hour, and scores each claim strictly."""
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pandas as pd

from wowgold import replay as rp
from wowgold.config import Settings

T0 = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
META = {1: {"name": "Thick Leather"}, 2: {"name": "Soul Dust"}, 3: {"name": "Maker's Spark"}}


def snaps(item, prices, start=T0, sold=5, d10=500):
    """One snapshot an hour at :05 from `start`."""
    return [{"ts": pd.Timestamp(start + timedelta(hours=i, minutes=5)), "item": item, "min": float(p), "qty": 100.0,
             "sold_lo": float(sold), "d10": float(d10)} for i, p in enumerate(prices)]


class FakeStore:
    def __init__(self, root="/nonexistent"):
        from pathlib import Path
        self.root = Path(root)

    def read_json(self, rel, default=None):
        return default

    def load_daily(self, house, months=24):
        return pd.DataFrame({"day": ["2026-12-08", "2026-12-09", "2026-12-10"], "item": [1, 1, 1],
                             "min_med": [500, 510, 900]})

    def load_hourly(self, house, days=21, items=None, end=None, columns=None):
        return HIST.hourly.copy()


def hist_of(rows, events=(), inv_versions=(), gold=None, merchant=None):
    h = pd.DataFrame(rows)
    return rp.History(store=FakeStore(), settings=Settings({}), paths=SimpleNamespace(config=None, research=None),
                      house=114, meta=META, hourly=h, events=list(events), inv_versions=list(inv_versions),
                      gold=gold or {}, level={}, merchant=merchant or {})


HIST = hist_of(snaps(1, [500] * 48))


def test_as_of_reads_nothing_later():
    t = T0 + timedelta(hours=30)          # Dec 11 06:30 UTC: market day Dec 10 is still open
    h = hist_of(snaps(1, [500] * 48), gold={"points": [["2026-12-09", 10], ["2026-12-10", 20], ["2026-12-11", 30]]})
    st = rp.AsOf(h, t, {"chars": {}})
    assert st.closed == "2026-12-09"
    assert list(st.load_daily(114)["day"]) == ["2026-12-08", "2026-12-09"]
    assert st.read_json("state/gold_history.json")["points"] == [["2026-12-09", 10]]
    assert st.read_json("ledger/inventory.json") == {"chars": {}}


def test_inventory_synced_then_proxy():
    inv = {"chars": {"a": {"bags": {"items": {"1": 7}}}}}
    ev = [{"e": "post", "item": 1, "qty": 20, "t": (T0 + timedelta(hours=10)).timestamp()}]
    h = hist_of(snaps(1, [500] * 48), events=ev, inv_versions=[(T0 + timedelta(hours=24), inv)])
    got, src = h.inventory_at(T0 + timedelta(hours=2))
    assert src == "proxy" and got["chars"]["proxy"]["bags"]["items"] == {"1": 20}    # posted within 72h
    got, src = h.inventory_at(T0 + timedelta(hours=25))
    assert src == "synced" and got is inv


def test_sell_now_holds_only_if_the_price_stays_and_sells():
    t = T0 + timedelta(hours=10, minutes=30)
    up = hist_of(snaps(1, [500] * 11 + [800] * 6 + [500] * 10))
    ok, _ = rp.holds(up, 1, 799, t)
    assert ok is True
    blip = hist_of(snaps(1, [500] * 11 + [800, 500, 500, 500] + [500] * 10))
    ok, why = rp.holds(blip, 1, 799, t)
    assert ok is False and "fell" in why
    dead = hist_of(snaps(1, [500] * 11 + [800] * 6, sold=0))
    assert rp.holds(dead, 1, 799, t)[0] is False
    assert rp.holds(hist_of(snaps(1, [500] * 11)), 1, 799, t)[0] is None   # nothing after it: unscored


def test_buy_scores():
    t = T0 + timedelta(hours=10, minutes=30)
    cheap = hist_of(snaps(2, [500] * 11 + [300] * 2 + [500] * 80))
    v, w, _ = rp._score_buy(cheap, 2, 300, 10, t)
    assert v == "right" and w > 0
    falling = hist_of(snaps(2, [500] * 11 + [300] * 2 + [200] * 80))
    assert rp._score_buy(falling, 2, 300, 10, t)[0] == "wrong"           # waiting paid
    gone = hist_of(snaps(2, [500] * 11 + [500] * 80))
    assert rp._score_buy(gone, 2, 300, 10, t)[0] == "wrong"              # not there an hour on


def test_flip_needs_his_own_merchant_price():
    t = T0 + timedelta(hours=10, minutes=30)
    h = hist_of(snaps(3, [20_000] * 30), merchant={3: 5_000}, gold={"points": [["2026-12-09", 300_000]]})
    v, w, why = rp._score_flip(h, 3, 20_000, 25_000, 50, t)
    assert v == "wrong" and w == (5_000 - 20_000) * 15 and "50s" in why   # 30g buys 15 of them
    h.merchant[3] = 25_000
    assert rp._score_flip(h, 3, 20_000, 25_000, 50, t)[0] == "right"
    h.merchant.clear()
    assert rp._score_flip(h, 3, 20_000, 25_000, 50, t)[0] == "unscored"


def test_run_sends_each_key_once_caps_and_skips_dead_hours():
    rows = snaps(1, [500] * 6) + snaps(1, [500] * 6, start=T0 + timedelta(hours=12))   # a 6-hour gap
    h = hist_of(rows)
    h.settings = Settings({"coach": {"discord_max_per_check": 2, "discord_hour": 8}})

    def rules(r, store, meta, settings):
        return [{"key": f"k{i}", "title": "t", "text": "", "claim": {"rule": "x", "kind": "state"}} for i in range(3)]

    res = rp.run(h, T0, T0 + timedelta(hours=18), rules=rules, page=lambda st, day: {"as_of": day})
    assert [x.key for x in res["sent"]] == ["k0", "k1", "k2"]            # two in the first check, one in the next
    assert res["live"] < res["checks"]                                   # no checks while no snapshot was fresh
    assert all(x.verdict == "right" for x in res["sent"])
    assert "Callout replay" in rp.render(res)


def test_noise_is_wrong_or_worth_under_the_floor():
    x = rp.Sent(T0, "k", "t", "", {"kind": "sell_now"}, "synced", verdict="right", worth=4_000)
    assert rp.is_noise(x)
    x.worth = 6_000
    assert not rp.is_noise(x)
    assert not rp.is_noise(rp.Sent(T0, "k", "t", "", {"kind": "step"}, "synced", verdict="right"))
    assert rp.is_noise(rp.Sent(T0, "k", "t", "", {"kind": "step"}, "synced", verdict="unscored"))


def test_market_day():
    assert rp.market_day(datetime(2026, 12, 10, 9, 59, tzinfo=timezone.utc)) == date(2026, 12, 9)
    assert rp.market_day(datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)) == date(2026, 12, 10)
