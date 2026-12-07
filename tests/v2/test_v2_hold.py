"""v2: the objection hold. With hold_seconds > 0, a confirmed "Paid in full"
holds the winner's deposit; the objection period runs hold_seconds from the
confirmed registration of the award summary (or from the confirmed payment);
an objection pending extends the hold until a confirmed ruling or the long
stop (longstop_seconds after the confirmed payment). Time is compressed.
Every auction, property and bidder is fictional.
"""
import json

import pytest

from tests.v2.conftest import (  # noqa: F401  (env and mod are fixtures)
    AID, ANNULMENT, C, CLOSE, DEP, GRACE, HOLD, KAEK, LONGSTOP, OBJ_REJECTED, PAID, PENDING, PROP, SUSPENSION, T0, claim,
    env, ganswer, gpage, grec, iso, mod, open_, read, ready, reconciled, rread, rtwice, twice,
)

DATE = "14/01/2027"
NONE = "Δεν ασκήθηκε"
PEND = "Ασκήθηκε - εκκρεμεί"
WON = CLOSE + 100            # winner confirmed at WON + C
PAY = CLOSE + 3000           # "Paid in full" confirmed at PAY + C


def settle(e, at):
    e.vm.warp(iso(at))
    e.vm.sender = e.anyone
    return e.c.settle("1")


def won(e, **kw):
    ready(e, **kw)
    a = twice(e, grec(*PENDING), WON)["auction"]
    assert a["state"] == "WON_PENDING" and claim(e, e.b1) == DEP and claim(e, e.b3) == DEP
    return a


def paid(e, rg=None, ob=None, at=PAY):
    return twice(e, grec(*PAID, rg=rg, ob=ob), at)["auction"]


# ------------------------------------------------------------- entering the hold


def test_paid_in_full_is_held_not_paid(env):
    won(env)
    a = paid(env, DATE, NONE)
    assert a["state"] == "HELD" and claim(env, env.creditor) == 0 and claim(env, env.b2) == 0
    assert a["money"]["held"] == str(DEP) and a["hold"]["paid_at"] == PAY + C and a["hold"]["hold_start"] == PAY + C
    assert a["hold"]["ends"] == PAY + C + HOLD and a["hold"]["long_stop"] == PAY + C + LONGSTOP
    reconciled(env)


def test_paid_seen_twice_without_a_pending_state_first(env):
    ready(env)
    a = paid(env, DATE, NONE, at=WON)
    assert a["state"] == "HELD" and a["winner"] == "B-102" and claim(env, env.b1) == DEP


def test_objection_period_runs_from_registration_and_ends_with_a_payout(env):
    won(env)
    paid(env, DATE, NONE)
    end = PAY + C + HOLD
    assert settle(env, end + GRACE - 1)["state"] == "HELD"
    a = settle(env, end + GRACE)
    assert a["state"] == "SETTLED" and a["settled_reason"] == "won by B-102, balance paid in full; objection period over with no objection pending"
    assert claim(env, env.creditor) == DEP and claim(env, env.b2) == 0
    reconciled(env)
    env.vm.sender = env.creditor
    assert env.c.withdraw(0)["amount"] == str(DEP)


def test_registration_confirmed_later_starts_the_period_then(env):
    won(env)
    a = paid(env, "Εκκρεμεί", NONE)
    assert a["state"] == "HELD" and a["hold"]["hold_start"] == 0 and a["hold"]["ends"] == PAY + C + LONGSTOP
    a = paid(env, DATE, NONE, at=PAY + 4000)
    assert a["hold"]["hold_start"] == PAY + 4000 + C and a["hold"]["ends"] == PAY + 4000 + C + HOLD


def test_no_registration_line_waits_for_the_long_stop(env):
    won(env)
    a = paid(env)  # the record prints no registration or objection line
    assert a["state"] == "HELD" and a["hold"]["hold_start"] == 0 and a["hold"]["objection"] == ""
    assert settle(env, PAY + C + HOLD + GRACE)["state"] == "HELD"
    a = settle(env, PAY + C + LONGSTOP + GRACE)
    assert a["state"] == "SETTLED" and a["settled_reason"].endswith("long stop reached with no confirmed ruling against the award")
    assert claim(env, env.creditor) == DEP


def test_hold_from_payment(env):
    won(env, hold_from="payment")
    a = paid(env)
    assert a["hold"]["hold_start"] == PAY + C and a["hold"]["ends"] == PAY + C + HOLD
    assert settle(env, PAY + C + HOLD + GRACE)["state"] == "SETTLED"


def test_long_stop_caps_a_late_registration(env):
    won(env)
    paid(env, "Εκκρεμεί", NONE)
    late = PAY + C + LONGSTOP - HOLD // 2 - C   # the period would end after the long stop
    a = paid(env, DATE, NONE, at=late)
    assert a["hold"]["hold_start"] == late + C and a["hold"]["ends"] == PAY + C + LONGSTOP


# ------------------------------------------------------------- an objection pending


def test_objection_pending_extends_the_hold_to_the_long_stop(env):
    won(env)
    a = paid(env, DATE, PEND)
    assert a["hold"]["objection"] == "PENDING" and a["hold"]["ends"] == PAY + C + LONGSTOP
    assert settle(env, PAY + C + HOLD + GRACE)["state"] == "HELD"
    a = settle(env, PAY + C + LONGSTOP + GRACE)
    assert a["state"] == "SETTLED" and "long stop" in a["settled_reason"] and claim(env, env.creditor) == DEP


def test_objection_filed_inside_the_period_extends_it(env):
    won(env)
    paid(env, DATE, NONE)
    a = paid(env, DATE, PEND, at=PAY + C + HOLD - 2 * C)    # second reading stamped HOLD - C after the start: inside
    assert a["state"] == "HELD" and a["hold"]["objection"] == "PENDING" and a["hold"]["ends"] == PAY + C + LONGSTOP


def test_objection_seen_after_the_period_does_not_count(env):
    won(env)
    paid(env, DATE, NONE)
    end = PAY + C + HOLD
    read(env, grec(*PAID, rg=DATE, ob=PEND), end - 100)
    a = read(env, grec(*PAID, rg=DATE, ob=PEND), end - 100 + C)["auction"]   # stamped after the end, before the grace
    assert a["hold"]["objection"] == "NONE" or a["hold"]["objection"] == ""
    assert a["log"][-1]["what"] == "IGNORED"
    assert settle(env, end + GRACE)["state"] == "SETTLED"


def test_annulment_during_the_hold_refunds_everyone(env):
    won(env)
    paid(env, DATE, PEND)
    a = rtwice(env, *ANNULMENT, PAY + 5000)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "a confirmed court ruling annulled the auction after winner B-102"
    assert all(claim(env, w) == DEP for w in (env.b1, env.b2, env.b3)) and claim(env, env.creditor) == 0
    reconciled(env)


def test_annulment_inside_the_plain_period_refunds_too(env):
    # no objection shown on the record yet: a confirmed annulment still wins while the deposit is held
    won(env)
    paid(env, DATE, NONE)
    a = rtwice(env, *ANNULMENT, PAY + C + 600)["auction"]
    assert a["state"] == "SETTLED" and claim(env, env.b2) == DEP


def test_objection_rejected_before_the_period_ends_resumes_it(env):
    won(env)
    paid(env, DATE, PEND)
    a = rtwice(env, *OBJ_REJECTED, PAY + C + 600)["auction"]
    assert a["state"] == "HELD" and a["hold"]["objection"] == "RULED" and a["hold"]["ends"] == PAY + C + HOLD
    assert settle(env, PAY + C + HOLD + GRACE)["settled_reason"].endswith("objection period over; a confirmed ruling rejected or dismissed the objection")


def test_objection_rejected_after_the_period_releases_at_once(env):
    won(env)
    paid(env, DATE, PEND)
    t = PAY + C + HOLD + 600
    a = rtwice(env, *OBJ_REJECTED, t)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"].endswith("the objection ended after the objection period")
    whats = [x["what"] for x in a["log"]]
    assert claim(env, env.creditor) == DEP and whats[-3:] == ["OBJECTION", "SETTLED", "CREDIT"]


def test_objection_dismissed_on_the_record(env):
    won(env)
    paid(env, DATE, PEND)
    a = paid(env, DATE, "Απορρίφθηκε", at=PAY + C + HOLD + 600)
    assert a["state"] == "SETTLED" and claim(env, env.creditor) == DEP


def test_objection_dismissed_before_the_period_ends(env):
    won(env)
    paid(env, DATE, PEND)
    a = paid(env, DATE, "Απορρίφθηκε", at=PAY + 2000)
    assert a["state"] == "HELD" and a["hold"]["objection"] == "DISMISSED" and a["hold"]["ends"] == PAY + C + HOLD


def test_a_new_objection_after_a_dismissal(env):
    won(env)
    paid(env, DATE, PEND)
    paid(env, DATE, "Απορρίφθηκε", at=PAY + 2000)
    a = paid(env, DATE, PEND, at=PAY + 4000)
    assert a["hold"]["objection"] == "PENDING" and a["hold"]["ends"] == PAY + C + LONGSTOP


def test_record_none_does_not_clear_a_pending_objection(env):
    won(env)
    paid(env, DATE, PEND)
    a = paid(env, DATE, NONE, at=PAY + 2000)
    assert a["hold"]["objection"] == "PENDING"


# ------------------------------------------------------------- the record while HELD


def test_cancelled_during_the_hold_refunds_everyone(env):
    won(env)
    paid(env, DATE, PEND)
    a = twice(env, grec("Ακυρώθηκε"), PAY + 4000)["auction"]
    assert a["state"] == "SETTLED" and "during the objection hold" in a["settled_reason"]
    assert all(claim(env, w) == DEP for w in (env.b1, env.b2, env.b3))


@pytest.mark.parametrize("r", [grec("Ανεστάλη"), grec("Άγονος"), grec(*PENDING), grec("Ολοκληρώθηκε", "B-101", "Εξοφλήθηκε", rg=DATE, ob=NONE),
                               grec("Ολοκληρώθηκε", "B-102", "Υπερήμερος υπερθεματιστής")],
                         ids=["suspended", "no bidders", "back to pending", "another winner", "defaulted"])
def test_record_states_that_move_nothing_while_held(env, r):
    won(env)
    paid(env, DATE, NONE)
    a = twice(env, r, PAY + 2000)["auction"]
    assert a["state"] == "HELD" and claim(env, env.creditor) == 0 and claim(env, env.b2) == 0
    assert a["log"][-1]["what"] == "IGNORED"


def test_scheduled_page_while_held_restarts_the_run(env):
    won(env)
    paid(env, DATE, NONE)
    read(env, grec("Ακυρώθηκε"), PAY + 2000)
    read(env, grec("Προγραμματισμένος"), PAY + 2100)
    a = read(env, grec("Ακυρώθηκε"), PAY + 2000 + C)["auction"]
    assert a["state"] == "HELD"


def test_reading_at_the_end_of_the_hold_to_the_second(env):
    won(env)
    paid(env, DATE, NONE)
    end = PAY + C + HOLD
    read(env, grec("Ακυρώθηκε"), end - 1 - C)
    a = read(env, grec("Ακυρώθηκε"), end - 1)["auction"]       # stamped one second before the end: counts
    assert a["state"] == "SETTLED" and claim(env, env.b2) == DEP


def test_reading_at_the_end_of_the_hold_does_not_count(env):
    won(env)
    paid(env, DATE, NONE)
    end = PAY + C + HOLD
    read(env, grec("Ακυρώθηκε"), end - C)
    a = read(env, grec("Ακυρώθηκε"), end)["auction"]
    assert a["state"] == "HELD" and a["log"][-1]["what"] == "IGNORED"


def test_read_record_after_the_hold_applies_the_payout(env):
    won(env)
    paid(env, DATE, NONE)
    r = read(env, grec("Ακυρώθηκε"), PAY + C + HOLD + GRACE)
    assert r["read"] is False and r["auction"]["state"] == "SETTLED" and claim(env, env.creditor) == DEP


# ------------------------------------------------------------- the record's registration and objection lines


def hold_reading(mod, pg, ans):
    t = {"auction_id": AID, "property_ref": PROP, "hold_seconds": HOLD}
    a = json.loads(ans)
    return mod._hold_fields(a, pg, mod._interpret(t, a, pg))


@pytest.mark.parametrize("rg,want", [
    (DATE, "REGISTERED"), ("14.01.2027", "REGISTERED"), ("2027-01-14", "REGISTERED"), ("Μεταγράφηκε", "REGISTERED"),
    ("ΜΕΤΑΓΡΑΦΗΚΕ", "REGISTERED"), ("Εκκρεμεί", "NOT_YET"), ("-", "NOT_YET"), ("32/01/2027", "UNCLEAR"), ("14/13/2027", "UNCLEAR"),
    ("14/01/27", "UNCLEAR"), ("Σύντομα", "UNCLEAR"), ("2027-1-14", "REGISTERED"),
])
def test_registration_values(mod, rg, want):
    r = hold_reading(mod, gpage(*PAID, rg, NONE), ganswer(*PAID, rg, NONE))
    assert r["registration"] == want and r["objection"] == "NONE"


@pytest.mark.parametrize("ob,want", [(NONE, "NONE"), ("Καμία ανακοπή", "NONE"), ("-", "NONE"), (PEND, "PENDING"), ("Εκκρεμεί", "PENDING"),
                                     ("ΚΑΤΑΤΕΘΗΚΕ", "PENDING"), ("Απορρίφθηκε", "DISMISSED"), ("Pending", "PENDING"), ("Withdrawn", "DISMISSED"),
                                     ("Υπό εξέταση", "UNCLEAR")])
def test_objection_values(mod, ob, want):
    assert hold_reading(mod, gpage(*PAID, DATE, ob), ganswer(*PAID, DATE, ob))["objection"] == want


def test_unclear_registration_confirms_nothing(env):
    won(env)
    a = paid(env, "Σύντομα", NONE)
    assert a["state"] == "WON_PENDING" and claim(env, env.creditor) == 0


def test_page_without_the_lines(mod):
    r = hold_reading(mod, gpage(*PAID), ganswer(*PAID))
    assert (r["registration"], r["objection"]) == ("NOT_YET", "NONE")


def test_copy_that_leaves_out_a_printed_line_is_no_reading(mod):
    assert hold_reading(mod, gpage(*PAID, DATE, PEND), ganswer(*PAID, DATE, None)) == {"kind": "NO_READING", "reason": "N2_AMBIGUOUS"}


def test_registration_label_must_be_known(mod):
    a = json.loads(ganswer(*PAID, DATE, NONE))
    a["registration"]["label"] = "Ημερομηνία"
    assert mod._hold_fields(a, gpage(*PAID, DATE, NONE), {"kind": "READ", "status": "COMPLETED", "winner": "B-102", "balance": "PAID_IN_FULL"}) == {
        "kind": "NO_READING", "reason": "N2_LABEL"}


def test_objection_value_must_be_anchored(mod):
    assert hold_reading(mod, gpage(*PAID, DATE, NONE), ganswer(*PAID, DATE, "Απορρίφθηκε"))["reason"] == "N2_NOT_ANCHORED"


def test_second_objection_line_is_ambiguous(mod):
    pg = gpage(*PAID, DATE, NONE, extra=f"Ανακοπή: {PEND}")
    assert hold_reading(mod, pg, ganswer(*PAID, DATE, NONE))["reason"] == "N2_AMBIGUOUS"


def test_qualified_objection_line_is_ambiguous(mod):
    pg = gpage(*PAID, DATE, NONE, extra="(υπό την αίρεση νέας ανακοπής)")
    assert hold_reading(mod, pg, ganswer(*PAID, DATE, NONE))["reason"] == "N2_AMBIGUOUS"


def test_not_completed_carries_empty_lines(mod):
    r = hold_reading(mod, gpage("Ακυρώθηκε"), ganswer("Ακυρώθηκε"))
    assert r == {"kind": "READ", "status": "CANCELLED", "winner": "", "balance": "", "registration": "", "objection": ""}


def test_english_record_lines(mod):
    t = {"auction_id": AID, "property_ref": PROP, "hold_seconds": HOLD}
    pg = gpage(*PAID).replace("Καταβολή πλειστηριάσματος: Εξοφλήθηκε", "Balance: Paid in full\nRegistration: Registered\nObjection: Pending")
    a = json.loads(ganswer(*PAID))
    a["balance"] = {"label": "Balance", "value": "Paid in full"}
    a["registration"] = {"label": "Registration", "value": "Registered"}
    a["objection"] = {"label": "Objection", "value": "Pending"}
    r = mod._hold_fields(a, pg, mod._interpret(t, a, pg))
    assert (r["balance"], r["registration"], r["objection"]) == ("PAID_IN_FULL", "REGISTERED", "PENDING")


def test_hold_prompt_asks_for_the_lines_and_v11_prompt_is_unchanged(mod):
    base = {"auction_id": AID, "property_ref": PROP}
    assert mod._record_prompt(base, "PAGE") == mod._prompt(base, "PAGE")
    p = mod._record_prompt({**base, "hold_seconds": HOLD}, "PAGE")
    assert '"registration": {"label": "...", "value": "..."}' in p and '"objection": {"label": "...", "value": "..."}}' in p
    assert p.count("without the label") == 5 and p.endswith('"objection": {"label": "...", "value": "..."}}')
    assert p.startswith(mod._prompt(base, "PAGE").split("\nRespond with JSON only:")[0])


def test_check_and_compare_the_lines(mod):
    a = {"kind": "READ", "status": "COMPLETED", "winner": "B-102", "balance": "PAID_IN_FULL", "registration": "REGISTERED", "objection": "NONE"}
    assert mod._check_outcome(a) == a
    assert not mod._same_outcome(a, {**a, "objection": "PENDING"}) and not mod._same_outcome(a, {**a, "registration": "NOT_YET"})
    v11 = {k: a[k] for k in ("kind", "status", "winner", "balance")}
    assert not mod._same_outcome(a, v11) and mod._check_outcome(v11) == v11
    for bad in ({**a, "registration": "SOON"}, {**a, "objection": "MAYBE"}, {**a, "registration": ""},
                {"kind": "READ", "status": "CANCELLED", "winner": "", "balance": "", "registration": "REGISTERED", "objection": "NONE"}):
        with pytest.raises(Exception):
            mod._check_outcome(bad)
    c = {"kind": "READ", "status": "CANCELLED", "winner": "", "balance": "", "registration": "", "objection": ""}
    assert mod._check_outcome(c) == c


def test_key_carries_the_lines_only_when_paid(mod):
    a = {"kind": "READ", "status": "COMPLETED", "winner": "B-102", "balance": "PAID_IN_FULL", "registration": "REGISTERED", "objection": "NONE"}
    assert mod._key(a) == ["COMPLETED", "B-102", "PAID_IN_FULL", "REGISTERED", "NONE"]
    assert mod._key({**a, "balance": "PENDING"}) == ["COMPLETED", "B-102", "PENDING"]
    assert mod._key({**a, "objection": "UNCLEAR"}) is None and mod._key({**a, "registration": "UNCLEAR"}) is None


# ------------------------------------------------------------- terms


@pytest.mark.parametrize("kw,msg", [
    (dict(kaek="0099918040/0/3"), "kaek must be"), (dict(kaek="009991804017/0/3/1"), "kaek must be"),
    (dict(share=0), "share_percent must be"), (dict(share=101), "share_percent must be"), (dict(kaek="", share=50), "needs a kaek"),
    (dict(hold=2 * C - 1), "hold_seconds must be"), (dict(hold=-1), "hold_seconds must be"), (dict(hold=10**9), "hold_seconds must be"),
    (dict(longstop=HOLD + 2 * C - 1), "longstop_seconds must be"), (dict(hold=0, longstop=LONGSTOP), "goes with hold_seconds"),
    (dict(hold_from="award"), "hold_from must be"), (dict(longstop=10**9), "longstop_seconds must be"),
])
def test_terms_refused(env, kw, msg):
    with pytest.raises(Exception, match=msg):
        open_(env, **kw)


def test_terms_accepted_edges(env):
    a = open_(env, kaek="0099 9180 4017/0/3", share=50, hold=2 * C, longstop=4 * C, hold_from="payment")
    assert a["terms"]["kaek"] == KAEK and a["terms"]["share_percent"] == 50 and a["terms"]["hold_seconds"] == 2 * C
    b = open_(env, kaek="", share=100, hold=2 * C, longstop=4 * C)   # a hold with no KAEK: no rulings, the record alone
    assert b["terms"]["kaek"] == "" and b["hold"]["objection"] == ""
    c = open_(env, hold=0, longstop=0)                                   # a KAEK with no hold: rulings, v1.1 payout timing
    assert c["terms"]["hold_seconds"] == 0 and c["terms"]["kaek"] == KAEK


def test_hold_auction_reads_with_the_hold_prompt(env):
    # the model is asked for the registration and objection lines only when the auction has a hold
    import re as _re
    from tests.v2.conftest import URL
    ready(env)
    pg, ans = grec(*PAID, rg=DATE, ob=NONE)
    env.vm.clear_mocks()
    env.vm.warp(iso(WON))
    env.vm.sender = env.anyone
    env.vm.mock_web(_re.escape(URL), {"status": 200, "body": pg})
    env.vm.mock_llm(r"(?s).*registration \(μεταγραφή\) of the award summary.*objection \(ανακοπή\).*", ans)
    r = env.c.read_record("1")["reading"]
    assert r["kind"] == "READ" and r["registration"] == "REGISTERED"
