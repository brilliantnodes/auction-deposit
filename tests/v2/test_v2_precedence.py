"""v2: what wins when the record, rulings and deadlines conflict. The order,
highest first (also at the top of contracts/auction_deposit_v2.py):

  1. money already paid out stays paid out (a settled auction reads nothing);
  2. deadlines first; a reading or ruling stamped at or after the deadline
     that applies does not count;
  3. a confirmed annulling ruling refunds everyone, the winner too, whatever
     the record says;
  4. a confirmed suspending ruling refunds everyone while the auction is
     open and the record has not shown it completed; once the record has
     shown it completed (it went ahead), and while HELD, it moves nothing;
  5. the record (v1.1's rules; while HELD: "Cancelled" refunds, "Suspended"
     and "No bidders" move nothing, an objection pending extends the hold);
  6. rulings that move nothing in the current state never block a later
     one; among rulings the first confirmed one that moves money decides.

Each test is one conflict. Every auction, ruling and party is FICTIONAL.
"""
from tests.v2.conftest import (  # noqa: F401  (env and mod are fixtures)
    ANNULMENT, C, CLOSE, CONDITIONAL, DEP, GRACE, HOLD, LONGSTOP, OBJ_REJECTED, PAID, PENDING, REFUND_BY, RHOST, SUSPENSION,
    T0, claim, env, grec, iso, mod, read, ready, reconciled, rread, rtwice, twice,
)
import pytest  # noqa: E402

DATE, NONE, PEND = "14/01/2027", "Δεν ασκήθηκε", "Ασκήθηκε - εκκρεμεί"
WON, PAY = CLOSE + 100, CLOSE + 3000
R2 = f"https://{RHOST}/rulings/r02.html"


def held(e, ob=NONE, **kw):
    ready(e, **kw)
    twice(e, grec(*PENDING), WON)
    a = twice(e, grec(*PAID, rg=DATE, ob=ob), PAY)["auction"]
    assert a["state"] == "HELD"


def everyone_back(e):
    assert all(claim(e, w) == DEP for w in (e.b1, e.b2, e.b3)) and claim(e, e.creditor) == 0
    reconciled(e)


# 3 over 5: an annulment beats "Paid in full" on the record

def test_annulment_beats_paid_in_full_on_the_record(env):
    held(env)
    read(env, grec(*PAID, rg=DATE, ob=NONE), PAY + 1500)                  # the record still says paid, no objection
    rread(env, *ANNULMENT, PAY + 1600)
    read(env, grec(*PAID, rg=DATE, ob=NONE), PAY + 1500 + C)              # a record confirmation in between changes nothing
    a = rread(env, *ANNULMENT, PAY + 1600 + C)["auction"]
    assert a["state"] == "SETTLED" and "annulled" in a["settled_reason"]
    everyone_back(env)


# 4: a suspension ruling after the award

def test_suspension_after_the_award_before_payment_moves_nothing(env):
    """Since the second audit (M-D): once the record has shown the auction
    completed, it went ahead, so a suspension (perhaps one the court later
    lifted) moves nothing; the winner pays and its deposit goes to the creditor."""
    ready(env, hold=0, longstop=0)
    twice(env, grec(*PENDING), WON)
    a = rtwice(env, *SUSPENSION, PAY - 2000)["auction"]
    assert a["state"] == "WON_PENDING" and a["log"][-1]["what"] == "IGNORED" and "went ahead" in a["log"][-1]["note"]
    assert claim(env, env.b2) == 0 and claim(env, env.b1) == DEP
    a = twice(env, grec(*PAID), PAY)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "won by B-102, balance paid in full" and claim(env, env.creditor) == DEP


def test_suspension_after_payment_moves_nothing(env):
    held(env)
    a = rtwice(env, *SUSPENSION, PAY + 1500)["auction"]
    assert a["state"] == "HELD" and a["log"][-1]["what"] == "IGNORED" and "the award stands" in a["log"][-1]["note"]
    assert claim(env, env.b2) == 0


def test_suspension_with_hold_zero_after_payment_is_too_late(env):
    # with hold 0 (v1.1 timing) the deposit is already the creditor's: rulings are refused
    ready(env, hold=0, longstop=0)
    twice(env, grec(*PENDING), WON)
    twice(env, grec(*PAID), PAY)
    with pytest.raises(Exception, match="SETTLED"):
        rread(env, *ANNULMENT, PAY + 2000)
    assert claim(env, env.creditor) == DEP


# 2: rulings and readings before deposits close; deadlines first

def test_ruling_dated_before_deposits_close_counts_only_when_read_after(env):
    ready(env)
    rread(env, *SUSPENSION, T0 + 500)                                     # read before close: ignored
    a = rread(env, *SUSPENSION, CLOSE + 50)["auction"]
    assert a["state"] == "OPEN"
    assert rread(env, *SUSPENSION, CLOSE + 50 + C)["auction"]["state"] == "SETTLED"


def test_long_stop_beats_a_late_annulment(env):
    held(env, ob=PEND)
    stop = PAY + C + LONGSTOP
    rread(env, *ANNULMENT, stop - 300)
    a = rread(env, *ANNULMENT, stop - 300 + C)["auction"]                 # stamped after the long stop, inside the grace
    assert a["state"] == "HELD" and a["log"][-1]["what"] == "IGNORED"
    env.vm.warp(iso(stop + GRACE))
    a = env.c.settle("1")
    assert a["state"] == "SETTLED" and "long stop" in a["settled_reason"] and claim(env, env.creditor) == DEP


def test_refund_deadline_beats_a_late_suspension(env):
    ready(env)
    rread(env, *SUSPENSION, REFUND_BY - 200)
    a = rread(env, *SUSPENSION, REFUND_BY - 200 + C)["auction"]
    assert a["state"] == "OPEN" and a["log"][-1]["what"] == "IGNORED"


def test_balance_deadline_beats_a_late_annulment(env):
    from tests.v2.conftest import BALANCE_S
    ready(env)
    twice(env, grec(*PENDING), WON)
    due = WON + C + BALANCE_S
    rread(env, *ANNULMENT, due - 100)
    a = rread(env, *ANNULMENT, due - 100 + C)["auction"]
    assert a["state"] == "WON_PENDING" and a["log"][-1]["what"] == "IGNORED"
    env.vm.warp(iso(due + GRACE))
    assert env.c.settle("1")["settled_reason"] == "no confirmed payment of the balance within balance_seconds of the win"
    assert claim(env, env.creditor) == DEP


# 1: a ruling after the record already settled the money

def test_ruling_after_the_record_confirmed_cancelled_is_refused(env):
    ready(env)
    twice(env, grec("Ματαιώθηκε"), CLOSE + 100)
    with pytest.raises(Exception, match="SETTLED"):
        rread(env, *SUSPENSION, CLOSE + 3000)
    everyone_back(env)


def test_ruling_while_the_record_shows_cancelled_once_decides(env):
    # "Cancelled" seen once is not confirmed; a confirmed ruling decides
    ready(env)
    read(env, grec("Ματαιώθηκε"), CLOSE + 100)
    rread(env, *SUSPENSION, CLOSE + 200)
    a = rread(env, *SUSPENSION, CLOSE + 200 + C)["auction"]
    assert a["settled_reason"] == "a confirmed court ruling suspended the auction"


# 6: two conflicting rulings

def test_objection_rejected_then_annulled_while_still_held(env):
    # e.g. two objections: one rejected, one granted. The deposit is still held: the annulment refunds.
    held(env, ob=PEND)
    a = rtwice(env, *OBJ_REJECTED, PAY + 1500)["auction"]
    assert a["state"] == "HELD" and a["hold"]["objection"] == "RULED"
    a = rtwice(env, *ANNULMENT, PAY + 3000, url=R2)["auction"]
    assert a["state"] == "SETTLED" and "annulled" in a["settled_reason"]
    everyone_back(env)


def test_annulled_then_rejected_the_first_decides(env):
    held(env, ob=PEND)
    rtwice(env, *ANNULMENT, PAY + 1500)
    with pytest.raises(Exception, match="SETTLED"):
        rread(env, *OBJ_REJECTED, PAY + 4000, url=R2)
    everyone_back(env)


def test_interleaved_conflicting_rulings_first_confirmed_decides(env):
    ready(env)
    rread(env, *CONDITIONAL, CLOSE + 100, url=R2)         # moves nothing when confirmed
    rread(env, *SUSPENSION, CLOSE + 200)
    a = rread(env, *CONDITIONAL, CLOSE + 100 + C, url=R2)["auction"]
    assert a["state"] == "OPEN" and a["log"][-1]["note"].startswith("nothing moves")
    a = rread(env, *SUSPENSION, CLOSE + 200 + C)["auction"]   # a ruling that moved nothing did not block this one
    assert a["state"] == "SETTLED"


# 5: the record decides what rulings leave open

def test_conditional_ruling_then_the_record_suspends(env):
    ready(env)
    rtwice(env, *CONDITIONAL, CLOSE + 100)
    a = twice(env, grec("Ανεστάλη"), CLOSE + 2000)["auction"]
    assert a["settled_reason"] == "the auction was confirmed SUSPENDED"
    everyone_back(env)


def test_conditional_ruling_then_the_auction_completes_and_pays(env):
    ready(env)
    rtwice(env, *CONDITIONAL, CLOSE + 100)
    twice(env, grec(*PENDING), CLOSE + 2000)
    twice(env, grec(*PAID, rg=DATE, ob=NONE), CLOSE + 4000)
    env.vm.warp(iso(CLOSE + 4000 + C + HOLD + GRACE))
    a = env.c.settle("1")
    assert a["state"] == "SETTLED" and claim(env, env.creditor) == DEP


def test_record_cancelled_beats_a_pending_objection(env):
    held(env, ob=PEND)
    a = twice(env, grec("Ακυρώθηκε"), PAY + 2000)["auction"]
    assert "during the objection hold" in a["settled_reason"]
    everyone_back(env)
