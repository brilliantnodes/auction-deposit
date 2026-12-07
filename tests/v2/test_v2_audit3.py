"""v2: fixes after the second independent audit of 7 Dec 2026 (READY AFTER FIXES).

M-B  the auction's own day (auction_day, a term): Greek e-auctions close
     participation at 15:00 two working days before the auction day
     (art. 959 §5 ΚΠολΔ), so a ruling naming the auction by its date is
     matched against auction_day, not against the day deposits close.
M-C  precedence rule 6 decided against the current state: a waiting
     suspension gives way once the auction went ahead or while HELD, an
     objection ruling while no objection is pending; ruling addresses in
     their plain form only, and aliases of one page share one slot.
M-D  a suspension (perhaps one the court lifted) moves nothing once the
     record has shown the auction completed.
M-E  the date must stand in the operative part as a whole token.
L-G  tests for the auditor's three surviving extra mutants (month length,
     objection rulings giving way, the date anchored on the whole page).
L-I  the date forms that are read, and some that are not.
Every auction, property, decision and party is FICTIONAL.
"""
import json

import pytest

from tests.v2.conftest import (  # noqa: F401  (env and mod are fixtures)
    AID, ANNULMENT, C, CLOSE, CONDITIONAL, DEP, GRACE, HOLD, KAEK, LONGSTOP, OBJ_REJECTED, PAID, PENDING, RHOST, SUSPENSION, claim, env,
    grec, iso, mod, open_, ranswer, read, ready, reconciled, rpage, rread, rtwice, twice,
)
from tests.v2.test_v2_hold import DATE, NONE, PAY, PEND, paid, settle, won

DAY = "2026-11-23"   # CLOSE is 23 Nov 2026 10:00 UTC, 12:00 in Greece
LATER = "2026-11-25"  # two working days later (Mon 23 Nov -> Wed 25 Nov 2026)


def susp_dated(when, recitals=""):
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK}, που έχει οριστεί για την {when}."]
    return rpage(op, recitals), ranswer(auction="", date=when)


def ruling_url(path):
    return f"https://{RHOST}/{path}"


# ------------------------------------------------------------------ M-B: the auction's own day


def test_auction_day_defaults_to_the_day_deposits_close_and_is_stored(env):
    a = open_(env)
    assert a["terms"]["auction_day"] == DAY


def test_auction_day_is_stored_as_given(env):
    a = open_(env, auction_day=LATER)
    assert a["terms"]["auction_day"] == LATER


def test_v11_terms_get_no_auction_day(env):
    a = open_(env, kaek="", hold=0, longstop=0)
    assert "auction_day" not in a["terms"] and "kaek" not in a["terms"]


@pytest.mark.parametrize("day,kaek,err", [
    ("25/11/2026", KAEK, "auction_day must be a date written YYYY-MM-DD"),
    ("2026-11-31", KAEK, "auction_day must be a date written YYYY-MM-DD"),
    ("2026-11-22", KAEK, "on or after the day deposits close"),
    ("2026-12-25", KAEK, "at most 31 days later"),
    (LATER, "", "auction_day needs a kaek"),
])
def test_auction_day_is_checked(env, day, kaek, err):
    with pytest.raises(Exception, match=err):
        open_(env, auction_day=day, kaek=kaek)


def test_auction_day_alone_makes_v2_terms_and_needs_a_kaek(env):
    with pytest.raises(Exception, match="auction_day needs a kaek"):
        open_(env, auction_day=LATER, kaek="", hold=0, longstop=0)


def test_auction_day_spaces_are_trimmed(env):
    assert open_(env, auction_day=f" {LATER} ")["terms"]["auction_day"] == LATER


def test_auction_day_may_be_31_days_after_the_close(env):
    assert open_(env, auction_day="2026-12-24")["terms"]["auction_day"] == "2026-12-24"


def test_a_decision_naming_the_auction_day_moves_money_and_the_close_day_does_not(env):
    """Deposits close on Mon 23 Nov; the auction is held on Wed 25 Nov. A decision
    naming 23/11/2026 (the deposit close) is about another day; one naming
    «25 Νοεμβρίου 2026» is about this auction."""
    ready(env, auction_day=LATER)
    out = rtwice(env, *susp_dated("23/11/2026"), CLOSE + 100, url=ruling_url("rulings/close-day.html"))
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN"
    assert "2026-11-23" in out["why"] and LATER in out["why"]
    out = rtwice(env, *susp_dated("25 Νοεμβρίου 2026"), CLOSE + 2000, url=ruling_url("rulings/auction-day.html"))
    assert out["ruling"]["date"] == LATER and out["effect"] == "SUSPENDS" and out["auction"]["state"] == "SETTLED"
    assert claim(env, env.b1) == claim(env, env.b2) == claim(env, env.b3) == DEP
    reconciled(env)


def test_auction_day_is_used_by_the_effect(mod):
    r = {"kind": "READ", "outcome": "GRANTS", "type": "SUSPENSION", "conditional": False, "scope": "WHOLE", "share": 100, "kaek": KAEK,
         "auction": "", "date": LATER}
    t = {"auction_id": AID, "kaek": KAEK, "share_percent": 100, "deposits_close": CLOSE}
    assert mod._ruling_effect(t, r)[0] == "NONE"
    assert mod._ruling_effect({**t, "auction_day": LATER}, r)[0] == "SUSPENDS"
    assert mod._auction_day(t) == DAY and mod._auction_day({**t, "auction_day": LATER}) == LATER


def test_rules_name_the_auction_day(env):
    v2 = env.c.get_rules()["v2"]
    assert "auction_day" in v2["ruling_identification"] and "operative part" in v2["ruling_identification"]


@pytest.mark.parametrize("d,ok", [("2026-11-25", True), ("2028-02-29", True), ("2027-02-29", False), ("2026-1-25", False), ("26-11-25", False),
                                  ("2026/11/25", False), ("2026-11-25 ", False), ("", False), (20261125, False)])
def test_is_ymd(mod, d, ok):
    assert mod._is_ymd(d) is ok


# ------------------------------------------------------------------ M-C: rule 6 against the current state


def test_the_auditors_eight_held_suspensions_no_longer_block_an_annulment(env):
    """The auditor's reproduction: winner, paid, objection pending (HELD); eight
    suspension decisions of this auction read once each at eight addresses;
    then a genuine annulment read twice. While HELD a suspension moves nothing,
    so each gives way: the annulment refunds everyone, the winner too."""
    won(env)
    a = paid(env, DATE, PEND)
    assert a["state"] == "HELD" and a["hold"]["objection"] == "PENDING"
    t = PAY + C + 300
    for i in range(8):
        rread(env, *SUSPENSION, t + i, url=ruling_url(f"rulings/s{i}.html"))
    a = env.c.get_auction("1")
    assert len(a["rulings_waiting"]) == 8 and not any(x["moves_money_now"] for x in a["rulings_waiting"].values())
    real = ruling_url("rulings/annulment.html")
    a = rread(env, *ANNULMENT, t + 100, url=real)["auction"]
    assert real in a["rulings_waiting"] and a["rulings_waiting"][real]["moves_money_now"] is True
    assert a["log"][-1]["note"] == "a waiting ruling that would move nothing now gave way to a new one"
    a = rread(env, *ANNULMENT, t + 100 + C, url=real)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "a confirmed court ruling annulled the auction after winner B-102"
    assert claim(env, env.b2) == DEP and claim(env, env.creditor) == 0
    reconciled(env)


def test_suspensions_waiting_after_the_auction_went_ahead_give_way(env):
    won(env)   # WON_PENDING: the record showed the auction completed
    for i in range(8):
        rread(env, *SUSPENSION, PAY - 2000 + i, url=ruling_url(f"rulings/s{i}.html"))
    real = ruling_url("rulings/annulment.html")
    rread(env, *ANNULMENT, PAY - 1500, url=real)
    a = rread(env, *ANNULMENT, PAY - 1500 + C, url=real)["auction"]
    assert a["state"] == "SETTLED" and "annulled" in a["settled_reason"]


def test_objection_rulings_give_way_while_no_objection_is_pending(env):
    won(env)
    paid(env, DATE, NONE)
    t = PAY + C + 300
    for i in range(8):
        rread(env, *OBJ_REJECTED, t + i, url=ruling_url(f"rulings/o{i}.html"))
    real = ruling_url("rulings/annulment.html")
    rread(env, *ANNULMENT, t + 100, url=real)
    a = rread(env, *ANNULMENT, t + 100 + C, url=real)["auction"]
    assert a["state"] == "SETTLED" and "annulled" in a["settled_reason"]


def test_objection_rulings_keep_their_slot_while_the_objection_is_pending(env):
    """While an objection is pending, a ruling that ends it would move money (the
    hold would end), so it keeps its slot; once one is confirmed, the others
    move nothing and give way."""
    won(env)
    paid(env, DATE, PEND)
    t = PAY + C + 300
    us = [ruling_url(f"rulings/o{i}.html") for i in range(8)]
    for i, u in enumerate(us):
        rread(env, *OBJ_REJECTED, t + i, url=u)
    real = ruling_url("rulings/annulment.html")
    a = rread(env, *ANNULMENT, t + 100, url=real)["auction"]
    assert real not in a["rulings_waiting"] and a["log"][-1]["what"] == "IGNORED" and "8 rulings that would move money" in a["log"][-1]["note"]
    a = rread(env, *OBJ_REJECTED, t + C, url=us[0])["auction"]          # a defender confirms one: the objection ends
    assert a["hold"]["objection"] == "RULED"
    rread(env, *ANNULMENT, t + C + 100, url=real)                        # now the others move nothing and give way
    a = rread(env, *ANNULMENT, t + 2 * C + 100, url=real)["auction"]
    assert a["state"] == "SETTLED" and "annulled" in a["settled_reason"]


def test_suspensions_waiting_while_open_keep_their_slot(env):
    ready(env)
    for i in range(8):
        rread(env, *SUSPENSION, CLOSE + 100 + i, url=ruling_url(f"rulings/s{i}.html"))
    a = rread(env, *ANNULMENT, CLOSE + 200, url=ruling_url("rulings/annulment.html"))["auction"]
    assert len(a["rulings_waiting"]) == 8 and a["log"][-1]["what"] == "IGNORED"
    assert all(x["moves_money_now"] for x in a["rulings_waiting"].values())


@pytest.mark.parametrize("path,err", [
    ("rulings/x/../r01.html", "must not contain empty, . or .. path segments"),
    ("rulings/./r01.html", "must not contain empty, . or .. path segments"),
    ("rulings//r01.html", "must not contain empty, . or .. path segments"),
    ("rulings/r01.html/", "no trailing /"),
    ("rulings/", "no trailing /"),
    ("rulings/%72%30%31.html", "no %-escapes"),
    ("rulings/r01.html;x", "no %-escapes"),
])
def test_ruling_url_aliases_are_refused(env, path, err):
    ready(env)
    with pytest.raises(Exception, match=err):
        rread(env, *SUSPENSION, CLOSE + 100, url=ruling_url(path))


def test_an_upper_case_host_is_refused(env):
    ready(env)
    with pytest.raises(Exception, match="host must be written in lower case"):
        rread(env, *SUSPENSION, CLOSE + 100, url="https://RULINGS.example.org/rulings/r01.html")


def test_the_same_page_without_html_is_the_same_address(env):
    """r01.html then r01: one address, so the second reading confirms the first."""
    ready(env)
    a = rread(env, *SUSPENSION, CLOSE + 100, url=ruling_url("rulings/r01.html"))["auction"]
    assert list(a["rulings_waiting"]) == [ruling_url("rulings/r01.html")]
    a = rread(env, *SUSPENSION, CLOSE + 100 + C, url=ruling_url("rulings/r01"))["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "a confirmed court ruling suspended the auction"


def test_aliases_of_one_page_hold_one_slot(env):
    ready(env)
    for i, path in enumerate(("rulings/r01.html", "rulings/r01.htm", "rulings/r01", "rulings/x/index.html", "rulings/x/index", "rulings/x")):
        a = rread(env, *CONDITIONAL, CLOSE + 100 + i, url=ruling_url(path))["auction"]
    assert len(a["rulings_waiting"]) == 2


@pytest.mark.parametrize("url,slot", [
    ("https://h.example.org/rulings/r01.html", "https://h.example.org/rulings/r01"),
    ("https://h.example.org/rulings/r01.htm", "https://h.example.org/rulings/r01"),
    ("https://h.example.org/rulings/r01", "https://h.example.org/rulings/r01"),
    ("https://h.example.org/rulings/index.html", "https://h.example.org/rulings"),
    ("https://h.example.org/rulings/index", "https://h.example.org/rulings"),
    ("https://h.example.org/rulings/r01.pdf", "https://h.example.org/rulings/r01.pdf"),
    ("https://h.example.org/rulings/myindex.html", "https://h.example.org/rulings/myindex"),
])
def test_ruling_slot(mod, url, slot):
    assert mod._ruling_slot(url) == slot


# ------------------------------------------------------------------ M-D: a suspension once the auction went ahead


def lifted_story(env, at):
    """h23 / r25 style: the court lifts its earlier suspension («ΑΙΡΕΙ την αναστολή»);
    the lifting decision is read as another kind of decision and moves nothing."""
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΙΡΕΙ την αναστολή του πλειστηριασμού του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID}, που είχε διαταχθεί με την υπ' αριθ. 512/2026 απόφαση."]
    out = rtwice(env, rpage(op), ranswer(kind="other"), at, url=ruling_url("rulings/lift.html"))
    assert out["effect"] == "NONE" and out["why"] == "another kind of decision"
    return out


def test_a_lifted_suspension_does_not_refund_a_confirmed_winner(env):
    ready(env, hold=0, longstop=0)
    lifted_story(env, CLOSE + 50)
    twice(env, grec(*PENDING), CLOSE + 50 + 2 * C)                       # the auction went ahead: winner confirmed
    out = rtwice(env, *SUSPENSION, CLOSE + 50 + 4 * C, url=ruling_url("rulings/old-suspension.html"))
    a = out["auction"]
    assert out["effect"] == "SUSPENDS" and a["state"] == "WON_PENDING"
    assert a["log"][-1] == {"at": CLOSE + 50 + 5 * C, "what": "IGNORED",
                            "note": "a suspension after the record showed the auction completed: it went ahead, so the suspension moves nothing"}
    assert claim(env, env.b2) == 0
    a = twice(env, grec(*PAID), CLOSE + 50 + 6 * C)["auction"]
    assert a["state"] == "SETTLED" and claim(env, env.creditor) == DEP and claim(env, env.b2) == 0
    reconciled(env)


def test_one_agreed_completed_reading_is_enough(env):
    """The record shows the auction completed once (not yet confirmed); a
    suspension read twice afterwards moves nothing."""
    ready(env)
    a = read(env, grec(*PENDING), CLOSE + 100)["auction"]
    assert a["state"] == "OPEN" and a["went_ahead"] == CLOSE + 100
    a = rtwice(env, *SUSPENSION, CLOSE + 200)["auction"]
    assert a["state"] == "OPEN" and a["log"][-1]["what"] == "IGNORED" and claim(env, env.b1) == 0
    a = read(env, grec(*PENDING), CLOSE + 300 + C)["auction"]
    assert a["state"] == "WON_PENDING" and a["winner"] == "B-102"


def test_a_completed_reading_between_the_two_suspension_readings(env):
    ready(env)
    rread(env, *SUSPENSION, CLOSE + 100)
    read(env, grec(*PENDING), CLOSE + 200)
    a = rread(env, *SUSPENSION, CLOSE + 100 + C)["auction"]
    assert a["state"] == "OPEN" and a["log"][-1]["what"] == "IGNORED" and "went ahead" in a["log"][-1]["note"]


def test_a_suspension_before_the_record_shows_completed_still_refunds(env):
    ready(env)
    read(env, grec(), CLOSE + 50)                                          # «Προγραμματισμένος»
    a = rtwice(env, *SUSPENSION, CLOSE + 100)["auction"]
    assert a["state"] == "SETTLED" and a["went_ahead"] == 0 and claim(env, env.b1) == DEP


def test_a_suspended_record_reading_does_not_count_as_went_ahead(env):
    ready(env)
    a = read(env, grec("Ανεστάλη"), CLOSE + 50)["auction"]
    assert a["went_ahead"] == 0
    a = rtwice(env, *SUSPENSION, CLOSE + 100)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "a confirmed court ruling suspended the auction"


def test_annulments_waiting_keep_their_slot(env):
    ready(env)
    for i in range(8):
        rread(env, *ANNULMENT, CLOSE + 100 + i, url=ruling_url(f"rulings/a{i}.html"))
    a = rread(env, *CONDITIONAL, CLOSE + 200, url=ruling_url("rulings/other.html"))["auction"]
    assert len(a["rulings_waiting"]) == 8 and a["log"][-1]["what"] == "IGNORED"


def test_a_completed_reading_before_deposits_close_does_not_count(env):
    ready(env)
    a = read(env, grec(*PENDING), CLOSE - 100)["auction"]
    assert a["went_ahead"] == 0
    a = rtwice(env, *SUSPENSION, CLOSE + 100)["auction"]
    assert a["state"] == "SETTLED"


def test_an_unclear_record_does_not_count_as_went_ahead(env):
    ready(env)
    a = read(env, grec("Κάτι άλλο"), CLOSE + 50)["auction"]
    assert a["went_ahead"] == 0


def test_an_annulment_still_refunds_after_the_auction_went_ahead(env):
    won(env)
    a = rtwice(env, *ANNULMENT, PAY - 2000)["auction"]
    assert a["state"] == "SETTLED" and claim(env, env.b2) == DEP


def test_the_record_suspending_after_the_win_still_refunds_everyone(env):
    """v1.1's record rule is unchanged: the record itself confirming «Ανεστάλη»
    after the win refunds everyone, the winner too."""
    won(env)
    a = twice(env, grec("Ανεστάλη"), PAY - 2000)["auction"]
    assert a["state"] == "SETTLED" and claim(env, env.b2) == DEP


# ------------------------------------------------------------------ M-E: the date in the operative part, whole token


def test_a_date_given_only_in_the_reasons_is_not_read(mod):
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK}."]
    pg = rpage(op, "Ο πλειστηριασμός έχει οριστεί για την 23/11/2026.")
    assert mod._interpret_ruling(json.loads(ranswer(auction="", date="23/11/2026")), pg) == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"}
    r = mod._interpret_ruling(json.loads(ranswer(auction="", date="")), pg)
    assert r["kind"] == "READ" and r["date"] == ""


def test_a_publication_date_in_the_header_is_not_the_auction_date(mod):
    pg, _ = susp_dated("12-03-2025")
    pg = pg.replace("Αριθμός απόφασης 401/2026", "Αριθμός απόφασης 401/2026, δημοσιεύθηκε 23/11/2026")
    assert mod._interpret_ruling(json.loads(ranswer(auction="", date="23/11/2026")), pg) == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"}


@pytest.mark.parametrize("printed,copied", [("18/12/2026", "8/12/2026"), ("28 Δεκεμβρίου 2026", "8 Δεκεμβρίου 2026"),
                                            ("23/11/20261", "23/11/2026"), ("123/11/2026", "23/11/2026"), ("23.11.2026.5", "23.11.2026")])
def test_a_date_inside_a_longer_one_is_refused(mod, printed, copied):
    pg, _ = susp_dated(printed)
    assert mod._interpret_ruling(json.loads(ranswer(auction="", date=copied)), pg) == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"}


@pytest.mark.parametrize("when", ["23/11/2026", "23 Νοεμβρίου 2026", "(23/11/2026)"])
def test_a_whole_date_in_the_operative_part_is_read(mod, when):
    pg, ans = susp_dated(when)
    r = mod._interpret_ruling(json.loads(ranswer(auction="", date=when.strip("()"))), pg)
    assert r["kind"] == "READ" and r["date"] == DAY


def test_a_date_at_the_end_of_the_operative_sentence_is_read(mod):
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} της 23/11/2026."]
    r = mod._interpret_ruling(json.loads(ranswer(auction="", date="23/11/2026")), rpage(op))
    assert r["kind"] == "READ" and r["date"] == DAY


def test_a_date_only_in_the_reasons_moves_nothing_on_chain(env):
    ready(env)
    op = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK}."]
    pg = rpage(op, "Ο πλειστηριασμός έχει οριστεί για την 23/11/2026.")
    out = rtwice(env, pg, ranswer(auction="", date="23/11/2026"), CLOSE + 100)
    assert out["ruling"] == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"} and out["auction"]["state"] == "OPEN"
    out = rtwice(env, pg, ranswer(auction="", date=""), CLOSE + 2000)
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN"


# ------------------------------------------------------------------ L-G (a) and L-I: the date forms


@pytest.mark.parametrize("text", ["18/012/2026", "018/12/2026", "18.012.2026", "2026-012-18", "18/12/02026"])
def test_overlong_day_month_or_year_is_not_a_date(mod, text):
    assert mod._dates_in(text) == []


@pytest.mark.parametrize("text", ["23-11-26", "23 Νοε 2026", "23 Νοεμβρίου του 2026", "23 Νοέμβριος 2026", "23 / 11 / 2026",
                                  "εικοστή τρίτη Νοεμβρίου 2026", "Nov 23, 2026", "November 23, 2026"])
def test_date_forms_that_are_not_read(mod, text):
    """Listed in the README's Limits: a decision that names its auction only in
    one of these forms gives no date, so it moves nothing (it fails safe)."""
    folded = mod._norm(text)
    assert mod._dates_in(folded) == []


@pytest.mark.parametrize("text,want", [("23/11/2026", "2026-11-23"), ("23.11.2026", "2026-11-23"), ("23-11-2026", "2026-11-23"),
                                       ("2026-11-23", "2026-11-23"), ("23 Νοεμβρίου 2026", "2026-11-23"), ("23ης Νοεμβρίου 2026", "2026-11-23"),
                                       ("23 November 2026", "2026-11-23"), ("23rd November 2026", "2026-11-23")])
def test_date_forms_that_are_read(mod, text, want):
    assert mod._dates_in(mod._norm(text)) == [want]
