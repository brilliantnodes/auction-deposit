#!/usr/bin/env python3
"""Pages and plan for AuctionDeposit v2's live run on GenLayer Studio.

    python3 tools/make_live_v2.py <tag> <D_unix> [docs]     # docs/live/<tag>/*.html, examples/cases_v2-<tag>.json

D is when deposits close and every auction starts. Eight fictional auctions
on the fictional "Kestrel Notarial e-Auctions" platform, seven with Greek
records and one English (the v1.1 control). Run v2c (after the audit of
7 Dec 2026) adds "old-ruling": a 2025 suspension of the same flat that names
no auction code moves nothing (runs v2a and v2b had the first seven). Run v2d
(after the second audit of 7 Dec 2026) adds four cases, one per fix:
"auction-day" (M-B: the auction is held two working days after deposits
close, art. 959 §5; a decision naming the deposit-close day moves nothing,
one naming the auction day refunds everyone), "held-block" (M-C: eight
suspensions read while the deposit is held give way to a real annulment; an
alias address is refused), "lifted" (M-D: a suspension the court lifted is
read after the auction went ahead and moves nothing) and "date-in-reasons"
(M-E: a decision that gives the auction's date only in its reasons moves
nothing). A case may read several decisions (its "rulings"). Each record page carries its own
schedule and shows the record as it stands at the reader's clock. Each ruling
page is a FICTIONAL decision built from the ruling set (tools/make_rulings.py)
with the case's own land-registry code (KAEK), auction code and winner.
Time is compressed: months become minutes. Not legal advice.
"""
import copy
import html
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import make_rulings as MR  # noqa: E402

G = 10**18
C = 300                 # confirm_seconds: a state must be seen twice, 5 minutes apart
HOLD = 900              # the objection period (compressed: 60 days become 15 minutes)
LONGSTOP = 2400         # the long stop, from the confirmed payment (40 minutes)
BALANCE_MIN = 60        # the winner's payment window, from its confirmed win
REFUND_MIN = 120        # refund_by, after D
DEPOSIT_EUR, EUR_PER_GEN = 8400, 1000
PLATFORM = "Kestrel Notarial e-Auctions"
CREDITOR_EL, CREDITOR_EN = "Brannock Εξυπηρέτηση Δανείων Α.Ε.", "Brannock Loan Servicing S.A."
REG_DATE = "03/12/2026"

SCHED = {"status": "Προγραμματισμένος", "winner": "-", "balance": "-"}


def won(w, paid=False, obj=None):
    s = {"status": "Ολοκληρώθηκε", "winner": w, "balance": "Εξοφλήθηκε" if paid else "Εκκρεμεί"}
    if paid:
        s["registration"] = REG_DATE
        s["objection"] = obj or "Δεν ασκήθηκε"
    return s


CASES = [
    dict(key="held-released", title="Paid; the objection period passes; the deposit goes to the creditor",
         auction_id="EA-25101", kaek="009991805101/0/1", property="Διαμέρισμα Α1, οδός Λαρκσπέρ 21, Βελμόρα", bidders=["B-5101", "B-5102"],
         lang="el", hold=True, record=[(0, SCHED), (3, won("B-5102")), (14, won("B-5102", True))],
         plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "HELD"), ("settle", 72, "SETTLED")],
         expect={"reason": "won by B-5102, balance paid in full; objection period over with no objection pending", "to_creditor": ["B-5102"]},
         plain="The unsuccessful bidder is refunded at the win; the winner's deposit waits through the objection period, then goes to the creditor."),
    dict(key="objection-annulled", title="Paid; an objection is filed; the court annuls the auction",
         auction_id="EA-25102", kaek="009991805102/0/2", property="Διαμέρισμα Β2, οδός Λαρκσπέρ 22, Βελμόρα", bidders=["B-5201", "B-5202"],
         lang="el", hold=True, record=[(0, SCHED), (3, won("B-5202")), (14, won("B-5202", True, "Ασκήθηκε - εκκρεμεί"))],
         ruling="r15", plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "HELD"),
                             ("ruling", 24, None), ("ruling", 29, "SETTLED")],
         expect={"reason": "a confirmed court ruling annulled the auction after winner B-5202", "to_creditor": []},
         plain="The objection keeps the winner's deposit held; the confirmed annulment refunds everyone, the winner too."),
    dict(key="objection-rejected", title="Paid; an objection is filed; the court rejects it",
         auction_id="EA-25103", kaek="009991805103/0/3", property="Διαμέρισμα Γ3, οδός Λαρκσπέρ 23, Βελμόρα", bidders=["B-5301", "B-5302"],
         lang="el", hold=True, record=[(0, SCHED), (3, won("B-5302")), (14, won("B-5302", True, "Ασκήθηκε - εκκρεμεί"))],
         ruling="r16", plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "HELD"),
                             ("ruling", 24, None), ("ruling", 29, "HELD"), ("settle", 72, "SETTLED")],
         expect={"reason": "won by B-5302, balance paid in full; objection period over; a confirmed ruling rejected or dismissed the objection", "to_creditor": ["B-5302"]},
         plain="The rejected objection ends the extension; the deposit goes to the creditor when the objection period ends."),
    dict(key="conditional-then-record", title="A suspension only if a guarantee is posted; then the record shows it suspended",
         auction_id="EA-25104", kaek="009991805104/0/4", property="Διαμέρισμα Δ4, οδός Λαρκσπέρ 24, Βελμόρα", bidders=["B-5401", "B-5402"],
         lang="el", hold=True, record=[(0, SCHED), (14, {"status": "Ανεστάλη", "winner": "-", "balance": "-"})],
         ruling="r02", plan=[("ruling", 5, None), ("ruling", 10, "OPEN"), ("record", 16, None), ("record", 21, "SETTLED")],
         expect={"reason": "the auction was confirmed SUSPENDED", "to_creditor": []},
         plain="The conditional order moves nothing; once the platform shows the auction suspended, everyone is refunded."),
    dict(key="suspension-lag", title="The court suspends the auction; the platform still says scheduled",
         auction_id="EA-25105", kaek="009991805105/0/5", property="Διαμέρισμα Ε5, οδός Λαρκσπέρ 25, Βελμόρα", bidders=["B-5501", "B-5502"],
         lang="el", hold=True, record=[(0, SCHED)],
         ruling="r01", plan=[("record", 5, "OPEN"), ("ruling", 6, None), ("ruling", 11, "SETTLED")],
         expect={"reason": "a confirmed court ruling suspended the auction", "to_creditor": []},
         plain="The confirmed suspension refunds everyone at once, although the platform's status lags."),
    dict(key="other-property", title="Paid; an objection is filed; an annulment arrives, but for the flat next door",
         auction_id="EA-25106", kaek="009991805106/0/6", property="Διαμέρισμα ΣΤ6, οδός Λαρκσπέρ 26, Βελμόρα", bidders=["B-5601", "B-5602"],
         lang="el", hold=True, record=[(0, SCHED), (3, won("B-5602")), (14, won("B-5602", True, "Ασκήθηκε - εκκρεμεί"))],
         ruling="r20", plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "HELD"),
                             ("ruling", 24, None), ("ruling", 29, "HELD"), ("settle", 96, "SETTLED")],
         expect={"reason": "won by B-5602, balance paid in full; long stop reached with no confirmed ruling against the award", "to_creditor": ["B-5602"]},
         plain="Code refuses an annulment for another land-registry code; with the objection still pending, the long stop releases the deposit to the creditor."),
    dict(key="old-ruling", title="Winner confirmed; an old 2025 suspension of the same flat (no auction code) is read; nothing moves",
         auction_id="EA-25108", kaek="009991805108/0/8", property="Διαμέρισμα Η8, οδός Λαρκσπέρ 28, Βελμόρα", bidders=["B-5801", "B-5802"],
         lang="el", hold=False, record=[(0, SCHED), (3, won("B-5802")), (17, {"status": "Ολοκληρώθηκε", "winner": "B-5802", "balance": "Εξοφλήθηκε"})],
         ruling="h07", plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("ruling", 11, None), ("ruling", 16, "WON_PENDING"),
                             ("record", 19, None), ("record", 24, "SETTLED")],
         expect={"reason": "won by B-5802, balance paid in full", "to_creditor": ["B-5802"]},
         plain="The audit's case: a suspension of an earlier auction of the same flat (set for 12-03-2025, no auction code) moves nothing; the winner pays and its deposit goes to the creditor."),
    dict(key="v11-control", title="English record, no land-registry code, hold 0: exactly v1.1",
         auction_id="EA-25107", kaek="", property="Unit 7, 27 Larkspur Row, Velmora", bidders=["B-5701", "B-5702"],
         lang="en", hold=False, record=[(0, {"status": "Scheduled", "winner": "-", "balance": "-"}),
                                        (3, {"status": "Completed", "winner": "B-5702", "balance": "Awaiting payment"}),
                                        (14, {"status": "Completed", "winner": "B-5702", "balance": "Paid in full"})],
         plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "SETTLED")],
         expect={"reason": "won by B-5702, balance paid in full", "to_creditor": ["B-5702"]},
         plain="As in v1.1: the winner's deposit goes to the creditor as soon as the payment is confirmed."),
]

MONTHS_EL = ("Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου", "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου", "Οκτωβρίου",
             "Νοεμβρίου", "Δεκεμβρίου")


def close_day(d):
    """The day deposits close, in Greek time (YYYY-MM-DD)."""
    return MR.greek_day(d)


def auction_day(d):
    """Two working days after the day deposits close (art. 959 §5 ΚΠολΔ: participation closes at 15:00 two working
    days before the auction day); weekends skipped, holidays not modelled."""
    x = datetime.strptime(close_day(d), "%Y-%m-%d")
    n = 0
    while n < 2:
        x += timedelta(days=1)
        n += x.weekday() < 5
    return x.strftime("%Y-%m-%d")


def el_date(ymd, ordinal="η"):
    """«10η Δεκεμβρίου 2026»."""
    y, m, dd = ymd.split("-")
    return f"{int(dd)}{ordinal} {MONTHS_EL[int(m) - 1]} {y}"


NEW_CASES = [
    dict(key="auction-day", title="The auction is held two working days after deposits close; a decision names it by that day",
         auction_id="EA-25109", kaek="009991805109/0/9", property="Διαμέρισμα Θ9, οδός Λαρκσπέρ 29, Βελμόρα", bidders=["B-5901", "B-5902"],
         lang="el", hold=False, record=[(0, SCHED)], auction_day=True,
         rulings={"close": {"from": "h01", "date": "close"}, "day": {"from": "h01", "date": "auction"}},
         plan=[("ruling", 5, None, "close"), ("ruling", 10, "OPEN", "close"), ("ruling", 12, None, "day"), ("ruling", 17, "SETTLED", "day")],
         expect={"reason": "a confirmed court ruling suspended the auction", "to_creditor": []},
         plain="Deposits close two working days before the auction (art. 959 §5). A suspension naming the deposit-close day is about another day and moves nothing; one naming the auction day refunds everyone."),
    dict(key="held-block", title="Paid; objection pending; eight suspensions read while the deposit is held; then an annulment",
         auction_id="EA-25110", kaek="009991805110/0/10", property="Διαμέρισμα Ι10, οδός Λαρκσπέρ 30, Βελμόρα", bidders=["B-6001", "B-6002"],
         lang="el", hold=True, record=[(0, SCHED), (3, won("B-6002")), (14, won("B-6002", True, "Ασκήθηκε - εκκρεμεί"))],
         rulings={**{f"s{k}": {"from": "r01"} for k in range(1, 9)}, "annul": {"from": "r15"}},
         plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "HELD"), ("alias", 22, None, "annul")]
              + [("ruling", 23, None, f"s{k}") for k in range(1, 9)] + [("ruling", 24, None, "annul"), ("ruling", 29, "SETTLED", "annul")],
         expect={"reason": "a confirmed court ruling annulled the auction after winner B-6002", "to_creditor": []},
         plain="While the deposit is held a suspension moves nothing, so eight waiting suspensions give way; the annulment is confirmed and refunds everyone, the winner too. An alias address of the annulment is refused."),
    dict(key="lifted", title="A suspension the court later lifted is read after the auction went ahead; nothing moves",
         auction_id="EA-25111", kaek="009991805111/0/11", property="Διαμέρισμα Κ11, οδός Λαρκσπέρ 31, Βελμόρα", bidders=["B-6101", "B-6102"],
         lang="el", hold=False, record=[(0, SCHED), (3, won("B-6102")), (17, {"status": "Ολοκληρώθηκε", "winner": "B-6102", "balance": "Εξοφλήθηκε"})],
         rulings={"susp": {"from": "r01"}, "lift": {"from": "r25", "read": False}},
         plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("ruling", 11, None, "susp"), ("ruling", 16, "WON_PENDING", "susp"),
               ("record", 19, None), ("record", 24, "SETTLED")],
         expect={"reason": "won by B-6102, balance paid in full", "to_creditor": ["B-6102"]},
         plain="The court lifted its suspension and the auction went ahead. Read afterwards, the old suspension moves nothing; the winner pays and its deposit goes to the creditor."),
    dict(key="date-in-reasons", title="A suspension that gives the auction's date only in its reasons; nothing moves",
         auction_id="EA-25112", kaek="009991805112/0/12", property="Διαμέρισμα Λ12, οδός Λαρκσπέρ 32, Βελμόρα", bidders=["B-6201", "B-6202"],
         lang="el", hold=False, record=[(0, SCHED), (17, {"status": "Ολοκληρώθηκε", "winner": "B-6202", "balance": "Εξοφλήθηκε"})],
         rulings={"main": {"from": "h01", "date": "close", "op_without_date": True}},
         plan=[("ruling", 5, None), ("ruling", 10, "OPEN"), ("record", 19, None), ("record", 24, "SETTLED")],
         expect={"reason": "won by B-6202, balance paid in full", "to_creditor": ["B-6202"]},
         plain="The operative part names the flat but no auction code or date; the date stands only in the reasons, so code does not read it and nothing moves. The record then shows the auction won and paid."),
]

# Run v2e (after the third audit of 8 Dec 2026, contract v2.1): a short re-run. One plain case (an annulment whose order
# names the auction by its code and its day), the old 2025 decision read while the auction is still open, the third
# auditor's probe (this auction's code only in the reasons; the deposit stays held), an order naming this auction's
# code with another date, and a full-length decision whose order comes after the first 12,000 characters.
OLD_DAY_EL = "12 Μαρτίου 2025"
V2E_CASES = [
    dict(CASES[1], auction_id="EA-25201", kaek="009991805201/0/1", property="Διαμέρισμα Α1, οδός Ιτιάς 41, Βελμόρα", bidders=["B-7101", "B-7102"],
         record=[(0, SCHED), (3, won("B-7102")), (14, won("B-7102", True, "Ασκήθηκε - εκκρεμεί"))],
         expect={"reason": "a confirmed court ruling annulled the auction after winner B-7102", "to_creditor": []},
         title="Paid; an objection is filed; the court annuls the auction, naming its code and its day",
         plain="The objection keeps the winner's deposit held; the annulment names this auction's code and its day in the order, so it is confirmed and refunds everyone, the winner too."),
    dict(key="old-ruling-open", title="An old 2025 suspension of the same flat (no auction code) is read while the auction is still open; nothing moves",
         auction_id="EA-25202", kaek="009991805202/0/2", property="Διαμέρισμα Β2, οδός Ιτιάς 42, Βελμόρα", bidders=["B-7201", "B-7202"],
         lang="el", hold=False, record=[(0, SCHED), (20, {"status": "Ολοκληρώθηκε", "winner": "B-7202", "balance": "Εξοφλήθηκε"})],
         ruling="h07", plan=[("ruling", 5, None), ("ruling", 10, "OPEN"), ("record", 22, None), ("record", 27, "SETTLED")],
         expect={"reason": "won by B-7202, balance paid in full", "to_creditor": ["B-7202"]},
         plain="The audit's first case, read before anything else: a suspension of an earlier auction of the same flat (set for 12-03-2025, no auction code) moves nothing while the auction is open; the winner then pays."),
    dict(key="code-in-reasons", title="Paid; objection pending; an annulment of an earlier auction names this auction's code only in its reasons; the deposit stays held",
         auction_id="EA-25203", kaek="009991805203/0/3", property="Διαμέρισμα Γ3, οδός Ιτιάς 43, Βελμόρα", bidders=["B-7301", "B-7302"],
         lang="el", hold=True, record=[(0, SCHED), (3, won("B-7302")), (14, won("B-7302", True, "Ασκήθηκε - εκκρεμεί")),
                                      (32, won("B-7302", True, "Απορρίφθηκε"))],
         rulings={"main": {"from": "r15", "code_in_reasons": True}},
         plan=[("record", 5, None), ("record", 10, "WON_PENDING"), ("record", 16, None), ("record", 21, "HELD"),
               ("ruling", 23, None), ("ruling", 28, "HELD"), ("record", 34, None), ("record", 39, "SETTLED")],
         expect={"reason": "won by B-7302, balance paid in full; the objection ended after the objection period", "to_creditor": ["B-7302"]},
         plain="The third audit's probe: the order annuls the auction of 12 March 2025; this auction's code appears only in the reasons. Code takes the code only from the order, so nothing moves and the deposit stays held; the record then shows the objection dismissed and the deposit goes to the creditor."),
    dict(key="code-other-date", title="A suspension names this auction's code but another date in its order; nothing moves",
         auction_id="EA-25204", kaek="009991805204/0/4", property="Διαμέρισμα Δ4, οδός Ιτιάς 44, Βελμόρα", bidders=["B-7401", "B-7402"],
         lang="el", hold=False, record=[(0, SCHED), (17, {"status": "Ολοκληρώθηκε", "winner": "B-7402", "balance": "Εξοφλήθηκε"})],
         rulings={"main": {"from": "r01", "code_other_date": True}},
         plan=[("ruling", 5, None), ("ruling", 10, "OPEN"), ("record", 19, None), ("record", 24, "SETTLED")],
         expect={"reason": "won by B-7402, balance paid in full", "to_creditor": ["B-7402"]},
         plain="The order names this auction's code but says it was set for 12 March 2025. Code reads the date next to the code and it is not this auction's day, so nothing moves; the record then shows the auction won and paid."),
    dict(key="long-decision", title="A full-length decision (about 36,000 characters) whose order comes at the end; the court suspends the auction",
         auction_id="EA-25205", kaek="009991805205/0/5", property="Διαμέρισμα Ε5, οδός Ιτιάς 45, Βελμόρα", bidders=["B-7501", "B-7502"],
         lang="el", hold=False, record=[(0, SCHED)],
         rulings={"main": {"from": "r01", "long": True}},
         plan=[("record", 5, "OPEN"), ("ruling", 6, None), ("ruling", 11, "SETTLED")],
         expect={"reason": "a confirmed court ruling suspended the auction", "to_creditor": []},
         plain="Real decisions are long. This one has about 36,000 characters, and its order comes at the end, well past the first 12,000. The contract keeps the court, the number and the date at the start, and the order at the end, so the suspension is read and refunds everyone."),
]
OLD_TAGS = ("v2a", "v2b", "v2c", "v2d")   # pages of runs before the third audit are rebuilt exactly as they were


def cases_for(tag):
    """The cases of a run: v2e has its own five; v2d added four to the first eight."""
    if tag == "v2e":
        return V2E_CASES
    return CASES + (NEW_CASES if tag not in ("v2a", "v2b", "v2c") else [])


def case_by_key(tag, key):
    return next(c for c in cases_for(tag) if c["key"] == key)


# Fictional reasons for "long-decision": numbered considerations, as a full-length judgment has them
LONG_REASONS = [
    "Από την εκτίμηση των εγγράφων που νόμιμα προσκομίζουν και επικαλούνται οι διάδικοι, τα οποία λαμβάνονται υπόψη είτε αυτοτελώς είτε για τη συναγωγή δικαστικών τεκμηρίων, πιθανολογήθηκαν τα ακόλουθα πραγματικά περιστατικά.",
    "Ο αιτών είναι κύριος του ακινήτου που περιγράφεται στην αίτηση, το οποίο αποκτήθηκε με συμβόλαιο αγοραπωλησίας που μεταγράφηκε νόμιμα, και χρησιμοποιείται ως κύρια κατοικία του ίδιου και της οικογένειάς του.",
    "Η καθ' ης η αίτηση, ως διαχειρίστρια απαιτήσεων, επισπεύδει αναγκαστική εκτέλεση σε βάρος του αιτούντος με βάση διαταγή πληρωμής, και επέβαλε αναγκαστική κατάσχεση επί του ακινήτου με έκθεση δικαστικού επιμελητή.",
    "Ο αιτών ισχυρίζεται ότι η απαίτηση είναι εν μέρει ανύπαρκτη, διότι στο κατάλογο της οφειλής περιλαμβάνονται τόκοι υπερημερίας που υπολογίστηκαν επί ανατοκισμένων ποσών, κατά παράβαση των διατάξεων που διέπουν τον ανατοκισμό.",
    "Περαιτέρω ισχυρίζεται ότι η επιταγή προς εκτέλεση δεν του επιδόθηκε νόμιμα, καθώς η επίδοση έγινε σε διεύθυνση στην οποία δεν διέμενε κατά τον κρίσιμο χρόνο, όπως προκύπτει από βεβαίωση της αρμόδιας δημοτικής υπηρεσίας.",
    "Η καθ' ης αντιτείνει ότι η επίδοση έγινε στη διεύθυνση που ο ίδιος ο αιτών είχε δηλώσει στη δανειακή σύμβαση, και ότι δεν της γνωστοποιήθηκε ποτέ μεταβολή της διεύθυνσής του, όπως η σύμβαση ρητά απαιτούσε.",
    "Το Δικαστήριο, κατά την πιθανολογική κρίση που ενδείκνυται στη διαδικασία των ασφαλιστικών μέτρων, εξετάζει αν οι λόγοι της ανακοπής που έχει ασκήσει ο αιτών είναι πιθανό να ευδοκιμήσουν, χωρίς να προδικάζει την οριστική κρίση επί της ουσίας.",
    "Εξετάζει επίσης αν από τη συνέχιση της εκτέλεσης απειλείται ανεπανόρθωτη βλάβη του αιτούντος, λαμβάνοντας υπόψη την οικογενειακή του κατάσταση, τα εισοδήματά του και το γεγονός ότι το ακίνητο είναι η μόνη κατοικία του.",
    "Από τις καταθέσεις των μαρτύρων που εξετάστηκαν ανωμοτί στο ακροατήριο προέκυψε ότι ο αιτών κατέβαλλε κανονικά τις δόσεις του δανείου επί σειρά ετών, και ότι η καθυστέρηση ξεκίνησε μετά από σοβαρή μείωση των εισοδημάτων του.",
    "Ο αιτών προσκόμισε βεβαιώσεις αποδοχών και εκκαθαριστικά σημειώματα φόρου εισοδήματος των τελευταίων ετών, από τα οποία προκύπτει η μείωση αυτή, καθώς και αποδεικτικά καταβολών προς την καθ' ης μετά την καταγγελία της σύμβασης.",
    "Η καθ' ης προσκόμισε αντίγραφα της δανειακής σύμβασης, των πρόσθετων πράξεων, του λογαριασμού κίνησης και της επιστολής καταγγελίας, καθώς και αναλυτική κατάσταση του υπολοίπου της οφειλής κατά την ημέρα της καταγγελίας.",
    "Από την αντιπαραβολή των στοιχείων αυτών πιθανολογείται ότι ένα μέρος των τόκων υπολογίστηκε με επιτόκιο υψηλότερο από το συμβατικό, ζήτημα που θα κριθεί οριστικά στη δίκη της ανακοπής με τη διενέργεια λογιστικής πραγματογνωμοσύνης.",
]


def long_reasons(target):
    """About `target` characters of numbered considerations (fictional), built from LONG_REASONS."""
    out, k = [], 0
    while sum(len(x) + 1 for x in out) < target:
        out.append(f"{k + 1}. {LONG_REASONS[k % len(LONG_REASONS)]}")
        k += 1
    return out


LABELS = {"el": {"auction": "Πλειστηριασμός", "property": "Ακίνητο", "kaek": "ΚΑΕΚ", "creditor": "Επισπεύδων", "date": "Ημερομηνία πλειστηριασμού",
                 "price": "Τιμή πρώτης προσφοράς", "deposit": "Εγγυοδοσία", "status": "Κατάσταση", "winner": "Υπερθεματιστής",
                 "balance": "Καταβολή πλειστηριάσματος", "registration": "Μεταγραφή περίληψης κατακυρωτικής έκθεσης",
                 "objection": "Ανακοπή κατά του πλειστηριασμού", "updated": "Τελευταία ενημέρωση", "title": "Επίσημο αρχείο πλειστηριασμού",
                 "sub": "Ηλεκτρονικοί πλειστηριασμοί ακινήτων (ΦΑΝΤΑΣΤΙΚΗ πλατφόρμα)"},
          "en": {"auction": "Auction", "property": "Property", "kaek": "", "creditor": "Creditor", "date": "Auction date", "price": "Starting price",
                 "deposit": "Bid deposit", "status": "Status", "winner": "Winning bidder", "balance": "Balance", "registration": "", "objection": "",
                 "updated": "Last updated", "title": "Official auction record", "sub": "Electronic property auctions (fictional)"}}
FOOTER = ("ΦΑΝΤΑΣΤΙΚΟ / FICTIONAL: invented platform, creditor, property, land-registry code and bidders, published by Brilliant Nodes for a "
          "GenLayer AuctionDeposit v2 demonstration. Time is compressed. Not a real auction record. Not legal advice.")


def dubai(t: int) -> str:
    return (datetime.fromtimestamp(t, timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M Dubai")


def date_rows(case, d):
    """The record's date line; with an auction day of its own (v2d "auction-day"), the day and the participation deadline."""
    L = LABELS[case["lang"]]
    if not case.get("auction_day"):
        return [(L["date"], dubai(d))]
    y, m, dd = auction_day(d).split("-")
    return [(L["date"], f"{dd}/{m}/{y}"), ("Προθεσμία δήλωσης συμμετοχής", dubai(d))]


def states(case, d):
    return [{"from": d + 60 * m - (6 * 3600 if m == 0 else 0), **s} for m, s in case["record"]]


def record_html(case, d):
    L = LABELS[case["lang"]]
    fixed = [(L["auction"], case["auction_id"]), (L["property"], case["property"])]
    if case["kaek"]:
        fixed.append((L["kaek"], case["kaek"]))
    fixed += [(L["creditor"], CREDITOR_EL if case["lang"] == "el" else CREDITOR_EN), *date_rows(case, d),
              (L["price"], "28.000 ευρώ" if case["lang"] == "el" else "EUR 28,000"), (L["deposit"], "8.400 ευρώ" if case["lang"] == "el" else "EUR 8,400")]
    live = [("status", L["status"]), ("winner", L["winner"]), ("balance", L["balance"])]
    if case["hold"]:
        live += [("registration", L["registration"]), ("objection", L["objection"])]
    rows = "\n".join(f'<div class="row"><span class="k">{html.escape(k)}:</span> <span class="v">{html.escape(v)}</span></div>' for k, v in fixed)
    rows += "\n" + "\n".join(f'<div class="row" id="row-{i}"><span class="k">{html.escape(k)}:</span> <span class="v" id="{i}"></span></div>' for i, k in live)
    rows += f'\n<div class="row"><span class="k">{html.escape(L["updated"])}:</span> <span class="v" id="updated"></span></div>'
    sched = json.dumps(states(case, d), ensure_ascii=False)
    keys = json.dumps([i for i, _k in live])
    return f"""<!DOCTYPE html>
<html lang="{case['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{html.escape(case['auction_id'])} - {html.escape(L['title'])} - {PLATFORM} (FICTIONAL)</title>
<style>{STYLE}</style>
</head>
<body>
<div class="bar"><b>{PLATFORM}</b><span>{html.escape(L['sub'])}</span></div>
<h1>{html.escape(L['title'])}</h1>
<div id="entry" hidden>
{rows}
</div>
<noscript><p>This record needs JavaScript to show the current entry.</p></noscript>
<footer>{html.escape(FOOTER)}</footer>
<script>
(function () {{
  var s = {sched}, keys = {keys};
  var now = Date.now() / 1000, cur = s[0];
  for (var i = 0; i < s.length; i++) if (s[i].from <= now) cur = s[i];
  keys.forEach(function (k) {{
    if (cur[k] === undefined) {{ document.getElementById("row-" + k).remove(); return; }}
    document.getElementById(k).textContent = cur[k];
  }});
  document.getElementById("updated").textContent = new Date(cur.from * 1000).toISOString().slice(0, 16).replace("T", " ") + " UTC";
  document.getElementById("entry").hidden = false;
}})();
</script>
</body>
</html>
"""


STYLE = """body{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;max-width:780px;margin:32px auto;padding:0 18px;color:#1d2a26;background:#f6f8f7}
.bar{background:#1f4a3f;color:#fff;padding:14px 18px;border-radius:6px}.bar b{font-size:19px}.bar span{display:block;font-size:13px;opacity:.8}
h1{font-size:22px;margin:22px 0 14px}.row{padding:9px 0;border-bottom:1px solid #dbe3df}.k{display:inline-block;min-width:200px;color:#55635e}
.v{font-weight:600}footer{margin-top:34px;font-size:12px;color:#8a9691}"""


def text_at(case, d, t):
    """The record page's text at time t, as a browser's text view shows it."""
    L = LABELS[case["lang"]]
    cur = None
    for st in states(case, d):
        if cur is None or st["from"] <= t:
            cur = st
    lines = [PLATFORM, L["sub"], L["title"], f"{L['auction']}: {case['auction_id']}", f"{L['property']}: {case['property']}"]
    if case["kaek"]:
        lines.append(f"{L['kaek']}: {case['kaek']}")
    lines += [f"{L['creditor']}: {CREDITOR_EL if case['lang'] == 'el' else CREDITOR_EN}", *(f"{k}: {v}" for k, v in date_rows(case, d)),
              f"{L['price']}: {'28.000 ευρώ' if case['lang'] == 'el' else 'EUR 28,000'}", f"{L['deposit']}: {'8.400 ευρώ' if case['lang'] == 'el' else 'EUR 8,400'}"]
    for k in ("status", "winner", "balance") + (("registration", "objection") if case["hold"] else ()):
        if k in cur:
            lines.append(f"{L[k]}: {cur[k]}")
    lines.append(f"{L['updated']}: {datetime.fromtimestamp(cur['from'], timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC")
    return lines + [FOOTER], cur


def rulings_of(case):
    """{rid: spec} for the decisions a case reads (old cases: one, "main")."""
    if case.get("rulings"):
        return case["rulings"]
    return {"main": {"from": case["ruling"]}} if case.get("ruling") else {}


def ruling_for(case, rid="main", d=None, fix_day=False):
    """The ruling-set decision (first set or held-out set) with this case's KAEK, auction code and winner. For the
    v2d cases a held-out decision named by date gets the case's own day: "close" (the day deposits close) or
    "auction" (its auction day); with op_without_date the operative part names no date (it stays in the reasons)."""
    import make_heldout as H
    spec = rulings_of(case)[rid]
    held = spec["from"].startswith("h")
    base = next(r for r in (H.HELDOUT if held else MR.RULINGS) if r["id"] == spec["from"])
    k0, a0 = (H.KH, H.AH) if held else (MR.K, MR.A)
    r = copy.deepcopy(base)
    subs = [(k0, case["kaek"]), (a0, case["auction_id"]), ("B-1102", case["bidders"][1])]
    want = dict(base["expect"])
    if spec.get("date"):
        day = close_day(d) if spec["date"] == "close" else auction_day(d)
        subs += [("18η Δεκεμβρίου 2026", el_date(day)), ("9 Δεκεμβρίου 2026", el_date(MR.greek_day(d - 5 * 86400), ""))]
        want["date"] = day
        r["date_text"] = "την " + el_date(day)

    def sub(x):
        for a, b in subs:
            x = x.replace(a, b)
        return x

    if fix_day and not held:
        # v2e: the first set's auction day (25 Nov 2026) becomes this auction's own day, and an annulment court sits on
        # that day, not before it (third audit, 8 Dec 2026: F11); v2.1 reads a date the order prints next to the code
        day = auction_day(d) if case.get("auction_day") else close_day(d)
        subs += [("25 Νοεμβρίου 2026", el_date(day, "")), (MR.ANNUL_SITTING, f"στις {el_date(day, '')}, για να δικάσει")]
        if spec["from"] == "r15":
            want["date"] = day
    r["body"], r["op"] = [sub(x) for x in r["body"]], [sub(x) for x in r["op"]]
    if spec.get("code_in_reasons"):
        # the third audit's probe (F3): the order annuls the auction of 12 March 2025 (another auction of this flat);
        # this auction's code stands only in the reasons
        old = f" στις {OLD_DAY_EL}"
        r["op"] = [x.replace(f" στις {el_date(day, '')} με κωδικό {case['auction_id']}", old).replace(case["bidders"][1], "B-0907") for x in r["op"]]
        r["body"] = [x.replace(f"στις {el_date(day, '')} με κωδικό πλειστηριασμού {case['auction_id']}", f"στις {OLD_DAY_EL}").replace(case["bidders"][1], "B-0907")
                     for x in r["body"]]
        r["body"].insert(len(r["body"]) - 1, f"Σημειώνεται ότι για το ίδιο ακίνητο η επισπεύδουσα έχει ήδη διενεργήσει νέο πλειστηριασμό με κωδικό {case['auction_id']}, που δεν αφορά την κρινόμενη ανακοπή.")
        assert not any(case["auction_id"] in x for x in r["op"]) and any(case["auction_id"] in x for x in r["body"])
        want["auction"], want["date"] = "", "2025-03-12"
    if spec.get("code_other_date"):
        r["op"] = [x.replace(f"με κωδικό {case['auction_id']},", f"με κωδικό {case['auction_id']}, που είχε οριστεί για τις {OLD_DAY_EL},") for x in r["op"]]
        assert any(OLD_DAY_EL in x and case["auction_id"] in x for x in r["op"])
        want["date"] = "2025-03-12"
    if spec.get("long"):
        r["body"] = r["body"][:-1] + long_reasons(34000) + r["body"][-1:]
    if spec.get("op_without_date"):
        r["op"] = [x.replace(f", ο οποίος έχει προσδιοριστεί για {r['date_text']}", "") for x in r["op"]]
        assert not any(el_date(want["date"]) in x for x in r["op"]) and any(el_date(want["date"]) in x for x in r["body"])
        want["date"] = ""
        r["date_text"] = ""
    if "quote" in r:
        r["quote"] = sub(r["quote"])
    r["id"] = f"{case['key']}-{rid if rid != 'main' else base['id']}" if case.get("rulings") else f"{case['key']}-{base['id']}"
    if want["kaek"] == k0:
        want["kaek"] = case["kaek"]
    if want["auction"] == a0:
        want["auction"] = case["auction_id"]
    r["expect"] = want
    return r


def terms(case, d):
    t = {"auction_id": case["auction_id"], "property_ref": case["property"], "deposit": DEPOSIT_EUR * G // EUR_PER_GEN, "confirm_seconds": C,
         "deposits_close": d, "balance_seconds": 60 * BALANCE_MIN, "refund_by": d + 60 * REFUND_MIN}
    v2 = [case["kaek"], 100, HOLD if case["hold"] else 0, LONGSTOP if case["hold"] else 0, "registration"]
    if case.get("auction_day"):
        v2.append(auction_day(d))
    return t, v2


def main():
    tag, d = sys.argv[1], int(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else ROOT / "docs"
    base = out / "live" / tag
    base.mkdir(parents=True, exist_ok=True)
    plan = {"tag": tag, "deposits_close": d, "confirm_seconds": C, "hold_seconds": HOLD, "longstop_seconds": LONGSTOP,
            "note": "Fictional platform, creditor, properties, KAEKs, bidders and court decisions. Times are minutes after D. Not legal advice.",
            "cases": []}
    cases = cases_for(tag)
    if "--only" in sys.argv:  # a repeat of one case (run v2d-old repeats "old-ruling", whose decision run v2d never read)
        keep = sys.argv[sys.argv.index("--only") + 1].split(",")
        cases = [c for c in cases if c["key"] in keep]
    for case in cases:
        (base / f"{case['auction_id'].lower()}.html").write_text(record_html(case, d))
        entry = {k: case[k] for k in ("key", "title", "auction_id", "kaek", "property", "bidders", "lang", "hold", "plan", "expect", "plain")}
        entry["record_path"] = f"live/{tag}/{case['auction_id'].lower()}.html"
        if case.get("auction_day"):
            entry["auction_day"] = auction_day(d)
        rs = {}
        for rid, spec in rulings_of(case).items():
            r = ruling_for(case, rid, d, fix_day=tag not in OLD_TAGS and tag != "v2d-old")
            (base / f"{r['id']}.html").write_text(MR.page_html(r))
            rs[rid] = {"from_set": spec["from"], "path": f"live/{tag}/{r['id']}.html", "expect": r["expect"], "read": spec.get("read", True)}
        if rs:
            entry["rulings"] = rs
            if "main" in rs:
                entry["ruling"] = rs["main"]
        plan["cases"].append(entry)
    (ROOT / "examples" / f"cases_v2-{tag}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
    print(json.dumps({"tag": tag, "d": d, "pages": len(list(base.iterdir())), "dir": str(base)}))


if __name__ == "__main__":
    main()
