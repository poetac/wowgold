"""research.find_event_studies: the realized bump per tag after an event, measured only once its peak window closed."""
from datetime import datetime, timedelta, timezone

import pandas as pd

from wowgold.calendar import Calendar, Event
from wowgold.forecast import Priors
from wowgold.research import find_event_studies

START = datetime(2026, 12, 9, 23, 0, tzinfo=timezone.utc)
PRIORS = Priors({"event_types": {"raid_unlock": {"tags": {
    "early": {"runup": 0.10, "lead_days": 10, "peak_days": -1},
    "late": {"runup": 0.30, "lead_days": 14, "peak_days": 14}}}}})


def _world(now):
    items = {i: ("early" if i < 10 else "late" if i < 20 else "plain") for i in range(60)}
    view = pd.DataFrame({"tags": [[t] for t in items.values()], "qty_med": 100.0}, index=list(items))
    rows = []
    day = START - timedelta(days=30)
    while day <= now:
        for i, t in items.items():
            lift = 0.5 if (t == "early" and abs((day - START).days + 1) <= 2) else 0.0
            rows.append({"day": day.strftime("%Y-%m-%d"), "item": i, "mkt_avg": 1000 * (1 + lift)})
        day += timedelta(days=1)
    return view, pd.DataFrame(rows)


def test_a_tag_is_measured_only_after_its_peak_window():
    now = START + timedelta(days=13)              # Dec 22: two days of the late tag's window are in
    view, daily = _world(now)
    cal = Calendar([Event(id="raids", name="Raids", type="raid_unlock", start=START)], [])
    found = find_event_studies(pd.DataFrame(), daily, view, cal, PRIORS, now)
    tags = {f["evidence"]["tag"] for f in found}
    assert tags == {"early"}                       # "late" peaks Dec 23: its window (Dec 21-25) is still open
    later = START + timedelta(days=18)
    view, daily = _world(later)
    found = find_event_studies(pd.DataFrame(), daily, view, cal, PRIORS, later)
    assert "late" in {f["evidence"]["tag"] for f in found}     # measured flat against a +35% prior: a finding
