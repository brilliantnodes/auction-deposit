#!/usr/bin/env python3
"""Write the record and ruling pages for the "Try it yourself" page's v2 stories.

    python3 tools/make_try2_pages.py <out_dir> [--days 10 | --to <unix>] [--from <unix>]
    python3 tools/make_try2_pages.py <out_dir> --rulings-only      # rebuild the published decisions only

A visitor runs one fictional auction on the v2 visitor contract (GenLayer
Studio). Deposits close at a slot D (every 15 minutes, UTC). Three stories,
each with a Greek record page per slot and one court decision per story:

  suspension  the record keeps saying «Προγραμματισμένος» (scheduled); the
              court's decision suspends the auction with no condition. Two
              readings of the decision refund everyone.
  conditional the decision suspends only if a guarantee is posted: nothing
              moves. From D + 3 the record shows «Ανεστάλη» (suspended): two
              readings of the record refund everyone.
  annulled    from D + 3 the record shows the auction completed, B-201 the
              winner, the price paid, the award summary registered and an
              objection pending. Two readings hold B-201's deposit (B-202 is
              refunded); the court's decision annuls the auction: two readings
              refund B-201 too.

Record pages: <out_dir>/record/try2/<story>/<auction id, lower case>.html.
Decisions: <out_dir>/rulings/try2/<story>-<YYYY-MM-DD>.html, one per story
and day (Greek time). Since the audit of 7 Dec 2026 a decision moves money
only if it identifies the auction, by its code or by its date; these name
the property by its land-registry code (KAEK) and the auction by its DATE,
as real decisions usually do, and no code. So in the demo one decision covers
every visitor auction of that story on that day: each is the same fictional
property (in real life a property has at most one auction on a day). Every
name, property, KAEK (prefix 00) and decision is fictional; not legal advice.
"""
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_live_v2 as L  # noqa: E402
import make_rulings as MR  # noqa: E402

SLOT = 15 * 60
RESULT_MIN = 3
WINNER, OTHER = "B-201", "B-202"
SCHED = {"status": "Προγραμματισμένος", "winner": "-", "balance": "-"}
STORIES = {
    "suspension": {"letter": "S", "kaek": "009991809101/0/1", "property": "Διαμέρισμα Α1, οδός Μαργαρίτας 7, Βελμόρα", "ruling": "r01",
                   "record": [(0, SCHED)]},
    "conditional": {"letter": "K", "kaek": "009991809102/0/2", "property": "Κατάστημα 1, οδός Γαϊδουράγκαθου 30, Βελμόρα", "ruling": "r02",
                    "record": [(0, SCHED), (RESULT_MIN, {"status": "Ανεστάλη", "winner": "-", "balance": "-"})]},
    "annulled": {"letter": "A", "kaek": "009991809103/0/3", "property": "Μονοκατοικία, οδός Οπωρώνα 4, Βελμόρα", "ruling": "r15",
                 "record": [(0, SCHED), (RESULT_MIN, {"status": "Ολοκληρώθηκε", "winner": WINNER, "balance": "Εξοφλήθηκε",
                                                      "registration": L.REG_DATE, "objection": "Ασκήθηκε - εκκρεμεί"})]},
}


def auction_id(story: str, d: int) -> str:
    return f"TRY2-{STORIES[story]['letter']}-" + datetime.fromtimestamp(d, timezone.utc).strftime("%y%m%d%H%M")


def case(story: str, d: int) -> dict:
    s = STORIES[story]
    return {"key": f"try2-{story}", "auction_id": auction_id(story, d), "kaek": s["kaek"], "property": s["property"], "lang": "el",
            "hold": True, "record": s["record"], "bidders": [WINNER, OTHER]}


GREEK_MONTHS = ("Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου", "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου",
                "Οκτωβρίου", "Νοεμβρίου", "Δεκεμβρίου")


def day_words(day: str) -> str:
    """'2026-12-18' -> '18 Δεκεμβρίου 2026'."""
    y, m, d = day.split("-")
    return f"{int(d)} {GREEK_MONTHS[int(m) - 1]} {y}"


def ruling(story: str, day: str) -> dict:
    """The ruling-set decision with this story's KAEK and winner, the auction named by its date (Greek time) and no code."""
    s = STORIES[story]
    r = copy.deepcopy(next(x for x in MR.RULINGS if x["id"] == s["ruling"]))

    def sub(x: str) -> str:
        for a in (f" με κωδικό πλειστηριασμού {MR.A}", f" με κωδικό {MR.A}"):
            x = x.replace(a, "")
        x = x.replace("25 Νοεμβρίου 2026", day_words(day)).replace(MR.K, s["kaek"]).replace("B-1102", WINNER)
        # an annulment is judged after the auction: the court sits on the auction's own day (dates compressed, as every page
        # says), not on 2 Dec 2026, which is before every Try it auction (third audit, 8 Dec 2026: F11)
        return x.replace(MR.ANNUL_SITTING, f"στις {day_words(day)}, για να δικάσει") if story == "annulled" else x

    r["body"], r["op"] = [sub(x) for x in r["body"]], [sub(x) for x in r["op"]]
    # name the auction by its date in the operative part too, as real orders usually do: on 7 Dec 2026 validators read
    # a date given only in the reasons one way, then the other, so "seen twice" never held (examples/try/e2e-v2d-conditional/)
    r["op"] = [x.replace("τον αναγκαστικό πλειστηριασμό αυτού,", f"τον αναγκαστικό πλειστηριασμό αυτού που έχει οριστεί για τις {day_words(day)},")
               for x in r["op"]]
    text = MR.text_of(r)
    assert MR.A not in text and MR.K not in text and day_words(day) in text, story
    r["id"] = f"try2-{story}-{day}"
    r["expect"] = {**r["expect"], "kaek": s["kaek"], "auction": "", "date": day}
    r["date_text"] = day_words(day)
    return r


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    out = Path(a[0])
    days = int(a[a.index("--days") + 1]) if "--days" in a else 10
    start = int(a[a.index("--from") + 1]) if "--from" in a else int(datetime.now(timezone.utc).timestamp())
    first = (start // SLOT + 1) * SLOT
    last = int(a[a.index("--to") + 1]) if "--to" in a else first + days * 86400 - SLOT
    rd = out / "rulings" / "try2"
    rd.mkdir(parents=True, exist_ok=True)
    day_set = sorted({MR.greek_day(d) for d in range(first, last + 1, SLOT)})
    if "--rulings-only" in a:  # rebuild the decisions already published (every story, every day found), and no record page
        day_set = sorted({f.stem.split("-", 1)[1] for f in rd.glob("*-????-??-??.html")})
        for day in day_set:
            for story in STORIES:
                (rd / f"{story}-{day}.html").write_text(MR.page_html(ruling(story, day)))
        print(json.dumps({"rulings": len(STORIES) * len(day_set), "days": [day_set[0], day_set[-1]]}))
        return
    for day in day_set:
        for story in STORIES:
            (rd / f"{story}-{day}.html").write_text(MR.page_html(ruling(story, day)))
    n = 0
    for d in range(first, last + 1, SLOT):
        for story in STORIES:
            c = case(story, d)
            p = out / "record" / "try2" / story / f"{c['auction_id'].lower()}.html"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(L.record_html(c, d))
            n += 1
    print(json.dumps({"pages": n, "rulings": len(STORIES) * len(day_set), "first_slot": first, "last_slot": last}))


if __name__ == "__main__":
    main()
