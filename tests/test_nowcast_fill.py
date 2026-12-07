"""Months of the current quarter not out yet: level of the last month x normal seasonality (07.12.2026)."""
import pandas as pd

from macromodel import nowcast as N


def test_fill_stays_in_quarter_and_uses_seasonality():
    for name in ("IND_B", "AGRO", "FREIGHT"):
        f = N.quarter_fill(name)
        last = N.monthly_yoy(name).index.max()
        assert all(m > last and m.asfreq("Q") == last.asfreq("Q") for m in f.index)
    # constant y/y would hold only if last year's month-on-month equals the norm
    f = N.quarter_fill("IND_B")
    if len(f):
        assert not all(abs(v - N.monthly_yoy("IND_B").iloc[-1]) < 1e-9 for v in f.values)


def test_no_fill_without_month_on_month_data():
    assert N.quarter_fill("PPI").empty and N.quarter_fill("CONSTR").empty
