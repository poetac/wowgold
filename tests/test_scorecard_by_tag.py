"""forecast.scorecard_by_tag: which kinds of goods the forecasts get right, against standing still."""
import numpy as np

from wowgold.forecast import scorecard_by_tag


def _scores(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for d in range(6):
        made = f"2026-12-0{d + 1}T12:00:00+00:00"
        for i in range(60):
            naive = rng.normal(0, 0.10)
            if i < 30:      # "good": the forecast removes most of the move
                err = naive * 0.3 + rng.normal(0, 0.01)
            else:           # "bad": the forecast adds a wrong lift on top
                err = naive - 0.08 + rng.normal(0, 0.01)
            rows.append({"item": i, "label": "+1d", "made": made, "log_err": err, "naive_err": naive})
    return rows


def _tags(i):
    return {"good"} if i < 30 else {"bad"}


def test_a_tag_that_helps_and_one_that_hurts():
    out = scorecard_by_tag(_scores(), _tags)
    by = {r["tag"]: r for r in out["rows"]}
    assert by["good"]["verdict"] == "helps" and by["good"]["gain"] > 0.03
    assert by["bad"]["verdict"] == "hurts" and by["bad"]["gain_range"][1] < 0
    assert by["bad"]["bias"] < -0.03                      # the forecast ran high: actual under it
    assert out["hurts"] == ["bad +1d"]
    assert out["rows"][0]["tag"] == "bad"                 # worst first


def test_too_few_days_or_rows_say_nothing():
    rows = [r for r in _scores() if r["made"].startswith("2026-12-01")]
    assert scorecard_by_tag(rows, _tags)["rows"] == []
    assert scorecard_by_tag([], _tags) == {"rows": []}
