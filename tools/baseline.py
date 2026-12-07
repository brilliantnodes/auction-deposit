#!/usr/bin/env python3
"""Rule baselines for reading a ruling, without any AI, to compare with
GenLayer's validators on the fictional ruling sets.

    python3 tools/baseline.py            # prints the tables, writes examples/rulings/baseline.json

Each takes the decision's text and the escrow's terms and returns the effect
AuctionDeposit v2 would apply (SUSPENDS, ANNULS, CLEARS_OBJECTION or NONE).
They look only at the operative part (after the last "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ
ΑΥΤΟΥΣ").

As first published (weak: they only require the escrow's land-registry code
somewhere on the page):
  word list:  any annulment word (ακυρώνει, ακύρωση) -> ANNULS; else any
              suspension word (αναστέλλει, αναστολή) -> SUSPENDS; else a
              rejection (απορρίπτει) of an objection (ανακοπή) ->
              CLEARS_OBJECTION; else NONE.
  verb table: the operative verbs in capitals: ΑΚΥΡΩΝΕΙ -> ANNULS; else
              ΑΝΑΣΤΕΛΛΕΙ -> SUSPENDS; else ΑΠΟΡΡΙΠΤΕΙ with an objection
              (ανακοπή) in the operative part -> CLEARS_OBJECTION; else NONE.

Fair versions (added after the audit of 7 Dec 2026): the same rules, given
the same code checks the contract applies to the AI's reading: the escrow's
KAEK must stand in the operative part as a whole code (spaces ignored), and
the auction must be identified: every auction code in the operative part must
be the escrow's, and with no code there, the escrow's auction date (in any of
the forms the contract reads) must be written in the operative part.

After the second audit (7 Dec 2026) the fair and tuned verb tables fold
case and accents, so a sentence-case verb («Ακυρώνει») counts like the
capitals; the as-first-published verb table keeps its capitals-only rule.

Tuned versions: the fair rules plus seven phrases a rule-writer would add
after seeing the first set's traps (υπό τον όρο, εφόσον, εγγυοδοσία, εξ
αδιαιρέτου, ποσοστό, εν μέρει, μόνο ως προς): any of them turns a SUSPENDS
or ANNULS into NONE. These were written against the 26-ruling set; on that
set they are perfect by construction.

All of them run on both sets: the first 26 rulings and the 25 held-out
rulings written after the audit (tools/make_heldout.py).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLD = {"ά": "α", "έ": "ε", "ή": "η", "ί": "ι", "ό": "ο", "ύ": "υ", "ώ": "ω", "ϊ": "ι", "ϋ": "υ", "ΐ": "ι", "ΰ": "υ", "ς": "σ"}
SEVEN = ("υπο τον ορο", "εφοσον", "εγγυοδοσια", "εξ αδιαιρετου", "ποσοστο", "εν μερει", "μονο ωσ προσ")
MONTHS = {m: i + 1 for i, m in enumerate(("ιανουαριου", "φεβρουαριου", "μαρτιου", "απριλιου", "μαιου", "ιουνιου", "ιουλιου", "αυγουστου",
                                          "σεπτεμβριου", "οκτωβριου", "νοεμβριου", "δεκεμβριου"))}


def fold(s: str) -> str:
    return "".join(FOLD.get(c, c) for c in s.lower())


def operative(text: str) -> str:
    i = text.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ")
    return text[i:] if i >= 0 else ""


def kaek_on_page(text: str, terms: dict) -> bool:
    return "".join(terms["kaek"].split()) in "".join(text.split())


def word_list(text: str, terms: dict, check=kaek_on_page) -> str:
    if not check(text, terms):
        return "NONE"
    op = fold(operative(text))
    if any(w in op for w in ("ακυρωνει", "ακυρωσ")):
        return "ANNULS"
    if any(w in op for w in ("αναστελλει", "αναστολη")):
        return "SUSPENDS"
    if "απορριπτει" in op and "ανακοπ" in op:
        return "CLEARS_OBJECTION"
    return "NONE"


def verb_table(text: str, terms: dict, check=kaek_on_page, fold_case=False) -> str:
    """As first published the verbs must be in capitals (ΑΚΥΡΩΝΕΙ); the fair and
    tuned versions fold case and accents first, so «Ακυρώνει» counts too (the
    second audit of 7 Dec 2026 found that capitals-only hid three misses)."""
    if not check(text, terms):
        return "NONE"
    raw = operative(text)
    words = set(w.strip(".,;:·()«»\"'") for w in raw.split())
    if fold_case:
        words = set(fold(w) for w in words)
    verbs = ("ακυρωνει", "αναστελλει", "απορριπτει") if fold_case else ("ΑΚΥΡΩΝΕΙ", "ΑΝΑΣΤΕΛΛΕΙ", "ΑΠΟΡΡΙΠΤΕΙ")
    if verbs[0] in words:
        return "ANNULS"
    if verbs[1] in words:
        return "SUSPENDS"
    if verbs[2] in words and "ανακοπ" in fold(raw):
        return "CLEARS_OBJECTION"
    return "NONE"


# ------------------------------------------------- the contract's code checks, for the fair versions

def greek_day(ts: int) -> str:
    import make_rulings
    return make_rulings.greek_day(ts)


def _kaek_token(op: str, kaek: str) -> bool:
    flat, k = "".join(op.split()), "".join(kaek.split())
    i = flat.find(k)
    while i >= 0:
        after = flat[i + len(k):i + len(k) + 2]
        before = flat[i - 1:i] if i else ""
        if not (after[:1].isdigit() or (after[:1] == "/" and after[1:2].isdigit()) or before.isdigit()):
            return True
        i = flat.find(k, i + 1)
    return False


def _codes(op: str) -> set:
    out = set()
    for w in op.replace("(", " ").replace(")", " ").split():
        w = w.strip(".,;:·«»")
        if len(w) == 8 and w[:2].isalpha() and w[:2].isupper() and w[2] == "-" and w[3:].isdigit():
            out.add(w)
    return out


def _dates(op: str) -> set:
    words = [w.strip(",;()«»\"'") for w in fold(op).replace(",", " ").split()]
    out = set()
    for i, w in enumerate(words):
        for sep in ("/", ".", "-"):
            parts = w.rstrip(".").split(sep)
            if len(parts) == 3 and all(p.isdigit() for p in parts):
                y, m, d = (parts[0], parts[1], parts[2]) if len(parts[0]) == 4 else (parts[2], parts[1], parts[0])
                if len(y) == 4:
                    out.add(f"{y}-{int(m):02d}-{int(d):02d}")
                break
        if i + 2 < len(words) and words[i + 1] in MONTHS and words[i + 2].rstrip(".").isdigit():
            d = w
            for end in ("ησ", "η", "ην"):
                if d.endswith(end):
                    d = d[: -len(end)]
                    break
            if d.isdigit():
                out.add(f"{words[i + 2].rstrip('.')}-{MONTHS[words[i + 1]]:02d}-{int(d):02d}")
    return out


def code_checks(text: str, terms: dict) -> bool:
    """The contract's checks on the reading, done by rule: the escrow's KAEK in
    the operative part, and this auction identified there (its code, or with
    no code its date)."""
    op = operative(text)
    if not _kaek_token(op, terms["kaek"]):
        return False
    codes = _codes(op)
    if codes:
        return codes == {terms["auction_id"].upper()}
    return (terms.get("auction_day") or greek_day(terms["deposits_close"])) in _dates(op)


def tuned(rule):
    def f(text: str, terms: dict) -> str:
        got = rule(text, terms, check=code_checks, **({"fold_case": True} if rule is verb_table else {}))
        if got in ("SUSPENDS", "ANNULS") and any(w in fold(operative(text)) for w in SEVEN):
            return "NONE"
        return got
    return f


METHODS = {
    "word_list": lambda t, x: word_list(t, x),
    "verb_table": lambda t, x: verb_table(t, x),
    "word_list_fair": lambda t, x: word_list(t, x, check=code_checks),
    "verb_table_fair": lambda t, x: verb_table(t, x, check=code_checks, fold_case=True),
    "word_list_tuned": tuned(word_list),
    "verb_table_tuned": tuned(verb_table),
}


def score(name: str) -> dict:
    d = json.loads((ROOT / "examples" / "rulings" / name).read_text())
    rows = []
    for r in d["rulings"]:
        row = {"id": r["id"], "title": r["title"], "trap": r["trap"], "expected": r["effect"]}
        for m, f in METHODS.items():
            row[m] = f(r["text"], d["terms"])
        rows.append(row)
    out = {"n": len(rows)}
    for m in METHODS:
        out[f"{m}_right"] = sum(x[m] == x["expected"] for x in rows)
    out["rows"] = rows
    return out


def run() -> dict:
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    first = score("rulings.json")
    out = {k: v for k, v in first.items()}  # the first set's figures stay at the top level, as first published
    out["heldout"] = score("heldout.json")
    return out


def main():
    out = run()
    for label, part in (("first set (26)", out), ("held-out set (25)", out["heldout"])):
        print(f"\n== {label}")
        for x in part["rows"]:
            print(f"{x['id']}  expected {x['expected']:<17}" + " ".join(f"{m} {x[m][:4]}{'' if x[m] == x['expected'] else '(X)'}" for m in METHODS))
        print("  ".join(f"{m} {part[m + '_right']}/{part['n']}" for m in METHODS))
    (ROOT / "examples" / "rulings" / "baseline.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
