"""Attach hand-reviewed staging findings to exact branches of the current script."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

LEDGER = Path(__file__).with_name("_scene_reviews.json")
STATES = frozenset(("expand", "partial", "staged", "context", "verify"))


def annotate(reviews, lines, commands, notes=None):
    """Changed cues and changed page commands always require another look.

    A branch address can be reused after a rewrite. Match both that address
    and a digest of its full page, including gates, speakers and timing.
    """
    if notes is None:
        notes = json.loads(LEDGER.read_bytes())
    pages = defaultdict(list)
    for item in (*lines, *commands):
        pages[item["ref"]].append(item)
    by_ref = {}
    for ref, items in pages.items():
        data = json.dumps(items, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        by_ref[ref] = sha256(data.encode()).hexdigest()[:16]
    decisions = {}
    for ref, start, digest, finding, evidence in notes:
        if (ref, start) in decisions or not evidence.strip() or finding not in STATES:
            raise ValueError(f"Check the review for {ref} at {start}")
        decisions[ref, start] = dict(ref=ref, start=start, page_digest=digest, finding=finding,
                                     evidence=evidence, match="absent")
    counts = defaultdict(Counter)
    seen = set()
    for row in reviews:
        key = row["ref"], row["start"]
        if key in seen:
            raise ValueError(f"Ambiguous review address {key}")
        seen.add(key)
        digest = by_ref[row["ref"]]
        note = decisions.get(key)
        finding, evidence = "unreviewed", ""
        if note:
            if note["page_digest"] == digest:
                note["match"] = "current"
                finding, evidence = note["finding"], note["evidence"]
            else:
                note["match"] = "changed"
                finding = "recheck"
        row.update(page_digest=digest, finding=finding, evidence=evidence)
        counts[row["road"]][finding] += 1
    history = list(decisions.values())
    return history, dict(by_route={k: dict(v) for k, v in sorted(counts.items())},
                         by_finding=dict(Counter(r["finding"] for r in reviews)),
                         prior_notes=dict(Counter(d["match"] for d in history)))
