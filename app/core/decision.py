# PROVISIONAL thresholds. The real policy engine replaces this later, and the
# numbers must be tuned on validation data only (never on the test set).
SUSPICIOUS_AT = 40
BLOCKED_AT = 70


def decide(score: float) -> str:
    if score >= BLOCKED_AT:
        return "Blocked"
    if score >= SUSPICIOUS_AT:
        return "Suspicious"
    return "Allowed"