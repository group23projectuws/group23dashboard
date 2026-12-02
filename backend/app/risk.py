"""Risk bands from a model score (0 to 1). Cut-offs are the contract's starting values (section 1)."""

MEDIUM_FROM = 0.33
HIGH_FROM = 0.66


def band_for(score: float) -> str:
    if score >= HIGH_FROM:
        return "High"
    if score >= MEDIUM_FROM:
        return "Medium"
    return "Low"
