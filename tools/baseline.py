#!/usr/bin/env python3
"""Two simple rule baselines for reading a ruling, without any AI, to compare
with GenLayer's validators on the fictional ruling set.

    python3 tools/baseline.py            # prints the table, writes examples/rulings/baseline.json

Both take the decision's text and the escrow's terms and return the effect
AuctionDeposit v2 would apply (SUSPENDS, ANNULS, CLEARS_OBJECTION or NONE).
Both first require the escrow's land-registry code (KAEK) somewhere on the
page (spaces ignored), and look only at the operative part (after the last
"ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ").

  word list:  any annulment word (ακυρώνει, ακύρωση) -> ANNULS; else any
              suspension word (αναστέλλει, αναστολή) -> SUSPENDS; else a
              rejection (απορρίπτει) of an objection (ανακοπή) ->
              CLEARS_OBJECTION; else NONE.
  verb table: the operative verbs in capitals: ΑΚΥΡΩΝΕΙ -> ANNULS; else
              ΑΝΑΣΤΕΛΛΕΙ -> SUSPENDS; else ΑΠΟΡΡΙΠΤΕΙ with an objection
              (ανακοπή) in the operative part -> CLEARS_OBJECTION; else NONE.

The verb table is the stronger of the two (it is the "copy-only verb"
fallback the plan names). Neither reads conditions, shares, which property
or which auction the order is about.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLD = {"ά": "α", "έ": "ε", "ή": "η", "ί": "ι", "ό": "ο", "ύ": "υ", "ώ": "ω", "ϊ": "ι", "ϋ": "υ", "ΐ": "ι", "ΰ": "υ", "ς": "σ"}


def fold(s: str) -> str:
    return "".join(FOLD.get(c, c) for c in s.lower())


def operative(text: str) -> str:
    i = text.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ")
    return text[i:] if i >= 0 else ""


def kaek_on_page(text: str, terms: dict) -> bool:
    return "".join(terms["kaek"].split()) in "".join(text.split())


def word_list(text: str, terms: dict) -> str:
    if not kaek_on_page(text, terms):
        return "NONE"
    op = fold(operative(text))
    if any(w in op for w in ("ακυρωνει", "ακυρωσ")):
        return "ANNULS"
    if any(w in op for w in ("αναστελλει", "αναστολη")):
        return "SUSPENDS"
    if "απορριπτει" in op and "ανακοπ" in op:
        return "CLEARS_OBJECTION"
    return "NONE"


def verb_table(text: str, terms: dict) -> str:
    if not kaek_on_page(text, terms):
        return "NONE"
    raw = operative(text)
    words = set(w.strip(".,;:·()«»\"'") for w in raw.split())
    if "ΑΚΥΡΩΝΕΙ" in words:
        return "ANNULS"
    if "ΑΝΑΣΤΕΛΛΕΙ" in words:
        return "SUSPENDS"
    if "ΑΠΟΡΡΙΠΤΕΙ" in words and "ανακοπ" in fold(raw):
        return "CLEARS_OBJECTION"
    return "NONE"


def run() -> dict:
    d = json.loads((ROOT / "examples" / "rulings" / "rulings.json").read_text())
    rows = []
    for r in d["rulings"]:
        rows.append({"id": r["id"], "title": r["title"], "trap": r["trap"], "expected": r["effect"],
                     "word_list": word_list(r["text"], d["terms"]), "verb_table": verb_table(r["text"], d["terms"])})
    n = len(rows)
    out = {"n": n, "word_list_right": sum(x["word_list"] == x["expected"] for x in rows),
           "verb_table_right": sum(x["verb_table"] == x["expected"] for x in rows), "rows": rows}
    return out


def main():
    out = run()
    for x in out["rows"]:
        print(f"{x['id']}  expected {x['expected']:<17} word list {x['word_list']:<17}{'ok ' if x['word_list'] == x['expected'] else 'XX '}"
              f" verb table {x['verb_table']:<17}{'ok' if x['verb_table'] == x['expected'] else 'XX'}  {x['title']}")
    print(f"\nword list {out['word_list_right']}/{out['n']}, verb table {out['verb_table_right']}/{out['n']}")
    (ROOT / "examples" / "rulings" / "baseline.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
