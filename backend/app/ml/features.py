"""Model features. Only values known before a project finishes; actual_end and actual_cost never appear here (contract section 2)."""
import math

import pandas as pd

CATEGORICAL = ["sector", "region"]
# No start date: finished projects all began earlier than unfinished ones, so a date feature would extrapolate.
NUMERIC = ["log_budget", "duration_days", "change_orders", "funding_delay_days"]
FEATURES = CATEGORICAL + NUMERIC


def to_row(p) -> dict:
    """Feature row from a Project or a dict with the same fields."""
    get = (lambda k: p[k]) if isinstance(p, dict) else (lambda k: getattr(p, k))
    return {
        "sector": get("sector"), "region": get("region"),
        "log_budget": math.log1p(get("budget")),
        "duration_days": (get("planned_end") - get("planned_start")).days,
        "change_orders": get("change_orders"), "funding_delay_days": get("funding_delay_days"),
    }


def frame(projects) -> pd.DataFrame:
    return pd.DataFrame([to_row(p) for p in projects], columns=FEATURES)
