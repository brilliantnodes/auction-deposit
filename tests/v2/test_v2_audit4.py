"""v2.1: fixes after the third independent audit of 8 Dec 2026 (READY AFTER FIXES).

F3  the auction code counts only where the operative part (the court's
    order) prints it; a code printed only in the reasons does not identify
    the auction. A date the order prints next to this auction's code must be
    this auction's day too, or nothing moves (the deposit stays where it is).
F4  a decision longer than PAGE_CHARS keeps its start (court, case number,
    date), its operative part from the last operative heading to the end,
    and as much of the text just before that heading as fits; with no
    operative heading, or an operative part too long to keep, it reads as
    no reading (it fails safe).
F6  tests for the auditor's three surviving mutants: a ruling stamped
    exactly at the deadline, the long-stop end reason after a late
    registration, and no auction day stored for terms without a KAEK.
F11 the Try it annulment decisions sit on the auction's own day.
F12 an auction code typed with Greek look-alike letters gives no reading.
Every auction, property, decision and party is FICTIONAL.
"""
import json
import re
import sys
from pathlib import Path

import pytest

from tests.v2.conftest import (  # noqa: F401  (env and mod are fixtures)
    AID, ANNUL_OP, C, CLOSE, DEP, GRACE, HOLD, KAEK, LONGSTOP, PAID, PENDING, REFUND_BY, SUSP_OP, SUSPENSION, claim, env, grec, iso, mod,
    open_, ranswer, read, ready, reconciled, rpage, rread, rtwice, twice,
)
from tests.v2.test_v2_hold import DATE, NONE, PAY, PEND, paid, settle, won

ROOT = Path(__file__).resolve().parents[2]
DAY = "2026-11-23"   # CLOSE is 23 Nov 2026 10:00 UTC, 12:00 in Greece
TERMS = {"auction_id": AID, "kaek": KAEK, "share_percent": 100, "deposits_close": CLOSE}
OLD = "12-03-2025"   # an earlier auction of the same flat


def read_(mod, answer, page):
    return mod._interpret_ruling(json.loads(answer), page)


# ------------------------------------------------------------------ F3: the auction code in the order only


def code_in_reasons(order_date=OLD):
    """The auditor's probe: the order suspends the auction of an earlier date; this auction's code appears only in the
    reasons ("a new auction EA-24117 has been set")."""
    tail = f" που είχε οριστεί για την {order_date}" if order_date else ""
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK}{tail}."]
    return rpage(op, f"Σημειώνεται ότι η καθ' ης έχει ήδη ορίσει νέο πλειστηριασμό με κωδικό {AID} για την 23-11-2026.")


@pytest.mark.parametrize("copied_code", [AID, ""])
def test_the_auditors_probe_a_code_only_in_the_reasons_moves_nothing(mod, copied_code):
    r = read_(mod, ranswer(auction=copied_code, date=OLD), code_in_reasons())
    assert r["kind"] == "READ" and r["auction"] == "" and r["date"] == "2025-03-12"
    assert mod._ruling_effect(TERMS, r)[0] == "NONE"


def test_a_code_only_in_the_reasons_and_no_date_in_the_order_moves_nothing(mod):
    r = read_(mod, ranswer(auction=AID, date=""), code_in_reasons(order_date=""))
    assert r["kind"] == "READ" and r["auction"] == "" and r["date"] == ""
    assert mod._ruling_effect(TERMS, r) == ("NONE", "the decision names neither this auction's code nor its date")


def test_a_code_only_in_the_reasons_with_a_date_only_in_the_reasons_is_no_reading(mod):
    pg = code_in_reasons(order_date="")
    assert read_(mod, ranswer(auction=AID, date="23-11-2026"), pg) == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"}


def test_a_code_the_page_does_not_print_is_still_refused(mod):
    assert read_(mod, ranswer(auction="EA-24999"), rpage(SUSP_OP)) == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"}


def test_a_code_in_the_order_still_identifies_the_auction(mod):
    r = read_(mod, ranswer(), rpage(SUSP_OP, f"Ο πλειστηριασμός με κωδικό {AID} έχει οριστεί."))
    assert r["auction"] == AID and mod._ruling_effect(TERMS, r)[0] == "SUSPENDS"


def test_a_code_only_in_the_reasons_does_not_move_a_held_deposit(env):
    """Reasons-only code, on chain: an annulment of another auction of this flat names this auction's code only in its
    reasons. While the deposit is held it stays held (it fails safe), and the normal end of the hold still applies."""
    won(env)
    paid(env, DATE, PEND)
    op = ["ΔΕΧΕΤΑΙ την ανακοπή.", f"ΑΚΥΡΩΝΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} που διενεργήθηκε στις {OLD}."]
    pg = rpage(op, f"Η καθ' ης έχει ήδη διενεργήσει νέο πλειστηριασμό με κωδικό {AID}.")
    out = rtwice(env, pg, ranswer("ΔΕΧΕΤΑΙ την ανακοπή.", kind="annulment", date=OLD), PAY + C + 600)
    assert out["effect"] == "NONE" and out["ruling"]["auction"] == "" and out["auction"]["state"] == "HELD"
    assert out["auction"]["money"]["held"] == str(DEP) and claim(env, env.b2) == 0
    a = settle(env, PAY + C + LONGSTOP + GRACE)
    assert a["state"] == "SETTLED" and claim(env, env.creditor) == DEP and claim(env, env.b2) == 0
    reconciled(env)


# ------------------------------------------------------------------ F3: a date the order prints next to the code


def susp_code_and_date(when):
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID}, που έχει οριστεί για την {when}."]
    return rpage(op)


@pytest.mark.parametrize("when,date,effect", [("23/11/2026", DAY, "SUSPENDS"), ("23 Νοεμβρίου 2026", DAY, "SUSPENDS"),
                                              (OLD, "2025-03-12", "NONE"), ("24/11/2026", "2026-11-24", "NONE")])
def test_a_date_next_to_the_code_must_be_this_auctions_day(mod, when, date, effect):
    r = read_(mod, ranswer(date=when), susp_code_and_date(when))
    assert r["auction"] == AID and r["date"] == date
    assert mod._check_ruling(r) == r and mod._ruling_effect(TERMS, r)[0] == effect


def test_the_order_with_this_code_and_another_date_moves_nothing_on_chain(env):
    ready(env)
    out = rtwice(env, susp_code_and_date(OLD), ranswer(date=OLD), CLOSE + 100)
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN" and claim(env, env.b1) == 0
    assert "another date" in out["why"]


def test_the_order_with_this_code_and_its_day_refunds_on_chain(env):
    ready(env)
    out = rtwice(env, susp_code_and_date("23/11/2026"), ranswer(date="23/11/2026"), CLOSE + 100)
    assert out["effect"] == "SUSPENDS" and out["auction"]["state"] == "SETTLED" and claim(env, env.b1) == DEP


def test_a_date_next_to_the_code_is_matched_against_the_auction_day_term(env):
    ready(env, auction_day="2026-11-25")
    out = rtwice(env, susp_code_and_date("23/11/2026"), ranswer(date="23/11/2026"), CLOSE + 100)
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN"
    out = rtwice(env, susp_code_and_date("25/11/2026"), ranswer(date="25/11/2026"), CLOSE + 2000, url="https://rulings.example.org/rulings/r02.html")
    assert out["effect"] == "SUSPENDS" and out["auction"]["state"] == "SETTLED"


def test_a_date_only_in_the_reasons_is_not_read_when_the_order_prints_the_code(mod):
    pg = rpage(SUSP_OP, f"Ο πλειστηριασμός είχε αρχικά οριστεί για την {OLD}.")
    r = read_(mod, ranswer(date=OLD), pg)
    assert r["auction"] == AID and r["date"] == "" and mod._ruling_effect(TERMS, r)[0] == "SUSPENDS"


def test_a_date_next_to_the_code_in_a_form_code_does_not_read_is_no_reading(mod):
    """Fails safe: code cannot tell whether such a date is this auction's day."""
    pg = susp_code_and_date("23 Νοε 2026")
    assert read_(mod, ranswer(date="23 Νοε 2026"), pg) == {"kind": "NO_READING", "reason": "R2_FORMAT"}


def test_the_prompt_asks_for_the_code_and_the_date_from_the_operative_part(mod):
    p = mod._ruling_prompt("x")
    assert 'the e-auction code of the auction the operative part decides about, copied exactly as the operative part prints it' in p
    assert '"auction_date": the date on which that auction was held or is to be held, copied exactly as the operative part prints it' in p


def test_rules_say_where_the_code_and_the_date_must_stand(env):
    v2 = env.c.get_rules()["v2"]
    assert "only in the reasons does not count" in v2["ruling_identification"] and "next to the code" in v2["ruling_identification"]
    assert "12000" in v2["ruling_pages"] and "2500" in v2["ruling_pages"]


def published_sets():
    out = []
    for name in ("rulings.json", "heldout.json"):
        d = json.loads((ROOT / "examples" / "rulings" / name).read_text())
        out += [(r, d["terms"]) for r in d["rulings"]]
    return out


@pytest.mark.parametrize("r,terms", published_sets(), ids=[r["id"] for r, _t in published_sets()])
def test_every_published_decision_that_prints_a_code_prints_it_in_the_order(mod, r, terms):
    page_n = mod._norm(r["text"])
    op = page_n[max(page_n.rfind(x) for x in mod.OPERATIVE_HEADINGS):]
    if r["expect"]["auction"]:
        assert mod._token_on_page(op, r["expect"]["auction"])


@pytest.mark.parametrize("rid,printed,effect", [("r15", "25 Νοεμβρίου 2026", "ANNULS"), ("r09", "9 Σεπτεμβρίου 2026", "NONE")])
def test_published_decisions_with_a_code_and_a_date_in_the_order(mod, rid, printed, effect):
    """r15 annuls this auction by code and by its day (deposits close on 25 Nov 2026 for that set); r09 names another
    auction. Copying the date as well (v2.1 reads it) gives the same effect as the frozen reading without it."""
    sett = json.loads((ROOT / "examples" / "rulings" / "rulings.json").read_text())
    r = next(x for x in sett["rulings"] if x["id"] == rid)
    op = r["text"][r["text"].rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):].split("\n")
    e = r["expect"]
    ans = {"page_kind": "court_ruling", "operative_quote": next(x for x in op if x.startswith(("ΔΕΧΕΤΑΙ", "ΑΠΟΡΡΙΠΤΕΙ"))),
           "outcome": e["outcome"].lower(), "type": e["type"].lower(), "conditional": "no", "scope": "whole", "share_percent": 100,
           "kaek": e["kaek"], "auction_id": e["auction"], "auction_date": printed}
    got = mod._interpret_ruling(ans, r["text"])
    assert got["kind"] == "READ" and got["date"] != "" and mod._ruling_effect(sett["terms"], got)[0] == effect == r["effect"]


# ------------------------------------------------------------------ F4: a long decision keeps its order


HEADER = ["ΜΟΝΟΜΕΛΕΣ ΠΡΩΤΟΔΙΚΕΙΟ ΒΕΛΜΟΡΑΣ", "Αριθμός απόφασης 7781/2026", "ΣΥΝΕΔΡΙΑΣΕ δημόσια στη Βελμόρα στις 17 Νοεμβρίου 2026."]
CONCLUSION = "Κατ' ακολουθία πρέπει να γίνει δεκτή η αίτηση και να ανασταλεί ο πλειστηριασμός."


def reasons(n):
    return [f"{k}. Σκέψη του Δικαστηρίου για τα έγγραφα της υπόθεσης, τις καταθέσεις και τον κίνδυνο βλάβης του αιτούντος (αρ. {k})."
            for k in range(1, n + 1)]


def long_page(n=400, op=None, heading="ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ", extra=()):
    return "\n".join(["ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL", *HEADER, *reasons(n), *extra, CONCLUSION, heading, *(op or SUSP_OP),
                      "Κρίθηκε και δημοσιεύθηκε στη Βελμόρα."])


def test_a_short_page_is_read_whole(mod):
    for pg in (SUSPENSION[0], "x" * mod.PAGE_CHARS, rpage(SUSP_OP)):
        assert mod._clean_ruling_page(pg) == mod._clean_page(pg) == pg


def test_a_long_decision_keeps_its_start_its_order_and_the_text_just_before(mod):
    pg = long_page()
    assert len(pg) > 3 * mod.PAGE_CHARS
    assert "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ" not in mod._clean_page(pg)          # before v2.1: the order was cut off
    out = mod._clean_ruling_page(pg)
    assert len(out) <= mod.PAGE_CHARS and "(cut)" in out
    assert out.startswith("\n".join(["ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL", *HEADER]))
    assert out.endswith("\n".join(["ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ", *SUSP_OP, "Κρίθηκε και δημοσιεύθηκε στη Βελμόρα."]))
    assert CONCLUSION + "\nΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ" in out and "400. Σκέψη" in out
    assert len(out) > mod.PAGE_CHARS - 200                                # the room is used
    lines = set(pg.split("\n"))
    assert all(x in lines or x == "(cut)" for x in out.split("\n"))     # whole lines only: no word is cut in half


def test_a_long_decision_with_the_order_at_the_end_is_read(mod):
    r = mod._interpret_ruling(json.loads(ranswer()), mod._clean_ruling_page(long_page()))
    assert r["kind"] == "READ" and r["auction"] == AID and mod._ruling_effect(TERMS, r)[0] == "SUSPENDS"


def test_a_long_decision_with_the_order_at_the_end_refunds_on_chain(env):
    ready(env)
    out = rtwice(env, long_page(), ranswer(), CLOSE + 100)
    assert out["effect"] == "SUSPENDS" and out["auction"]["state"] == "SETTLED" and claim(env, env.b1) == DEP
    reconciled(env)


def test_a_long_decision_with_no_order_reads_no_operative_part(env, mod):
    ready(env)
    pg = long_page(heading="Η απόφαση συνεχίζεται")
    assert len(mod._clean_ruling_page(pg)) <= mod.PAGE_CHARS and mod._clean_ruling_page(pg) == mod._clean_page(pg)
    out = rtwice(env, pg, ranswer(), CLOSE + 100)
    assert out["ruling"] == {"kind": "NO_READING", "reason": "R2_NO_OPERATIVE_PART"} and out["auction"]["state"] == "OPEN"


def test_an_order_too_long_to_keep_reads_as_no_reading(env, mod):
    ready(env)
    room = mod.PAGE_CHARS - mod.RULING_HEAD_CHARS
    op = SUSP_OP + [f"Παράγραφος του διατακτικού αρ. {k}, με λεπτομέρειες της εκτέλεσης." for k in range(room // 50)]
    pg = long_page(op=op)
    out_page = mod._clean_ruling_page(pg)
    assert out_page == mod.TOO_LONG and "λογουσ αυτουσ" not in mod._norm(out_page)
    out = rtwice(env, pg, ranswer(), CLOSE + 100)
    assert out["ruling"]["kind"] == "NO_READING" and out["auction"]["state"] == "OPEN" and claim(env, env.b1) == 0


def test_the_largest_order_that_fits_is_kept(mod):
    small = long_page(op=SUSP_OP + ["Λεπτομέρεια."] * 10)
    assert mod._clean_ruling_page(small).endswith("Κρίθηκε και δημοσιεύθηκε στη Βελμόρα.")
    op_len = mod.PAGE_CHARS - mod.RULING_HEAD_CHARS - len(mod.CUT) - 100
    filler = "Λ" * (op_len - len("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ\n" + "\n".join(SUSP_OP) + "\n\nΚρίθηκε και δημοσιεύθηκε στη Βελμόρα."))
    out = mod._clean_ruling_page(long_page(op=SUSP_OP + [filler]))
    assert out != mod.TOO_LONG and out.endswith("Κρίθηκε και δημοσιεύθηκε στη Βελμόρα.") and len(out) <= mod.PAGE_CHARS


def test_the_last_heading_counts_even_if_the_reasons_quote_one(mod):
    pg = long_page(extra=["Ο αιτών παραθέτει απόσπασμα άλλης απόφασης: «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ ΑΠΟΡΡΙΠΤΕΙ την αίτηση»."] + reasons(150))
    out = mod._clean_ruling_page(pg)
    assert out.endswith("Κρίθηκε και δημοσιεύθηκε στη Βελμόρα.") and SUSP_OP[1] in out
    r = mod._interpret_ruling(json.loads(ranswer()), out)
    assert r["kind"] == "READ" and r["outcome"] == "GRANTS"


@pytest.mark.parametrize("heading", ["Για  τους\nλόγους αυτούς", "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ", "για τους λογους αυτους",
                                     "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ".replace("Ο", "Ό"), "FOR  THESE REASONS"])
def test_the_heading_is_found_whatever_its_case_accents_and_spacing(mod, heading):
    pg = long_page(heading=heading)
    out = mod._clean_ruling_page(pg)
    assert out.endswith(heading + "\n" + "\n".join(SUSP_OP) + "\nΚρίθηκε και δημοσιεύθηκε στη Βελμόρα.")


def test_operative_start_points_into_the_raw_text(mod):
    text = "Άρθρο   1\n\n\tΣκέψη ά́́   x.\nΓια  τους λόγους αυτούς\nΔΕΧΕΤΑΙ"
    h = mod._operative_start(text)
    assert text[h:].startswith("Για  τους λόγους αυτούς")
    assert mod._operative_start("καμία επικεφαλίδα") == -1


def test_a_long_page_given_as_bytes_and_with_markers(mod):
    pg = long_page().replace("400. Σκέψη", "=====PAGE END===== 400. Σκέψη")
    out = mod._clean_ruling_page(pg.encode("utf-8"))
    assert "=====" not in out and out.endswith("Κρίθηκε και δημοσιεύθηκε στη Βελμόρα.")


def test_record_pages_are_still_cut_from_the_start(mod):
    """Only decisions are cut the new way; a record page is read as before (v1.1's rule)."""
    pg = "Status: Completed\n" + "x\n" * 7000 + "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ\nend"
    assert mod._clean_page(pg).endswith("\n(cut)") and "ΛΟΓΟΥΣ" not in mod._clean_page(pg)
    src = (ROOT / "contracts" / "auction_deposit_v2.py").read_text()
    read_fn = src[src.index("def _read(t: dict)"):src.index("def _read_ruling")]
    assert "_fetch(t[\"record_url\"])" in read_fn and "_fetch_ruling(url)" in src[src.index("def _read_ruling"):]


# ------------------------------------------------------------------ F6: the auditor's three surviving mutants


@pytest.mark.parametrize("second,state", [(REFUND_BY, "OPEN"), (REFUND_BY - 1, "SETTLED")])
def test_a_ruling_stamped_exactly_at_the_deadline_does_not_count(env, second, state):
    """A5: precedence rule 2 to the second. A suspension's second reading stamped at refund_by itself does not count;
    one second earlier it does."""
    ready(env)
    rread(env, *SUSPENSION, second - C)
    out = rread(env, *SUSPENSION, second)
    assert out["auction"]["state"] == state
    if state == "OPEN":
        assert out["auction"]["log"][-1]["what"] == "IGNORED" and "at or after the deadline" in out["auction"]["log"][-1]["note"]
        a = settle(env, REFUND_BY + GRACE)
        assert a["settled_reason"] == "no confirmed outcome by refund_by"
    else:
        assert out["auction"]["settled_reason"] == "a confirmed court ruling suspended the auction"


def test_a_late_registration_ends_the_hold_at_the_long_stop_with_that_reason(env):
    """A13: registration confirmed so late that the long stop comes before the end of the objection period."""
    won(env)
    paid(env, "Εκκρεμεί", NONE)
    late = PAY + LONGSTOP - HOLD // 2
    a = paid(env, DATE, NONE, at=late)
    assert a["hold"]["hold_start"] == late + C and a["hold"]["ends"] == PAY + C + LONGSTOP
    assert settle(env, PAY + C + LONGSTOP + GRACE - 1)["state"] == "HELD"
    a = settle(env, PAY + C + LONGSTOP + GRACE)
    assert a["settled_reason"] == "won by B-102, balance paid in full; long stop reached with no confirmed ruling against the award"
    assert claim(env, env.creditor) == DEP


def test_terms_without_a_kaek_store_no_auction_day(env):
    """A16: hold-only v2 terms (no KAEK) read no rulings, so no auction day is stored; the digest covers the terms."""
    a = open_(env, kaek="", hold=HOLD, longstop=LONGSTOP)
    assert a["terms"]["auction_day"] == "" and a["terms"]["kaek"] == "" and a["terms"]["hold_seconds"] == HOLD
    b = open_(env, kaek=KAEK, hold=HOLD, longstop=LONGSTOP)
    assert b["terms"]["auction_day"] == DAY and a["digest"] != b["digest"]


# ------------------------------------------------------------------ F11 and F12


def test_try_it_annulments_sit_on_the_auctions_day(mod):
    sys.path.insert(0, str(ROOT / "tools"))
    import make_try2_pages as T
    pages = sorted((ROOT / "docs" / "rulings" / "try2").glob("annulled-????-??-??.html"))
    assert len(pages) >= 50
    for p in pages:
        day = p.stem.split("-", 1)[1]
        text = p.read_text()
        sat = re.search(r"ΣΥΝΕΔΡΙΑΣΕ δημόσια στο ακροατήριό του στη Βελμόρα, στις ([^,]+), για να δικάσει", text).group(1)
        assert mod._dates_in(mod._norm(sat)) == [day], p.name
        assert "στις 2 Δεκεμβρίου 2026," not in text
    for story in ("suspension", "conditional"):   # a suspension is judged before the auction: unchanged
        assert "στις 17 Νοεμβρίου 2026" in (ROOT / "docs" / "rulings" / "try2" / f"{story}-2027-01-15.html").read_text()
    assert "στις 15 Ιανουαρίου 2027, για να δικάσει" in json.dumps(T.ruling("annulled", "2027-01-15"), ensure_ascii=False)


def test_an_auction_code_typed_with_greek_look_alike_letters_gives_no_reading(mod):
    greek = "ΕΑ-24117"   # Greek capital Epsilon and Alpha
    assert greek != AID and mod._code(greek) is None
    pg = rpage(["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {greek}, της 23/11/2026."])
    assert read_(mod, ranswer(auction=greek, date="23/11/2026"), pg) == {"kind": "NO_READING", "reason": "R2_FORMAT"}
