#!/usr/bin/env python3
"""Compare readings of the second real-wording set (eval/real-wording-2), field by field and by money.

    python3 tools/real_wording/compare2.py              # builder (expected.json) vs labeller 3 (labels-3.json)
    python3 tools/real_wording/compare2.py RUN.json     # also the contract's agreed readings from one run

The field rules are the first set's, imported unchanged from tools/real_wording/compare.py (frozen with the
first set's labels). One addition, fixed before any reading of this set (9 Dec 2026): the contract's money
effect is checked against the effect frozen in expected.json for each decision (here four move money and six
do not), not against "nothing moves".
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare import FIELDS, from_contract, from_form  # noqa: E402  (the first set's rules, unchanged)

SET = Path(__file__).resolve().parents[2] / "eval" / "real-wording-2"


def main() -> None:
    exp = json.loads((SET / "expected.json").read_text(encoding="utf-8"))["readings"]
    b = {k: from_form(v["form"]) for k, v in exp.items()}
    l3 = {k: from_form(v) for k, v in json.loads((SET / "labels-3.json").read_text(encoding="utf-8")).items() if k != "notes"}
    ids = sorted(b)
    out = {"rules": "the first set's (tools/real_wording/compare.py), plus: money effects checked against expected.json", "builder_vs_labeller3": {}}
    agree = 0
    for k in ids:
        diff = [f for f in FIELDS if b[k][f] != l3[k][f]]
        out["builder_vs_labeller3"][k] = {"agree_fields": len(FIELDS) - len(diff), "differ": {f: [b[k][f], l3[k][f]] for f in diff}}
        agree += len(FIELDS) - len(diff)
    out["builder_vs_labeller3_total"] = f"{agree} of {len(FIELDS) * len(ids)} fields agree; {sum(1 for k in ids if not out['builder_vs_labeller3'][k]['differ'])} of {len(ids)} decisions agree on every field"
    if len(sys.argv) > 1:
        run = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        res = {}
        for k in ids:
            r = run["readings"].get(k)
            c = from_contract(r.get("ruling") if r else None)
            row = {"contract": c, "no_reading": (r or {}).get("ruling", {}).get("reason") if c is None else None,
                   "effect": (r or {}).get("effect"), "effect_expected": exp[k]["effect"], "effect_right": (r or {}).get("effect") == exp[k]["effect"],
                   "why": (r or {}).get("why"), "fields": {}}
            for f in FIELDS:
                cv = None if c is None else c[f]
                row["fields"][f] = {"contract": cv, "builder": b[k][f], "labeller3": l3[k][f],
                                    "vs_builder": cv == b[k][f], "vs_labeller3": cv == l3[k][f], "vs_either": cv in (b[k][f], l3[k][f])}
            for who in ("builder", "labeller3", "either"):
                row[f"exact_vs_{who}"] = all(row["fields"][f][f"vs_{who}"] for f in FIELDS)
            res[k] = row
        out["contract"] = res
        tot = lambda who: (sum(res[k]["fields"][f][f"vs_{who}"] for k in ids for f in FIELDS), sum(res[k][f"exact_vs_{who}"] for k in ids))
        out["contract_totals"] = {who: f"{tot(who)[0]} of {len(FIELDS) * len(ids)} fields, {tot(who)[1]} of {len(ids)} decisions exact" for who in ("builder", "labeller3", "either")}
        moves = [k for k in ids if exp[k]["effect"] != "NONE"]
        out["contract_effects"] = (f"{sum(res[k]['effect_right'] for k in ids)} of {len(ids)} effects as frozen "
                                   f"({sum(res[k]['effect_right'] for k in moves)} of {len(moves)} that should move money, "
                                   f"{sum(res[k]['effect_right'] for k in ids if k not in moves)} of {len(ids) - len(moves)} that should not)")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
