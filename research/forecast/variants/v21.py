"""Forecast v2.1: v2's own switches (settings forecast.v2, levelmodel.DEFAULT_OPTS) as backtest variants.

Each variant is the live engine with forecast.model v2 and one (or more) of the switches turned:

    liquidity      sold_lo (v2) | sold_sure (the certain-sale count) | mix (geometric mean of the two)
    band_growth    legacy (v2: beta over every fitted lag, at most 0.5) | tail (beta over the fitted lags from half the
                   longest one, at most 0.25)
    short_shrink   off (v2) | on (a per-house blend toward the last price at <= 12 h, fitted on its own past pairs by
                   the median absolute error, gone by 24 h)

    PYTHONPATH=src python research/forecast/backtest.py --archives /tmp/arch --data /tmp/datastore \
        --houses 111 113 116 117 120 --universe tracked --forecasters engine_v2 naive_last \
        --variant research/forecast/variants/v21.py:v2_shrink ...

The results are in docs/MODEL.md, "Forecast v2.1".
"""

from __future__ import annotations


def _v2(**opts):
    def fn(hist, view, now, horizons, env):
        return env.engine(view, hist, now, horizons, model="v2", v2_opts=opts)
    fn.__doc__ = "engine_v2 with forecast.v2 " + ", ".join(f"{k}={v}" for k, v in opts.items())
    return fn


v2_sure = _v2(liquidity="sold_sure")
v2_mix = _v2(liquidity="mix")
v2_tail = _v2(band_growth="tail")
v2_shrink = _v2(short_shrink="on")
v2_tail_shrink = _v2(band_growth="tail", short_shrink="on")
