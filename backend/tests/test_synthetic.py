from app.schemas import ProjectIn, ProjectOut
from app.synthetic import TODAY, generate


def test_same_seed_same_data_different_seed_different_data():
    assert generate(100, seed=5) == generate(100, seed=5)
    assert generate(100, seed=5) != generate(100, seed=6)


def test_every_row_passes_the_api_validation_and_is_unique():
    rows = generate(1000)
    for r in rows:
        ProjectIn(**r)
    assert len({(r["name"], r["region"], r["planned_start"]) for r in rows}) == 1000


def test_outcomes_only_on_completed_projects_and_never_in_the_future():
    for r in generate(1000):
        if r["status"] == "completed":
            assert r["actual_end"] and r["actual_end"] <= TODAY and r["actual_cost"] is not None
        else:
            assert r["actual_end"] is None and r["actual_cost"] is None


def test_outcomes_are_a_realistic_mix():
    done = [ProjectOut(id=1, **r) for r in generate(2000) if r["status"] == "completed"]
    assert 0.35 < sum(p.delayed for p in done) / len(done) < 0.75
    assert 0.35 < sum(p.overrun for p in done) / len(done) < 0.85


def test_risk_drivers_matter():
    done = [ProjectOut(id=1, **r) for r in generate(3000) if r["status"] == "completed"]
    mean = lambda xs: sum(xs) / len(xs)
    high = [p.delay_days for p in done if p.change_orders >= 4 and p.funding_delay_days > 60]
    low = [p.delay_days for p in done if p.change_orders == 0 and p.funding_delay_days == 0]
    assert mean(high) > mean(low) + 30
