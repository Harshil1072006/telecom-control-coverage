"""Telecom Control Coverage."""

from datetime import timedelta

STATUSES = {"approved", "pending", "rejected"}

def analyze(document):
    if "requirements" in document:
        from advanced import review
        return review(document, records, token, identifiers, instant)
    as_of = instant(document.get("as_of"), "as_of")
    controls, evidence = records(document, "controls"), records(document, "evidence")
    ids = identifiers(controls, "id")
    identifiers(evidence, "id")
    by_control = {}
    orphaned = []
    for artifact in evidence:
        eid = token(artifact.get("id"), "id")
        owner = token(artifact.get("control"), "control")
        status = token(artifact.get("status"), "status")
        kind = token(artifact.get("kind"), "kind")
        collected = instant(artifact.get("collected_at"), "collected_at")
        if status not in STATUSES:
            raise ValueError("invalid evidence status")
        if owner not in ids:
            orphaned.append(eid)
        else:
            by_control.setdefault(owner, []).append((eid, status, kind, collected))
    report = []
    for control in sorted(controls, key=lambda c: token(c.get("id"), "id")):
        cid = token(control.get("id"), "id")
        kinds = control.get("required_kinds")
        if not isinstance(kinds, list) or not kinds:
            raise ValueError("required_kinds must be a nonempty list")
        unique = {token(k, "required kind") for k in kinds}
        if len(kinds) != len(unique):
            raise ValueError("required_kinds cannot repeat")
        days = control.get("max_age_days")
        if type(days) is not int or not 0 <= days <= 3650:
            raise ValueError("max_age_days must be an integer from 0 to 3650")
        usable, rejected = {}, {}
        for eid, status, kind, collected in sorted(by_control.get(cid, [])):
            if collected > as_of:
                rejected[eid] = "future"
            elif as_of - collected > timedelta(days=days):
                rejected[eid] = "stale"
            elif status != "approved":
                rejected[eid] = status
            else:
                usable.setdefault(kind, []).append(eid)
        missing = sorted(unique - usable.keys())
        report.append({"control": cid, "status": "covered" if not missing else "gap", "missing_kinds": missing, "usable": usable, "excluded": rejected})
    return {"as_of": as_of.isoformat(), "covered": sum(c["status"]=="covered" for c in report),
            "total": len(report), "orphaned_evidence": sorted(orphaned), "controls": report}


import argparse
import json
from pathlib import Path

def records(document, field):
    value = document.get(field)
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{field} must be a list of objects")
    return value

def token(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a nonempty string")
    return value.strip()

def identifiers(items, field):
    seen = set()
    for item in items:
        key = token(item.get(field), field)
        if key in seen:
            raise ValueError(f"duplicate {field}: {key}")
        seen.add(key)
    return seen

def instant(value, field):
    from datetime import datetime, timezone
    text = token(value, field)
    try:
        result = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 timestamp") from exc
    if result.tzinfo is None:
        raise ValueError(f"{field} must include a UTC offset")
    return result.astimezone(timezone.utc)

def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("input must be a JSON object")
        result = analyze(payload)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))

if __name__ == "__main__":
    main()
