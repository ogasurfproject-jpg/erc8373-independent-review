"""A separate description of a refused sample. Never produces an accepted report."""
REASON = "witness-head.json: signature doesn't verify"


def classify(e):
    """Classify observed evidence on fixed controls. Failure alone is ambiguous."""
    if not e["has_head"]:
        return "NO_SIGNED_HEAD"
    if e["supplied"] == "absent":
        return "NO_PIN"
    if e["supplied"] != "well_formed":
        return "MALFORMED_PIN"
    if e["pin_verifies"] is not True and e["bundled_verifies"] is not True:
        return "UNRESOLVED"
    if e["bound_snapshot"] is not True:
        return "SNAPSHOT_MISMATCH"
    if e["pin_verifies"] is True:
        return "VERIFIED_PIN"
    if e["pin_verifies"] is False and e["same_key"] is False and e["bundled_verifies"] is True:
        return "KEY_CONFLICT"
    return "UNRESOLVED"


def diagnostic(exit_code, detail, obs, principal, phone):
    """Only for the five pinned phone-only samples. Never a retry of the CLI."""
    if (exit_code != 2 or detail != REASON or classify(obs["witness"]) != "KEY_CONFLICT"
            or obs["phone_valid"] is not True):
        return None
    phone_ok = phone == "MATCH"
    # A verified phone log supports bounded observations in its internal order.
    # The witness log is never used here to certify a time or an event.
    return {
        "exit": 2, "decision": "REFUSED", "reason": "KEY_CONFLICT",
        "principal_pin": principal, "phone_pin": phone,
        "trusted_witness_time": False,
        "statement": obs["statement"] if phone_ok and principal == "MATCH" else None,
        "phone_log": {k:obs[k] for k in ("denied_new","denied_open")} if phone_ok else None,
        "witness": {"source":"untrusted_snapshot","later_rows":obs["later_rows"]},
    }
