"""Rule engine: compares a student profile with each scheme's criteria.

Each scheme gets one of three verdicts:
  eligible      every rule passes
  check         nothing fails, but something needs confirming
                (e.g. "not sure" answers, or marks while results are pending)
  not_eligible  at least one rule fails, with the reasons listed
"""

NUMERIC = {"income", "marks", "class10", "disability"}
UNSURE = {"u", "unsure"}


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _threshold(value, profile):
    """A rule value may be a number or {"default": 55, "SC": 50} for category relaxation."""
    if isinstance(value, dict):
        return value.get(profile.get("category"), value.get("default"))
    return value


def check_rule(rule, profile):
    """Return True (pass), False (fail) or None (needs confirmation)."""
    field, op, value = rule["field"], rule["op"], rule["value"]
    raw = profile.get(field)
    if raw in (None, ""):
        return False
    if isinstance(raw, str) and raw.lower() in UNSURE:
        return None
    if field in NUMERIC or op in ("lte", "lt", "gte", "gt"):
        x, t = _num(raw), _num(_threshold(value, profile))
        if x is None or t is None:
            return False
        return {"lte": x <= t, "lt": x < t, "gte": x >= t, "gt": x > t}.get(op, x == t)
    if op == "eq":
        return raw == value
    if op == "neq":
        return raw != value
    if op == "in":
        return raw in value
    if op == "not_in":
        return raw not in value
    raise ValueError(f"Unknown operator {op!r} in rule {rule.get('id')}")


def evaluate_scheme(scheme, profile):
    if profile.get("citizen") != "y":
        return {"status": "not_eligible", "reasons": ["Only Indian citizens can apply"], "confirm": []}
    states = scheme.get("states", "ALL")
    if states != "ALL" and profile.get("state") not in [s.strip() for s in states.split(",")]:
        return {"status": "not_eligible", "reasons": [f"Only for students from {states}"], "confirm": []}

    pending = profile.get("results_pending") == "y"
    fails, missing, confirm = [], [], []
    for rule in scheme["criteria"]:
        ok = check_rule(rule, profile)
        if ok is None or (ok is False and pending and rule["kind"] == "marks"):
            confirm.append(rule["message"])
        elif ok is False:
            # a blank field (question not shown) only matters if nothing else failed
            (missing if profile.get(rule["field"]) in (None, "") else fails).append(rule["message"])
    fails = fails or missing
    if fails:
        return {"status": "not_eligible", "reasons": fails, "confirm": []}
    if confirm:
        return {"status": "check", "reasons": [], "confirm": confirm}
    return {"status": "eligible", "reasons": [], "confirm": []}


ORDER = {"eligible": 0, "check": 1, "not_eligible": 2}


def evaluate_all(schemes, profile, attached_docs=()):
    results = []
    for s in schemes:
        r = evaluate_scheme(s, profile)
        r["scheme"] = s
        r["docs"] = [{**d, "attached": d["id"] in attached_docs} for d in s["documents"]]
        results.append(r)
    results.sort(key=lambda r: ORDER[r["status"]])
    return results
