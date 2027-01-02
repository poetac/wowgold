"""The accuracy audit of Dec 7, 2026 (docs/notes/accuracy-audit-2026-12-07.md): nothing reaches his phone on an input
that is not verified, every headline alert says where its numbers come from, and a spike is worth what is left of it
by the time he can act."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pandas as pd

from wowgold import anomalies as A
from wowgold import plan as P

NOW = datetime(2026, 12, 7, 21, 10, tzinfo=timezone.utc)
SNAP = NOW - timedelta(minutes=6)
PHX = ZoneInfo("America/Phoenix")


def _view(**cols):
    base = {"qty": 2220, "d5": 532, "snap_hours": 150, "hours": 150}
    base.update(cols)
    return pd.DataFrame([base], index=pd.Index([2318], name="item"))


def _spike(**nums):
    n = {"min": 200.0, "median": 40.0, "held": 52, "sold_day": 4000.0}
    n.update(nums)
    return {"type": "spike", "item": 2318, "name": "Light Leather", "headline": "Light Leather spiked", "detail": "d",
            "action": "List.", "severity": 1.0, "numbers": n, "worth": 20_000}


def test_the_dec_7_spike_alerts_are_worth_what_was_left_three_hours_on():
    """Dec 7: "Light Leather spiked to 5.0x" (2s against 40c, 52 held) said 79s; three hours on the lowest was 80c."""
    a = _spike()
    a.pop("worth")
    assert P.alert_worth(a) == int(52 * (100 - 40) * 0.95)          # 29s 64c, not 79s
    assert A.spike_gain(52, 200, 40) < 5_000                          # under the 50s floor for what he holds
    assert A.spike_gain(10, 70, 40) == 0                              # half the spike under the usual: nothing


def test_a_verified_alert_carries_its_evidence_and_confidence():
    loud, quiet = A.attach_evidence([_spike()], [], _view(), SNAP, NOW, set(), {}, PHX)
    assert len(loud) == 1 and not quiet
    a = loud[0]
    assert a["confidence"] == "high"
    ev = " ".join(a["evidence"])
    assert "2:04 pm snapshot, 6 min before this" in ev and "2,220 listed" in ev
    assert "from 150 hourly snapshots" in ev and "about 4,000 a day" in ev and "Counted at 1s, half the lowest" in ev


def test_an_alert_on_an_old_snapshot_is_not_sent():
    loud, quiet = A.attach_evidence([_spike()], [], _view(), NOW - timedelta(hours=3), NOW, set(), {}, PHX)
    assert not loud and quiet[0]["unverified"] == ["the newest snapshot is 3.0 hours old"]
    assert "Not sent: the newest snapshot is 3.0 hours old." in quiet[0]["action"]


def test_a_spike_without_measured_sales_or_a_day_of_history_is_not_sent():
    loud, quiet = A.attach_evidence([_spike(sold_day=0)], [], _view(snap_hours=12, hours=12), SNAP, NOW, set(), {}, PHX)
    assert not loud
    assert quiet[0]["unverified"] == ["under a day of hourly history for its usual price", "no sales measured"]
    loud, _ = A.attach_evidence([_spike()], [], _view(snap_hours=40, hours=40), SNAP, NOW, set(), {}, PHX)
    assert loud[0]["confidence"] == "medium"


def test_a_flip_is_sent_only_on_his_clients_price_and_says_so():
    flip = {"type": "vendor_arb", "item": 14047, "name": "Runecloth", "headline": "Runecloth under vendor", "detail": "d",
            "action": "Buy.", "severity": 0.9, "seen": SNAP.isoformat(),
            "numbers": {"min": 23, "vendor": 400, "units": 67, "profit": 25_259}}
    meta = {14047: {"sell": 400, "sell_seen": "2026-12-06T04:00:00+00:00"}}
    loud, _ = A.attach_evidence([flip], [], None, None, NOW, {14047}, meta, PHX)
    assert loud and "Merchant price: 4s, from your own game client on 2026-12-06." in loud[0]["evidence"]
    loud, quiet = A.attach_evidence([flip], [], None, None, NOW, set(), meta, PHX)
    assert not loud and quiet[0]["unverified"] == ["its merchant price is not one your game client gave"]


def test_the_discord_embed_shows_the_evidence():
    from wowgold.alerts import Discord

    class Store:
        def read_json(self, *_a, **_k):
            return {}

    sent = []
    d = Discord(Store(), {"alerts.discord": True}, webhook="https://example.invalid/hook")
    d.post = lambda payload: sent.append(payload) or True
    a, _ = A.attach_evidence([_spike()], [], _view(), SNAP, NOW, set(), {}, PHX)
    assert d.anomalies(a, day="2026-12-07") == 1
    desc = sent[0]["embeds"][0]["description"]
    assert "**Evidence:**\n• Price: lowest 2s in the 2:04 pm snapshot" in desc and desc.endswith("**Confidence:** high")


def test_a_spike_on_a_dead_market_stays_off_his_phone():
    """Dec 30: "Craftsman's Writ: Golden Scale Gauntlets spiked to 637x" (49s against 8c, 20 held, 5 a day at the usual
    price) went to his phone 7 times in December; the whole market trades under 1s a day and none sold at the spike."""
    units = A.spike_units(5.4, 8, 4900)
    assert units < 0.1
    assert A.spike_gain(min(20, 5.4, units), 4900, 8) < 5_000
    # a real spike on a busy good keeps its units: Long Elegant Feather, Dec 22 (10 held, ~1,000 a day at 18s)
    assert A.spike_units(1036, 1795, 20640) > 10
