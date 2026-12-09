"""v2.1: tests for the eight mutants that survived the final independent check of 9 Dec 2026 (READY AFTER SMALL FIXES).

The contract did not change. Each test pins behaviour the code already had and no test checked:
V   the auction code counts as "in the order" only as a whole code: EA-24117 does not stand inside EA-241170
    (this one touches money: with a plain substring match, a code only in the reasons would refund everyone);
R   the order's heading is found when its spaces are non-breaking spaces (a long page keeps its order);
G   a bare "=====" is stripped from a decision page, long or short;
C   the kept page never exceeds PAGE_CHARS: the "(cut)" mark counts in the budget;
D   an order that leaves exactly no room is kept, and the page is exactly PAGE_CHARS long;
M   a page of exactly PAGE_CHARS characters is read whole;
FF  a lone accent between two spaces counts as white space when the heading is searched (as it is today; the
    page then reads no reading, because the comparison of the order keeps two spaces there: it fails safe);
HH  the kept start never runs into the order (a page whose start has no line break or space).
Every auction, property, decision and party is FICTIONAL.
"""
import json

from tests.v2.conftest import AID, CLOSE, KAEK, claim, env, mod, ranswer, ready, reconciled, rpage, rtwice  # noqa: F401  (env and mod are fixtures)
from tests.v2.test_v2_audit4 import DAY, TERMS

HEAD = "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"
END = "Κρίθηκε και δημοσιεύθηκε στη Βελμόρα."
OP = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID}."]


def read_(mod, answer, page):
    return mod._interpret_ruling(json.loads(answer), page)


def long_page(mod, heading=HEAD, op=OP, filler="Το δικαστήριο σκέφθηκε σύμφωνα με τον νόμο.\n"):
    reasons = filler * (2 * mod.PAGE_CHARS // len(filler))
    return "\n".join(["ΜΟΝΟΜΕΛΕΣ ΠΡΩΤΟΔΙΚΕΙΟ ΒΕΛΜΟΡΑΣ", "Αριθμός απόφασης 401/2026", reasons + heading] + op + [END])


# ------------------------------------------------------------------ V: a whole code, not a piece of a longer one


def test_a_code_from_the_reasons_does_not_count_inside_a_longer_code_in_the_order(mod):
    longer = AID + "0"  # EA-241170: another auction, in the order
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {longer}."]
    page = rpage(op, f"Η καθ' ης έχει ορίσει και νέο πλειστηριασμό με κωδικό {AID}.")
    r = read_(mod, ranswer(auction=AID), page)  # the answer copies this auction's code, which only the reasons print
    assert r["kind"] == "READ" and r["auction"] == "" and r["date"] == ""
    assert mod._ruling_effect(TERMS, r)[0] == "NONE"
    r2 = read_(mod, ranswer(auction=longer), page)  # the order's own code is another auction
    assert r2["auction"] == longer.upper() and mod._ruling_effect(TERMS, r2)[0] == "NONE"


def test_a_code_from_the_reasons_does_not_count_inside_a_longer_code_on_chain(env):
    ready(env)
    longer = AID + "0"
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {longer}."]
    page = rpage(op, f"Η καθ' ης έχει ορίσει και νέο πλειστηριασμό με κωδικό {AID}.")
    out = rtwice(env, page, ranswer(auction=AID), CLOSE + 100)
    assert out["effect"] == "NONE" and out["ruling"]["auction"] == "" and out["auction"]["state"] == "OPEN"
    assert claim(env, env.b1) == 0 and claim(env, env.b2) == 0
    reconciled(env)


# ------------------------------------------------------------------ R: a heading with non-breaking spaces


def test_a_heading_with_non_breaking_spaces_keeps_its_order_on_a_long_page(mod):
    page = long_page(mod, heading=HEAD.replace(" ", " "))
    out = mod._clean_ruling_page(page)
    assert len(page) > mod.PAGE_CHARS and out.endswith("\n".join(OP + [END]))
    r = read_(mod, ranswer(), out)
    assert r["kind"] == "READ" and mod._ruling_effect(TERMS, r)[0] == "SUSPENDS"


# ------------------------------------------------------------------ G: "=====" stripped


def test_a_bare_marker_line_is_stripped_from_short_and_long_decision_pages(mod):
    short = rpage(OP, "Σημείωση ===== τέλος.")
    assert "=====" not in mod._clean_ruling_page(short)
    long_ = long_page(mod, op=OP + ["====="])
    assert len(long_) > mod.PAGE_CHARS and "=====" not in mod._clean_ruling_page(long_)


# ------------------------------------------------------------------ C, D, M: the budget and its edges


def test_the_kept_page_never_exceeds_the_limit_with_the_cut_mark_counted(mod):
    page = long_page(mod, filler="y\n")  # one-character lines: the line cut drops at most two characters
    out = mod._clean_ruling_page(page)
    assert mod.CUT in out and mod.PAGE_CHARS - 2 <= len(out) <= mod.PAGE_CHARS


def test_an_order_that_leaves_exactly_no_room_is_kept(mod):
    prefix = "ΜΟΝΟΜΕΛΕΣ ΠΡΩΤΟΔΙΚΕΙΟ ΒΕΛΜΟΡΑΣ\n" + "Το δικαστήριο σκέφθηκε σύμφωνα με τον νόμο.\n" * 400
    head = mod._line_cut(prefix[:mod.RULING_HEAD_CHARS], keep_end=False)
    size = mod.PAGE_CHARS - len(head) - len(mod.CUT)  # the order's length that leaves room 0
    order = HEAD + "\n" + "\n".join(OP) + "\n"
    order += "x" * (size - len(order) - len(END)) + END
    assert len(order) == size
    page = prefix + order
    out = mod._clean_ruling_page(page)
    assert out == head + mod.CUT + order and len(out) == mod.PAGE_CHARS


def test_a_page_of_exactly_the_limit_is_read_whole(mod):
    page = rpage(OP)
    pad = mod.PAGE_CHARS - len(page)
    page = page.replace("Με την κρινόμενη αίτηση", "Με την κρινόμενη αίτηση" + " ." * (pad // 2) + "." * (pad % 2), 1)
    assert len(page) == mod.PAGE_CHARS
    assert mod._clean_ruling_page(page) == page


# ------------------------------------------------------------------ FF: a lone accent between two spaces


def test_a_lone_accent_between_spaces_counts_as_white_space_in_the_heading_search_and_reads_nothing(mod):
    odd = "ΓΙΑ ΤΟΥΣ ́ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"
    assert mod._operative_start("Σκεπτικό.\n" + odd + "\nΔΕΧΕΤΑΙ.") == len("Σκεπτικό.\n")
    out = mod._clean_ruling_page(long_page(mod, heading=odd))
    assert out.endswith("\n".join(OP + [END]))  # the order is kept ...
    r = read_(mod, ranswer(), out)
    assert r == {"kind": "NO_READING", "reason": "R2_NO_OPERATIVE_PART"}  # ... but not recognised as the order: nothing moves


# ------------------------------------------------------------------ HH: the kept start stops before the order


def test_the_kept_start_never_runs_into_the_order(mod):
    start = "A" * 2000  # no line break and no space before the heading
    order = HEAD + "\n" + "\n".join(OP) + "\n"
    order += "x" * (mod.PAGE_CHARS + 1000 - len(start) - len(order) - len(END)) + END
    page = start + order
    assert len(page) > mod.PAGE_CHARS and page.find(HEAD) < mod.RULING_HEAD_CHARS
    out = mod._clean_ruling_page(page)
    assert out != mod.TOO_LONG and out == mod.CUT + order and len(out) <= mod.PAGE_CHARS
