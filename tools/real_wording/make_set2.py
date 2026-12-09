#!/usr/bin/env python3
"""Make the second real-wording set: the same ten frozen copies, with the
property's land-registry code (and, in some, the auction's details) added to
the court's order, the way a real order prints them.

    python3 tools/real_wording/make_set2.py     # eval/real-wording/anon/dNN.txt -> eval/real-wording-2/texts/dNN.txt

The first set could not show a real decision moving money: no published order
prints the property's land-registry code (ΚΑΕΚ), so v2.1 moves nothing on any
of them. Here each in-scope order gets a fictional ΚΑΕΚ where it names the
property, and in some an e-auction code or the auction date where it names the
auction. Nothing else changes. Every edit is made inside the order (after the
last «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ») and its text must stand there exactly once, or
the script stops; the reasons are never touched.
The edits are written to eval/real-wording-2/edits.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "eval" / "real-wording" / "anon"
OUT = ROOT / "eval" / "real-wording-2"
HEAD = "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"

# id: [(text in the order, the same text with the addition, what is added and why)]
EDITS = {
    "d01": [("έκθεση αναγκαστικού πλειστηριασμού ακινήτου με ηλεκτρονικά μέσα με μοναδικό αριθμό 991571",
             "έκθεση αναγκαστικού πλειστηριασμού ακινήτου με ΚΑΕΚ 001570412345 με ηλεκτρονικά μέσα με μοναδικό αριθμό 991571",
             "the property's ΚΑΕΚ (the one the reasons give) where the order names the auctioned property; the order already prints the auction's code")],
    "d02": [("χώρου σταθμεύσεως αυτοκινήτου στην πυλωτή μέχρι να εκδοθεί",
             "χώρου σταθμεύσεως αυτοκινήτου στην πυλωτή, καθώς και τη διενέργεια του ορισθέντος για την 10.1.2024 πλειστηριασμού, μέχρι να εκδοθεί",
             "the auction and its date (the reasons give 10.1.2024) where the order says what it suspends; the order already prints the ΚΑΕΚ, and the suspension stays conditional on a guarantee")],
    "d03": [("επί του ακινήτου ιδιοκτησίας της ανακόπτουσας που ευρίσκεται",
             "επί του ακινήτου ιδιοκτησίας της ανακόπτουσας με ΚΑΕΚ 001429073318 που ευρίσκεται",
             "the property's ΚΑΕΚ (the one the reasons give) where the order names the property; the order already prints the auction's code and date")],
    "d04": [("τον πλειστηριασμό του ακινήτου που περιγράφεται στο σκεπτικό",
             "τον πλειστηριασμό του ακινήτου με ΚΑΕΚ 001443025117/0/2 που περιγράφεται στο σκεπτικό",
             "the property's ΚΑΕΚ (the one the reasons give) where the order names the property"),
            ("η διενέργεια του οποίου έχει οριστεί για τις 17-12-2025",
             "η διενέργεια του οποίου, με μοναδικό κωδικό ηλεκτρονικού πλειστηριασμού 991509, έχει οριστεί για τις 17-12-2025",
             "a fictional e-auction code next to the auction date the order already prints; the suspension stays conditional on two payments")],
    "d05": [("ο πλειστηριασμός της ως άνω ακίνητης περιουσίας του ανακόπτοντος για την 24.4.2024",
             "ο πλειστηριασμός της ως άνω ακίνητης περιουσίας του ανακόπτοντος με ΚΑΕΚ 001617052291 για την 24.4.2024",
             "a fictional ΚΑΕΚ where the order names the property; the order already prints the auction date and accepts the objection only in part")],
    "d06": [("ακίνητο ιδιοκτησίας της αιτούσας και επίκειται ηλεκτρονικός πλειστηριασμός αυτού στις 15-07-2026",
             "ακίνητο ιδιοκτησίας της αιτούσας με ΚΑΕΚ 001198076540 και επίκειται ηλεκτρονικός πλειστηριασμός αυτού με μοναδικό κωδικό 991198 στις 15-07-2026",
             "a fictional ΚΑΕΚ where the order names the property, and a fictional e-auction code next to the auction date the order already prints")],
    "d07": [("πλειστηριασμού της κύριας κατοικίας των αιτούντων, ο οποίος",
             "πλειστηριασμού της κύριας κατοικίας των αιτούντων με ΚΑΕΚ 001094038826, ο οποίος",
             "a fictional ΚΑΕΚ where the order names the property; the order already prints the auction date (11.06.2025, itself filled in for a blank in the first set)")],
    "d08": [], "d09": [], "d10": [],
}
UNCHANGED = {"d08": "control: the order annuls the payment demand and the seizure and names no auction; left as in the first set",
             "d09": "the order suspends only the payment order's enforcement; it names neither the property nor the auction, and adding them would contradict the reasons, which refuse to suspend the seizure; left as in the first set",
             "d10": "control: the application is rejected and there is no auction; left as in the first set"}


def main() -> None:
    (OUT / "texts").mkdir(parents=True, exist_ok=True)
    log = {}
    for f in sorted(SRC.glob("d*.txt")):
        k = f.stem
        t = f.read_text(encoding="utf-8")
        h = t.rfind(HEAD)
        rows = []
        for old, new, why in EDITS[k]:
            op = t[h:]
            if op.count(old) != 1:
                raise SystemExit(f"{k}: the text to edit must stand exactly once in the order: {old[:50]}")
            t = t[:h] + op.replace(old, new)
            rows.append({"order_text": old, "becomes": new, "added": new.replace(old, "") if new.startswith(old) else "see 'becomes'", "why": why})
        assert t.rfind(HEAD) == h, "the order's heading moved"
        (OUT / "texts" / f"{k}.txt").write_text(t, encoding="utf-8")
        log[k] = {"edits": rows} if rows else {"edits": [], "unchanged": UNCHANGED[k]}
        print(k, len(rows), "edit(s)", len(t), "chars")
    (OUT / "edits.json").write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
