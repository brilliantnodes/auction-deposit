"""v2: fixes after the independent audit of 7 Dec 2026 (READY AFTER FIXES).

H1  a ruling must identify THIS auction: its code, or with no code its date
    (the day deposits close, in Greek time); the auditor's old 2025
    suspension of the same flat moves nothing.
M1  a confirmed ruling that ended an objection is not undone by a stale
    record still showing it pending.
M2  rulings that move nothing never block a later one (precedence rule 6).
M6  the five auditor mutants that survived: a ruled objection re-opened, a
    KAEK flat suffix capped at 3 digits, a date with day 0, the waiting
    list's size (8), a larger-share ruling applied to a smaller-share auction.
L1  Greek folding covers polytonic letters and combining marks.
L9  the reason given when the objection period ends says how the objection ended.
Every auction, property, decision and party is FICTIONAL.
"""
import json
from datetime import datetime, timezone

import pytest

from tests.v2.conftest import (  # noqa: F401  (env and mod are fixtures)
    AID, C, CLOSE, CONDITIONAL, DEP, GRACE, HOLD, KAEK, LONGSTOP, OBJ_REJECTED, PAID, PENDING, RHOST, SUSPENSION, claim, env, ganswer, gpage,
    grec, iso, mod, ranswer, read, ready, reconciled, rpage, rread, rtwice, twice,
)
from tests.v2.test_v2_hold import DATE, PAY, PEND, paid, settle, won

DAY = "2026-11-23"  # CLOSE is 23 Nov 2026 10:00 UTC, 12:00 in Greece
TERMS = {"auction_id": AID, "kaek": KAEK, "share_percent": 100, "deposits_close": CLOSE}


def utc(*a):
    return int(datetime(*a, tzinfo=timezone.utc).timestamp())


def susp_no_code(when):
    """A suspension of this flat that prints no auction code; `when` is how it names the auction's date ('' for none)."""
    tail = f", που είχε οριστεί για την {when}" if when else ""
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK}{tail}."]
    return rpage(op), ranswer(auction="", date=when)


def annul_no_code(when):
    op = ["ΔΕΧΕΤΑΙ την ανακοπή.", f"ΑΚΥΡΩΝΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK}, που διενεργήθηκε στις {when}, και την κατακύρωση."]
    return rpage(op), ranswer("ΔΕΧΕΤΑΙ την ανακοπή.", kind="annulment", auction="", date=when)


def reject_obj_no_code(when):
    op = [f"ΑΠΟΡΡΙΠΤΕΙ την ανακοπή κατά του πλειστηριασμού του ακινήτου με ΚΑΕΚ {KAEK}, που διενεργήθηκε στις {when}."]
    return rpage(op), ranswer(op[0], outcome="rejects", kind="annulment", auction="", date=when)


# ------------------------------------------------------------- H1: which auction


def test_the_auditors_old_2025_suspension_moves_nothing(env):
    """Winner B-102 confirmed, balance pending; a 2025 suspension of the same flat
    («που είχε οριστεί για την 12-03-2025», no code) read twice: nothing moves,
    and the winner's deposit is still held."""
    ready(env)
    assert twice(env, grec(*PENDING), CLOSE + 100)["auction"]["state"] == "WON_PENDING"
    out = rtwice(env, *susp_no_code("12-03-2025"), CLOSE + 1000)
    a = out["auction"]
    assert out["ruling"]["date"] == "2025-03-12" and out["effect"] == "NONE"
    assert "another auction of this property" in out["why"] and "2025-03-12" in out["why"] and DAY in out["why"]
    assert a["state"] == "WON_PENDING" and a["money"]["held"] == str(DEP) and claim(env, env.b2) == 0
    assert a["log"][-1]["what"] == "RULING" and a["log"][-1]["note"].startswith("nothing moves")
    reconciled(env)


def test_a_ruling_naming_no_auction_at_all_moves_nothing(env):
    ready(env)
    out = rtwice(env, *susp_no_code(""), CLOSE + 100)
    assert out["effect"] == "NONE" and out["why"] == "the decision names neither this auction's code nor its date"
    assert out["auction"]["state"] == "OPEN" and out["auction"]["money"]["held"] == str(3 * DEP)


@pytest.mark.parametrize("when", ["23/11/2026", "23.11.2026", "23-11-2026", "2026-11-23", "23 Νοεμβρίου 2026", "23ης Νοεμβρίου 2026",
                                  "23η Νοεμβρίου 2026", "23 November 2026"])
def test_a_ruling_naming_this_auctions_date_moves_money(env, when):
    ready(env)
    out = rtwice(env, *susp_no_code(when), CLOSE + 100)
    assert out["ruling"]["date"] == DAY and out["effect"] == "SUSPENDS" and out["auction"]["state"] == "SETTLED"
    assert claim(env, env.b1) == claim(env, env.b2) == claim(env, env.b3) == DEP


@pytest.mark.parametrize("when", ["22/11/2026", "24 Νοεμβρίου 2026", "23/11/2025", "12-03-2025"])
def test_another_date_of_the_same_flat_moves_nothing(env, when):
    ready(env)
    out = rtwice(env, *susp_no_code(when), CLOSE + 100)
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN"


def test_an_annulment_of_an_earlier_auction_does_not_refund_a_held_winner(env):
    won(env)
    paid(env, DATE, PEND)
    a = rtwice(env, *annul_no_code("9 Οκτωβρίου 2026"), PAY + C + 600)["auction"]
    assert a["state"] == "HELD" and a["hold"]["objection"] == "PENDING"
    a = rtwice(env, *annul_no_code("23 Νοεμβρίου 2026"), PAY + C + 2000)["auction"]   # this auction's own date: annulled
    assert a["state"] == "SETTLED" and claim(env, env.b2) == DEP


def test_a_rejected_objection_about_another_auction_does_not_end_this_one(env):
    won(env)
    paid(env, DATE, PEND)
    a = rtwice(env, *reject_obj_no_code("9 Οκτωβρίου 2026"), PAY + C + 600)["auction"]
    assert a["hold"]["objection"] == "PENDING" and a["hold"]["ends"] == PAY + C + LONGSTOP
    a = rtwice(env, *reject_obj_no_code("23/11/2026"), PAY + C + 2000)["auction"]
    assert a["hold"]["objection"] == "RULED" and a["hold"]["ends"] == PAY + C + HOLD


def test_a_printed_auction_code_with_another_date_in_the_order_moves_nothing(mod):
    """Changed on purpose in v2.1 (third audit, 8 Dec 2026, F3): until then a printed code decided and the date was
    not read, so this order, which names this auction's code but a 2025 date, suspended the auction. Now the date
    the order prints is read too and must be this auction's day, or nothing moves."""
    pg = rpage(["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID}, που είχε οριστεί για την 12-03-2025."])
    r = mod._interpret_ruling(json.loads(ranswer(date="12-03-2025")), pg)
    assert r["auction"] == AID and r["date"] == "2025-03-12"
    assert mod._ruling_effect(TERMS, r) == ("NONE", "the order names this auction's code but another date (2025-03-12; this auction's is 2026-11-23)")
    r = mod._interpret_ruling(json.loads(ranswer(date="not a date at all")), pg)   # not printed in the order: not read
    assert r["kind"] == "READ" and r["date"] == "" and mod._ruling_effect(TERMS, r)[0] == "SUSPENDS"


@pytest.mark.parametrize("date,reason", [
    ("24/11/2026", "R2_NOT_ANCHORED"),                 # not on the page
    ("ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ " + KAEK + ", που είχε οριστεί για την 23/11/2026",
     "R2_NOT_ANCHORED"),                                # on the page with one date, but a sentence, not a date: too long
    ("ΑΝΑΣΤΕΛΛΕΙ", "R2_FORMAT"),                       # on the page, but no date in it
])
def test_the_date_is_checked_on_the_page(mod, date, reason):
    pg, _ = susp_no_code("23/11/2026")
    assert mod._interpret_ruling(json.loads(ranswer(auction="", date=date)), pg) == {"kind": "NO_READING", "reason": reason}


def test_two_dates_in_the_copied_text_are_refused(mod):
    pg = rpage(["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} της 23/11/2026 και της 24/11/2026."])
    a = ranswer(auction="", date="23/11/2026 και της 24/11/2026")
    assert mod._interpret_ruling(json.loads(a), pg) == {"kind": "NO_READING", "reason": "R2_FORMAT"}


@pytest.mark.parametrize("text,want", [
    ("18/12/2026", ["2026-12-18"]), ("18.12.2026", ["2026-12-18"]), ("18-12-2026", ["2026-12-18"]), ("2026-12-18", ["2026-12-18"]),
    ("1/5/2027", ["2027-05-01"]), ("18 δεκεμβριου 2026", ["2026-12-18"]), ("18ησ δεκεμβριου 2026", ["2026-12-18"]),
    ("την 18η δεκεμβριου 2026", ["2026-12-18"]), ("1ην μαιου 2027", ["2027-05-01"]), ("18 december 2026", ["2026-12-18"]),
    ("18th december 2026.", ["2026-12-18"]), ("(18/12/2026)", ["2026-12-18"]),
    ("31/02/2026", []), ("00/12/2026", []), ("18/13/2026", []), ("18/12/26", []), ("18 δεκ 2026", []), ("1183/2025", []),
    ("η 18η", []), ("", []),
])
def test_dates_in(mod, text, want):
    assert mod._dates_in(text) == want


@pytest.mark.parametrize("ts,day", [
    (utc(2026, 11, 23, 21, 59), "2026-11-23"), (utc(2026, 11, 23, 22, 0), "2026-11-24"),      # winter: UTC+2
    (utc(2026, 7, 1, 20, 59), "2026-07-01"), (utc(2026, 7, 1, 21, 0), "2026-07-02"),            # summer: UTC+3
    (utc(2026, 3, 28, 21, 59), "2026-03-28"), (utc(2026, 3, 29, 0, 59), "2026-03-29"),          # summer time starts 29 Mar 2026, 01:00 UTC
    (utc(2026, 3, 29, 20, 59), "2026-03-29"), (utc(2026, 3, 29, 21, 0), "2026-03-30"),
    (utc(2026, 10, 24, 21, 0), "2026-10-25"), (utc(2026, 10, 25, 0, 59), "2026-10-25"),         # and ends 25 Oct 2026, 01:00 UTC
    (utc(2026, 10, 25, 21, 59), "2026-10-25"), (utc(2026, 10, 25, 22, 0), "2026-10-26"),
    (utc(2026, 12, 31, 22, 0), "2027-01-01"),
])
def test_greek_day(mod, ts, day):
    assert mod._greek_day(ts) == day


def test_the_auction_day_is_the_day_deposits_close(mod):
    assert mod._auction_day(TERMS) == DAY


def test_rules_state_the_identification_rule(env):
    v2 = env.c.get_rules()["v2"]
    assert "auction date" in v2["ruling_agreement"] and "code" in v2["ruling_identification"]


# ------------------------------------------------------------- M1: a ruled objection stays ended


def test_a_stale_record_does_not_reopen_an_objection_a_ruling_ended(env):
    won(env)
    paid(env, DATE, PEND)
    a = rtwice(env, *OBJ_REJECTED, PAY + C + 600)["auction"]
    assert a["hold"]["objection"] == "RULED" and a["hold"]["ends"] == PAY + C + HOLD
    a = paid(env, DATE, PEND, at=PAY + 2000)            # the record still says «Ασκήθηκε - εκκρεμεί», seen twice
    assert a["hold"]["objection"] == "RULED" and a["hold"]["ends"] == PAY + C + HOLD
    assert any(x["what"] == "IGNORED" and "a confirmed ruling has ended it" in x["note"] for x in a["log"])
    a = settle(env, PAY + C + HOLD + GRACE)
    assert a["state"] == "SETTLED" and a["settled_reason"].endswith("a confirmed ruling rejected or dismissed the objection")
    assert claim(env, env.creditor) == DEP


def test_the_record_dismissing_the_objection_gives_its_own_reason(env):
    won(env)
    paid(env, DATE, PEND)
    paid(env, DATE, "Απορρίφθηκε", at=PAY + 2000)
    a = settle(env, PAY + C + HOLD + GRACE)
    assert a["settled_reason"] == "won by B-102, balance paid in full; objection period over; the record shows the objection dismissed"


# ------------------------------------------------------------- M2: rulings that move nothing never block


def urls(n, stem="x"):
    return [f"https://{RHOST}/rulings/{stem}{i}.html" for i in range(n)]


def test_eight_rulings_that_move_nothing_do_not_block_a_ninth_that_does(env):
    ready(env)
    for i, u in enumerate(urls(8)):
        rread(env, *CONDITIONAL, CLOSE + 100 + i, url=u)
    late = f"https://{RHOST}/rulings/real.html"
    a = rread(env, *SUSPENSION, CLOSE + 200, url=late)["auction"]
    assert late in a["rulings_waiting"] and len(a["rulings_waiting"]) == 8 and urls(1)[0] not in a["rulings_waiting"]  # the oldest gave way
    assert a["rulings_waiting"][late]["effect"] == "SUSPENDS"
    assert any(x["note"] == "a waiting ruling that would move nothing now gave way to a new one" for x in a["log"])
    a = rread(env, *SUSPENSION, CLOSE + 200 + C, url=late)["auction"]
    assert a["state"] == "SETTLED" and claim(env, env.b1) == DEP


def test_the_waiting_list_holds_exactly_eight_rulings_that_would_move_money(env):
    ready(env)
    for i, u in enumerate(urls(8)):
        rread(env, *SUSPENSION, CLOSE + 100 + i, url=u)
    a = rread(env, *SUSPENSION, CLOSE + 200, url=f"https://{RHOST}/rulings/ninth.html")["auction"]
    assert len(a["rulings_waiting"]) == 8 and f"https://{RHOST}/rulings/ninth.html" not in a["rulings_waiting"]
    assert a["log"][-1]["what"] == "IGNORED" and "8 rulings that would move money" in a["log"][-1]["note"]
    a = rread(env, *CONDITIONAL, CLOSE + 300, url=f"https://{RHOST}/rulings/tenth.html")["auction"]   # one that moves nothing: ignored too
    assert len(a["rulings_waiting"]) == 8 and a["log"][-1]["what"] == "IGNORED"


def test_a_ninth_ruling_that_moves_nothing_replaces_the_oldest_idle_one(env):
    ready(env)
    for i, u in enumerate(urls(4)):
        rread(env, *SUSPENSION, CLOSE + 100 + i, url=u)
    for i, u in enumerate(urls(4, "n")):
        rread(env, *CONDITIONAL, CLOSE + 200 + i, url=u)
    a = rread(env, *CONDITIONAL, CLOSE + 300, url=f"https://{RHOST}/rulings/new.html")["auction"]
    w = a["rulings_waiting"]
    assert len(w) == 8 and urls(1, "n")[0] not in w and all(u in w for u in urls(4))


# ------------------------------------------------------------- M6: the surviving mutants


@pytest.mark.parametrize("v,want", [("009991804017/1234/5678", "009991804017/1234/5678"), ("009991804017/0/1000", "009991804017/0/1000"),
                                    ("009991804017/12345/1", ""), ("009991804017/1/12345", "")])
def test_kaek_flat_suffix_parts_have_one_to_four_digits(mod, v, want):
    assert mod._kaek(v) == want


@pytest.mark.parametrize("v,want", [("00/12/2026", False), ("0.12.2026", False), ("2026-12-00", False), ("01/12/2026", True), ("31/12/2026", True),
                                    ("32/12/2026", False), ("01/00/2026", False)])
def test_registration_date_day_and_month_bounds(mod, v, want):
    assert mod._is_date(v) is want


def test_a_registration_line_with_day_zero_is_not_registered(mod):
    from tests.v2.test_v2_hold import hold_reading
    r = hold_reading(mod, gpage(*PAID, "00/12/2026", "Δεν ασκήθηκε"), ganswer(*PAID, "00/12/2026", "Δεν ασκήθηκε"))
    assert r["kind"] == "READ" and r["registration"] == "UNCLEAR"


@pytest.mark.parametrize("auction_share,ruling_share,effect", [(50, 60, "NONE"), (50, 40, "NONE"), (50, 50, "SUSPENDS"), (60, 50, "NONE"),
                                                               (50, 100, "SUSPENDS")])
def test_a_share_ruling_applies_only_to_the_same_share(mod, auction_share, ruling_share, effect):
    r = {"kind": "READ", "outcome": "GRANTS", "type": "SUSPENSION", "conditional": False, "scope": "WHOLE" if ruling_share == 100 else "SHARE",
         "share": ruling_share, "kaek": KAEK, "auction": AID, "date": ""}
    assert mod._ruling_effect({**TERMS, "share_percent": auction_share}, r)[0] == effect


# ------------------------------------------------------------- L1: Greek folding


@pytest.mark.parametrize("raw,folded", [
    ("ἀνεστάλη", "ανεσταλη"), ("Ἀνεστάλη".lower(), "ανεσταλη"), ("ανεστάλη", "ανεσταλη"),        # polytonic, oxia
    ("ὁλοκληρώθηκε", "ολοκληρωθηκε"), ("ᾠδή", "ωδη"), ("ῥήτρα", "ρητρα"),                                # breathings, iota subscript
    ("ανεστάλη", "ανεσταλη"), ("ΐ", "ι"), ("ΐ", "ι"),                                         # combining marks
    ("ε΄", "ε"), ("ε᾿", "ε"),                                                                     # spacing marks
    ("café", "cafe"), ("café", "café"),                                                               # Latin: combining dropped, precomposed kept
    ("τέλος;", "τελοσ;"), ("τέλος;", "τελοσ;"),
])
def test_fold(mod, raw, folded):
    assert mod._fold(raw) == folded


def test_a_polytonic_status_reads(mod):
    from tests.v2.test_v2_greek import T as GT  # the Greek record terms
    pg = gpage("Ἀνεστάλη")
    r = mod._interpret(GT, json.loads(ganswer("Ἀνεστάλη")), pg)
    assert r == {"kind": "READ", "status": "SUSPENDED", "winner": "", "balance": ""}


def test_a_latin_lookalike_inside_a_greek_word_reads_unclear(mod):
    from tests.v2.test_v2_greek import T as GT
    word = "Ανεσταλη".replace("Α", "A", 1)  # a Latin capital A
    r = mod._interpret(GT, json.loads(ganswer(word)), gpage(word))
    assert r["kind"] == "READ" and r["status"] == "UNCLEAR"


def test_a_waiting_ruling_can_change_its_reading_when_the_list_is_full_of_money_rulings(env):
    from tests.v2.conftest import ANNULMENT
    ready(env)
    us = urls(8)
    for i, u in enumerate(us):
        rread(env, *SUSPENSION, CLOSE + 100 + i, url=u)
    rread(env, *ANNULMENT, CLOSE + 200, url=us[0])                       # same address, a new reading: its run restarts, even with the list full
    a = rread(env, *ANNULMENT, CLOSE + 200 + C, url=us[0])["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "a confirmed court ruling annulled the auction"


def test_a_changed_auction_date_restarts_the_run(env):
    """Seen twice means the same reading twice: one look naming another date and
    one naming this auction's date confirm nothing."""
    ready(env)
    rread(env, *susp_no_code("22/11/2026"), CLOSE + 100)
    pg, _ = susp_no_code("22/11/2026")
    a = rread(env, pg.replace("22/11/2026", "23/11/2026"), ranswer(auction="", date="23/11/2026"), CLOSE + 100 + C)["auction"]
    assert a["state"] == "OPEN" and a["rulings_waiting"][f"https://{RHOST}/rulings/r01.html"]["key"][-1] == "2026-11-23"
