from datetime import timedelta
from collections import defaultdict

GOOD = {"satisfied", "not_satisfied", "withdrawn"}

def review(document, records, token, identifiers, instant):
    now = instant(document.get("as_of"), "as_of")
    requirements = records(document, "requirements")
    identifiers(requirements, "revision_id")
    by_req = defaultdict(list)
    by_revision = {}
    for row in requirements:
        requirement = token(row.get("requirement"), "requirement")
        revision = token(row.get("revision_id"), "revision_id")
        opens = instant(row.get("effective_at"), "effective_at")
        closes = instant(row.get("retired_at"), "retired_at") if row.get("retired_at") is not None else None
        if closes is not None and opens >= closes:
            raise ValueError("retired_at must be after effective_at")
        criteria = records(row, "criteria")
        if not criteria:
            raise ValueError("a revision must specify criteria")
        identifiers(criteria, "kind")
        for criterion in criteria:
            days = criterion.get("ttl_days")
            min_sources = criterion.get("distinct_sources")
            if type(days) is not int or not 1 <= days <= 3650 or type(min_sources) is not int or not 1 <= min_sources <= 100:
                raise ValueError("criteria need bounded ttl_days and distinct_sources")
        by_req[requirement].append((opens, revision, closes, criteria))
        by_revision[revision] = requirement
    evidence = records(document, "evidence")
    identifiers(evidence, "id")
    index, ignored = defaultdict(list), []
    for row in evidence:
        eid = token(row.get("id"), "id")
        requirement = token(row.get("requirement"), "evidence requirement")
        rev = token(row.get("revision_id"), "evidence revision_id")
        kind = token(row.get("kind"), "evidence kind")
        source = token(row.get("source"), "source")
        outcome = token(row.get("outcome"), "outcome")
        if outcome not in GOOD:
            raise ValueError("unexpected evidence outcome")
        observed = instant(row.get("observed_at"), "observed_at")
        expires = instant(row.get("expires_at"), "expires_at") if row.get("expires_at") is not None else None
        if expires is not None and expires <= observed:
            raise ValueError("expires_at must be after observed_at")
        if by_revision.get(rev) != requirement:
            ignored.append({"id": eid, "reason": "unknown_requirement_revision"})
        else:
            index[rev].append((eid, observed, expires, kind, source, outcome))
    result = []
    for requirement, versions in sorted(by_req.items()):
        ordered = sorted(versions)
        for prior, following in zip(ordered, ordered[1:]):
            if prior[2] is None or following[0] < prior[2]:
                raise ValueError(f"overlapping requirement revisions: {requirement}")
        active = [v for v in ordered if v[0] <= now and (v[2] is None or now < v[2])]
        active_id = active[0][1] if active else None
        for revision in ordered:
            if revision[1] != active_id:
                ignored.extend({"id": row[0], "reason": "inactive_requirement_revision"} for row in index[revision[1]])
        if not active:
            result.append({"requirement": requirement, "status": "not_effective", "criteria": []})
            continue
        begins, rev, _, criteria = active[0]
        meaningful = {token(c.get("kind"), "kind") for c in criteria}
        scoped = defaultdict(list)
        for evidence_row in index[rev]:
            if evidence_row[3] not in meaningful:
                ignored.append({"id": evidence_row[0], "reason": "unknown_criterion"})
            else:
                scoped[evidence_row[3]].append(evidence_row)
        criterion_report = []
        for criterion in sorted(criteria, key=lambda c: token(c.get("kind"),"kind")):
            kind = token(criterion.get("kind"), "kind")
            ttl = timedelta(days=criterion["ttl_days"])
            eligible, excluded = defaultdict(list), {}
            for eid, at, expires, _, source, outcome in sorted(scoped[kind]):
                if at > now: excluded[eid] = "future"
                elif at < begins: excluded[eid] = "pre_revision"
                else: eligible[source].append((at, eid, expires, outcome))
            decisions = {}
            for source, revisions in sorted(eligible.items()):
                revisions.sort()
                current_time = revisions[-1][0]
                tied = [entry for entry in revisions if entry[0] == current_time]
                for at, eid, _, _ in revisions:
                    if at < current_time: excluded[eid] = "superseded"
                votes = []
                for at, eid, expires, outcome in tied:
                    if outcome == "withdrawn": excluded[eid] = "withdrawn"
                    elif ((expires is not None and now >= expires) or now - at > ttl): excluded[eid] = "expired"
                    else: votes.append({"id": eid, "outcome": outcome})
                if votes: decisions[source] = votes
            positive = {s for s,v in decisions.items() if any(i["outcome"]=="satisfied" for i in v)}
            negative = {s for s,v in decisions.items() if any(i["outcome"]=="not_satisfied" for i in v)}
            status = ("conflict" if positive and negative else "not_satisfied" if negative else
                      "covered" if len(positive) >= criterion["distinct_sources"] else "gap")
            criterion_report.append({"kind": kind, "status": status, "source_votes": decisions,
                                     "excluded": excluded, "required_source_count": criterion["distinct_sources"]})
        rank = {"covered": 0, "gap": 1, "not_satisfied": 2, "conflict": 3}
        status = max((entry["status"] for entry in criterion_report),key=rank.get)
        result.append({"requirement": requirement, "revision_id": rev, "status": status, "criteria": criterion_report})
    return {"as_of": now.isoformat(), "requirements": result, "ignored": sorted(ignored,key=lambda i:i["id"]),
            "covered_count": sum(row["status"]=="covered" for row in result)}
