"""Thumbs on market alerts (alert_feedback): labels, the suppress-only gate, the sent log, one message per alert."""

from datetime import datetime, timedelta, timezone

from wowgold import alert_feedback as AF
from wowgold import alerts
from wowgold.store import Store

NOW = datetime(2026, 12, 20, 18, 0, tzinfo=timezone.utc)


class S:
    def __init__(self, **kw):
        self.kw = kw

    def get(self, k, d=None):
        return self.kw.get(k, d)


def _store(tmp_path):
    return Store(tmp_path / "data", tmp_path / "cache")


def _tap(store, uid, at, **label):
    store.append_jsonl(AF.FEEDBACK, [{"uid": uid, "mid": "1", "seen_at": at.isoformat(), "up": False, "down": False,
                                      "clock": False, **label}])


def test_names_and_footers_round_trip():
    a = {"id": "spike:264121:2026-12-05", "type": "spike", "item": 264121}
    uid = AF.uid_of(a, "2026-12-05")
    assert uid == "spike:264121:2026-12-05"
    assert AF.uid_of({"type": "market_move", "item": 0}, "2026-12-05") == "market_move:0:2026-12-05"
    msg = {"embeds": [{"title": "x", "footer": AF.footer(uid)}]}
    assert AF.ref_of(msg) == uid and AF.ref_of({"embeds": [{"footer": {"text": "Scout report"}}]}) is None
    assert AF.parse_uid(uid) == ("spike", 264121, "2026-12-05")


def test_reasons_from_his_words():
    assert AF.reason_code("no, way too small for the trip") == "too_small"
    assert AF.reason_code("that's soulbound, I'm wearing it") == "not_held"
    assert AF.reason_code("Booty Bay is too far") == "too_far"
    assert AF.reason_code("it was gone when I logged in") == "stale"
    assert AF.reason_code("lol") == "other"


def test_one_grumpy_evening_never_quiets_a_kind_of_alert(tmp_path):
    """Five 👎 on spikes in one evening: P(useful < 0.35) is high enough, but they came on one market day."""
    st = _store(tmp_path)
    for i in range(5):
        _tap(st, f"spike:{100 + i}:2026-12-19", NOW - timedelta(hours=20), down=True)
    g = AF.gate(st, S(), NOW)
    assert g["types"]["spike"]["down"] == 5 and g["types"]["spike"]["state"] == "open" and not g["demoted"]
    assert ["spike", 100] in g["muted"]                    # each item he turned down is muted for 3 days


def test_a_kind_he_keeps_turning_down_is_quieted_then_earns_its_way_back(tmp_path):
    st = _store(tmp_path)
    for i, day in enumerate(("2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-18", "2026-12-19")):
        _tap(st, f"supply_drop:{200 + i}:{day}", NOW - timedelta(days=2), down=True)
    g = AF.gate(st, S(), NOW)
    assert g["demoted"] == ["supply_drop"] and g["changes"][0]["to"] == "demoted"
    assert st.read_json(AF.GATE_STATE)["types"]["supply_drop"]["state"] == "demoted"
    assert AF.gate(st, S(), NOW)["changes"] == []          # logged once, not every run
    # the probes he 👍s bring it back (hysteresis: restored only once P(useful < 0.35) is under 0.40)
    for i in range(4):
        _tap(st, f"supply_drop:{300 + i}:2026-12-20", NOW, up=True)
    g = AF.gate(st, S(), NOW)
    assert g["demoted"] == [] and g["types"]["supply_drop"]["state"] == "open"
    assert len(st.read_jsonl(AF.GATE_LOG)) == 2


def test_the_gate_only_quiets(tmp_path):
    loud = [{"type": "spike", "item": 1, "id": "spike:1:2026-12-20", "headline": "a"},
            {"type": "vendor_arb", "item": 2, "id": "vendor_arb:2:2026-12-20", "headline": "b"}]
    g = {"enabled": True, "demoted": ["spike"], "muted": [["vendor_arb", 2]], "probe": 0.0}
    keep, quiet = AF.apply(loud, [{"type": "crash", "item": 3, "headline": "c"}], g, "2026-12-20")
    assert keep == [] and [a["headline"] for a in quiet] == ["a", "b", "c"] and all(a["quiet"] for a in quiet[:2])
    # a demoted type's probe still goes out, marked
    keep, _ = AF.apply(loud[:1], [], dict(g, probe=1.0), "2026-12-20")
    assert keep[0]["probe"]
    # off: nothing moves
    assert AF.apply(loud, [], {"enabled": False}, "2026-12-20") == (loud, [])
    assert AF.gate(_store(tmp_path), S(**{"alerts.feedback": {"enabled": False}}), NOW)["enabled"] is False


def test_probes_are_one_in_four_and_stable():
    uids = [f"spike:{i}:2026-12-20" for i in range(2000)]
    share = sum(AF.is_probe(u, 0.25) for u in uids) / len(uids)
    assert 0.2 < share < 0.3 and AF.is_probe(uids[7], 0.25) == AF.is_probe(uids[7], 0.25)


def test_ignoring_an_alert_is_not_a_thumbs_down(tmp_path):
    st = _store(tmp_path)
    AF.record_sent(st, [{"type": "spike", "item": 1, "id": "spike:1:2026-12-20", "worth": 6000},
                        {"type": "vendor_arb", "item": 2, "id": "vendor_arb:2:2026-12-20", "worth": 25000}], NOW, "2026-12-20")
    _tap(st, "vendor_arb:2:2026-12-20", NOW, up=True)
    g = AF.gate(st, S(), NOW)
    s = AF.summary(st, NOW, g)
    assert s["sent"] == 2 and s["up"] == 1 and s["down"] == 0 and s["untapped"] == 1
    assert "spike" not in g["types"]                       # no tap, no label
    assert AF.summary_line(s) == "Alert taps (30 d): 2 sent · 👍1 👎0 🕒0"
    assert AF.summary_line({"sent": 0}) is None


def test_each_alert_is_its_own_message_and_names_itself(tmp_path):
    class D(alerts.Discord):
        @property
        def enabled(self):
            return True

        def post(self, payload):
            self.posted.append(payload)
            return True

    d = D(_store(tmp_path), {}, webhook="https://example.invalid/hook")
    d.posted = []
    items = [{"type": "vendor_arb", "item": 14047, "id": "vendor_arb:14047:2026-12-04", "severity": 0.9,
              "headline": "Runecloth under vendor", "detail": "d", "action": "a"},
             {"type": "spike", "item": 264121, "id": "spike:264121:2026-12-04", "severity": 1.0, "probe": True,
              "headline": "Writ spiked", "detail": "d", "action": "a", "numbers": {"held": 18}}]
    assert d.anomalies(items, day="2026-12-04") == 2 and len(d.posted) == 2
    assert [AF.ref_of(p) for p in d.posted] == ["vendor_arb:14047:2026-12-04", "spike:264121:2026-12-04"]
    assert "Nixxle is checking" in d.posted[1]["embeds"][0]["description"]
    assert [a["item"] for a in d.sent_alerts] == [14047, 264121]
    assert d.anomalies(items, day="2026-12-04") == 0        # re-alert waits 12 hours, as before
