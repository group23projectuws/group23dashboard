"""Synthetic project generator (seeded, so every PC gets the same data).

The patterns below are assumptions grounded in the literature the group cites, not measurements:
funding delays and change orders push both delay and cost overrun up (Yeboah, 2019), larger
budgets and some sectors run worse, and regions differ (Coffie and Aigbavboa, 2020). Noise keeps
the relationships imperfect so a model has something real to learn. Models trained on this data
show that the pipeline works; they say nothing about real Ghanaian projects.
"""
import random
from datetime import date, timedelta

TODAY = date(2026, 10, 21)
SECTORS = ["road", "school", "water", "health", "energy", "bridge"]
REGIONS = [
    "Greater Accra", "Ashanti", "Western", "Western North", "Central", "Eastern", "Volta", "Oti",
    "Northern", "Savannah", "North East", "Upper East", "Upper West", "Bono", "Bono East", "Ahafo",
]
SECTOR_BUDGET = {"road": 4.0e6, "school": 8.0e5, "water": 1.5e6, "health": 2.5e6, "energy": 3.5e6, "bridge": 5.0e6}  # median
SECTOR_DELAY = {"road": 30, "school": 5, "water": 15, "health": 20, "energy": 25, "bridge": 40}  # extra days
SECTOR_OVERRUN = {"road": 0.05, "school": 0.0, "water": 0.02, "health": 0.03, "energy": 0.04, "bridge": 0.07}
STATUS_MIX = [("completed", 0.62), ("active", 0.22), ("planned", 0.12), ("cancelled", 0.04)]


def _pick_status(rng: random.Random) -> str:
    r, total = rng.random(), 0.0
    for name, share in STATUS_MIX:
        total += share
        if r < total:
            return name
    return "completed"


def generate(n: int, seed: int = 23) -> list[dict]:
    rng = random.Random(seed)
    region_delay = {r: rng.gauss(0, 15) for r in REGIONS}
    region_overrun = {r: rng.gauss(0, 0.03) for r in REGIONS}
    rows = []
    for i in range(1, n + 1):
        sector, region, status = rng.choice(SECTORS), rng.choice(REGIONS), _pick_status(rng)
        budget = round(SECTOR_BUDGET[sector] * rng.lognormvariate(0, 0.6), -3)
        duration = int(rng.triangular(180, 900, 400))
        if status == "completed":
            planned_end = TODAY - timedelta(days=rng.randint(120, 1700))
            planned_start = planned_end - timedelta(days=duration)
        elif status == "active":
            planned_start = TODAY - timedelta(days=rng.randint(30, duration))
        elif status == "planned":
            planned_start = TODAY + timedelta(days=rng.randint(10, 365))
        else:  # cancelled
            planned_start = TODAY - timedelta(days=rng.randint(100, 1500))
        planned_end = planned_start + timedelta(days=duration)

        change_orders = min(rng.choices(range(8), weights=[30, 25, 18, 12, 8, 4, 2, 1])[0], 7)
        funding_delay = 0 if rng.random() < 0.45 else int(rng.expovariate(1 / 45))
        row = {
            "name": f"{sector.title()} project {i:04d} ({region})",
            "sector": sector, "region": region, "budget": budget,
            "planned_start": planned_start, "planned_end": planned_end,
            "change_orders": change_orders, "funding_delay_days": funding_delay, "status": status,
            "actual_end": None, "actual_cost": None,
        }
        if status == "completed":
            size = (budget / SECTOR_BUDGET[sector]) ** 0.5  # bigger than typical runs worse
            delay = SECTOR_DELAY[sector] * size + 0.6 * funding_delay + 12 * change_orders + region_delay[region] + rng.gauss(-48, 40)
            overrun = (SECTOR_OVERRUN[sector] + 0.025 * change_orders + 0.0004 * funding_delay
                       + 0.03 * (size - 1) + 0.015 + region_overrun[region] + rng.gauss(0, 0.07))
            actual_end = min(planned_end + timedelta(days=round(delay)), TODAY)
            row["actual_end"] = max(actual_end, planned_start + timedelta(days=60))
            row["actual_cost"] = round(budget * max(0.7, 1 + overrun), -2)
        rows.append(row)
    return rows
