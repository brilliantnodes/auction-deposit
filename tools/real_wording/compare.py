#!/usr/bin/env python3
"""Compare readings of the real-wording set, field by field.

    python3 tools/real_wording/compare.py                 # builder (expected.json) vs labeller 2 (labels-2.json)
    python3 tools/real_wording/compare.py RUN.json        # also the contract's agreed readings from one run

The rules, fixed before any contract reading (9 Dec 2026, 00:50 Dubai):
- fields compared: outcome, type, conditional, scope and share, kaek, auction code, auction date;
- conventions mapped, not judged: "court_ruling" and "court_decision" both mean a court decision page;
  share_percent null with scope "whole" means 100; "yes"/"no" and true/false are the same;
- dates are compared as calendar dates (21-2-2024 = 2024-02-21); codes and KAEKs exactly (upper case);
- the contract's reading counts as its fields as stored by v2.1 (a code or date v2.1 does not keep, it
  reports as ""); a no-reading misses every field;
- "agrees with at least one": a field the contract got equal to the builder's or to labeller 2's value.
"""
import json, re, sys
from pathlib import Path

SET = Path(__file__).resolve().parents[2] / "eval" / "real-wording"
FIELDS = ("outcome", "type", "conditional", "share", "kaek", "auction", "date")


def day(s):
    s = str(s or "").strip()
    m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", s)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return s


def from_form(f: dict) -> dict:
    share = 100 if str(f.get("scope", "")).lower() == "whole" else f.get("share_percent")
    return {"page": str(f.get("page_kind", "")).lower() in ("court_ruling", "court_decision"),
            "outcome": str(f.get("outcome", "")).lower(), "type": str(f.get("type", "")).lower(),
            "conditional": str(f.get("conditional", "")).lower() in ("yes", "true"), "share": share,
            "kaek": str(f.get("kaek", "")).upper(), "auction": str(f.get("auction_id", "")).upper(), "date": day(f.get("auction_date"))}


def from_contract(r: dict) -> dict:
    if not r or r.get("kind") != "READ":
        return None
    return {"page": True, "outcome": r["outcome"].lower(), "type": r["type"].lower(), "conditional": bool(r["conditional"]),
            "share": 100 if r["scope"] == "WHOLE" else r["share"], "kaek": r["kaek"].upper(), "auction": r["auction"].upper(), "date": r["date"]}


def main() -> None:
    b = {k: from_form(v["form"]) for k, v in json.loads((SET / "expected.json").read_text(encoding="utf-8"))["readings"].items()}
    l2raw = json.loads((SET / "labels-2.json").read_text(encoding="utf-8"))
    l2 = {k: from_form(v) for k, v in l2raw.items() if k != "notes"}
    ids = sorted(b)
    out = {"rules": __doc__.split("The rules", 1)[1].strip(), "builder_vs_labeller2": {}}
    agree = 0
    for k in ids:
        diff = [f for f in FIELDS if b[k][f] != l2[k][f]]
        out["builder_vs_labeller2"][k] = {"agree_fields": len(FIELDS) - len(diff), "differ": {f: [b[k][f], l2[k][f]] for f in diff}}
        agree += len(FIELDS) - len(diff)
    out["builder_vs_labeller2_total"] = f"{agree} of {len(FIELDS) * len(ids)} fields agree; {sum(1 for k in ids if not out['builder_vs_labeller2'][k]['differ'])} of {len(ids)} decisions agree on every field"
    if len(sys.argv) > 1:
        run = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        res = {}
        for k in ids:
            r = run["readings"].get(k)
            c = from_contract(r.get("ruling") if r else None)
            row = {"contract": c, "no_reading": (r or {}).get("ruling", {}).get("reason") if c is None else None, "effect": (r or {}).get("effect"),
                   "effect_expected": "NONE", "fields": {}}
            for f in FIELDS:
                cv = None if c is None else c[f]
                row["fields"][f] = {"contract": cv, "builder": b[k][f], "labeller2": l2[k][f],
                                    "vs_builder": cv == b[k][f], "vs_labeller2": cv == l2[k][f], "vs_either": cv in (b[k][f], l2[k][f])}
            for who in ("builder", "labeller2", "either"):
                row[f"exact_vs_{who}"] = all(row["fields"][f][f"vs_{who}"] for f in FIELDS)
            res[k] = row
        out["contract"] = res
        tot = lambda who: (sum(res[k]["fields"][f][f"vs_{who}"] for k in ids for f in FIELDS), sum(res[k][f"exact_vs_{who}"] for k in ids))
        out["contract_totals"] = {who: f"{tot(who)[0]} of {len(FIELDS) * len(ids)} fields, {tot(who)[1]} of {len(ids)} decisions exact" for who in ("builder", "labeller2", "either")}
        out["contract_effects"] = f"{sum(res[k]['effect'] == 'NONE' for k in ids)} of {len(ids)} effects as expected (NONE)"
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
