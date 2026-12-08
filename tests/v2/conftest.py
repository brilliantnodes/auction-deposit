"""Shared fixtures for the AuctionDeposit v2 tests (GenVM v0.2, direct mode).

The warp fix and to_hex come from the v1.1 test helpers. AD2_CONTRACT points
the tests at another build (the mutation check sets it to each mutant).
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

import pytest

from tests.direct.conftest import to_hex  # noqa: F401  (also applies the warp fix)

CONTRACT = os.environ.get("AD2_CONTRACT", "contracts/auction_deposit_v2.py")
HOST = "auctions.example.org"
RHOST = "rulings.example.org"
URL = f"https://{HOST}/auction/EA-24117"
RURL = f"https://{RHOST}/rulings/r01.html"
RECORD_PROMPT = r"(?s).*official record page.*"
RULING_PROMPT = r"(?s).*court decision.*"
G = 10**18
C = 600
GRACE = 1800
DEP = 3 * G // 10
T0 = int(datetime(2026, 11, 23, 9, 0, tzinfo=timezone.utc).timestamp())
CLOSE = T0 + 3600
BALANCE_S = 6 * 3600
REFUND_BY = CLOSE + 12 * 3600
HOLD = 4 * 3600          # the objection period (compressed)
LONGSTOP = 10 * 3600     # from the confirmed payment
AID = "EA-24117"
PROP = "Διαμέρισμα Γ3, οδός Λαρκσπέρ 12, Βελμόρα"
PROP_EN = "Unit 4B, 12 Larkspur Row, Velmora"
KAEK = "009991804017/0/3"


def iso(t: int) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000000Z")


class Env:
    pass


@pytest.fixture
def env(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie):
    direct_vm.warp(iso(T0))
    c = direct_deploy(CONTRACT, json.dumps([HOST, "records.example.net"]), C, json.dumps([RHOST, HOST]))
    e = Env()
    e.vm, e.c = direct_vm, c
    e.creditor, e.b1, e.b2 = direct_alice, direct_bob, direct_charlie
    e.b3 = bytes.fromhex("44" * 20)
    e.anyone = bytes.fromhex("55" * 20)
    return e


@pytest.fixture
def mod(env):
    for m in list(sys.modules.values()):
        if getattr(m, "AuctionDeposit", None) is not None and hasattr(m, "_interpret_ruling"):
            return m
    raise RuntimeError("contract module not found")


def open_(e, at=T0, prop=PROP, kaek=KAEK, share=100, hold=HOLD, longstop=LONGSTOP, hold_from="registration", auction_day=None, **over):
    e.vm.warp(iso(at))
    e.vm.sender = e.creditor
    t = dict(auction_id=AID, property_ref=prop, record_url=URL, deposit=DEP, confirm_seconds=C,
             deposits_close=CLOSE, balance_seconds=BALANCE_S, refund_by=REFUND_BY)
    t.update(over)
    args = [t[k] for k in ("auction_id", "property_ref", "record_url", "deposit", "confirm_seconds", "deposits_close",
                           "balance_seconds", "refund_by")]
    return e.c.open_auction(*args, kaek, share, hold, longstop, hold_from, *([] if auction_day is None else [auction_day]))


def dep(e, who, code, at=T0 + 300, value=DEP, aid="1"):
    e.vm.warp(iso(at))
    e.vm.sender = who
    e.vm.value = value
    try:
        return e.c.deposit(aid, code, e.c.get_auction(aid)["digest"])
    finally:
        e.vm.value = 0


def ready(e, **kw):
    """An open v2 auction (Greek property, KAEK, hold) with bidders B-101, B-102, B-103."""
    open_(e, **kw)
    for who, code in ((e.b1, "B-101"), (e.b2, "B-102"), (e.b3, "B-103")):
        assert dep(e, who, code)["ok"]


# ---------------------------------------------------------------- record pages (Greek)

def gpage(status="Προγραμματισμένος", winner="-", balance="-", registration=None, objection=None, extra="", prop=PROP):
    lines = ["Kestrel Notarial e-Auctions - Επίσημο αρχείο πλειστηριασμού (ΦΑΝΤΑΣΤΙΚΟ)",
             f"Πλειστηριασμός: {AID}", f"Ακίνητο: {prop}", f"ΚΑΕΚ: {KAEK}",
             "Επισπεύδων: Brannock Εξυπηρέτηση Δανείων Α.Ε.", "Τιμή πρώτης προσφοράς: 84.000 ευρώ",
             f"Κατάσταση: {status}", f"Υπερθεματιστής: {winner}", f"Καταβολή πλειστηριάσματος: {balance}"]
    if registration is not None:
        lines.append(f"Μεταγραφή περίληψης κατακυρωτικής έκθεσης: {registration}")
    if objection is not None:
        lines.append(f"Ανακοπή κατά του πλειστηριασμού: {objection}")
    return "\n".join(lines + ([extra] if extra else []))


def ganswer(st="Προγραμματισμένος", wn="", bl="", rg=None, ob=None, **over):
    body = {
        "page_kind": "auction_record", "auction_id_on_page": AID, "property_on_page": over.pop("prop", PROP),
        "other_auctions_shown": "no",
        "status": {"label": "Κατάσταση", "value": st},
        "winning_bidder": {"label": "Υπερθεματιστής", "value": wn} if wn else {"label": "", "value": ""},
        "balance": {"label": "Καταβολή πλειστηριάσματος", "value": bl} if bl else {"label": "", "value": ""},
        "registration": {"label": "Μεταγραφή περίληψης κατακυρωτικής έκθεσης", "value": rg} if rg else {"label": "", "value": ""},
        "objection": {"label": "Ανακοπή κατά του πλειστηριασμού", "value": ob} if ob else {"label": "", "value": ""},
    }
    body.update(over)
    return json.dumps(body, ensure_ascii=False)


def grec(status="Προγραμματισμένος", winner="", balance="", rg=None, ob=None, **over):
    """A matching Greek (page, answer) pair."""
    return (gpage(status, winner or "-", balance or "-", rg, ob),
            ganswer(status, winner, balance, rg, ob, **over))


PAID = ("Ολοκληρώθηκε", "B-102", "Εξοφλήθηκε")
PENDING = ("Ολοκληρώθηκε", "B-102", "Εκκρεμεί")


def read(e, r, at, aid="1"):
    pg, ans = r
    e.vm.clear_mocks()
    e.vm.warp(iso(at))
    e.vm.sender = e.anyone
    e.vm.mock_web(re.escape(URL), {"status": 200, "body": pg})
    e.vm.mock_llm(RECORD_PROMPT, ans)
    return e.c.read_record(aid)


def twice(e, r, t1):
    read(e, r, t1)
    return read(e, r, t1 + C)


# ---------------------------------------------------------------- rulings

def rpage(op_lines, recitals="", heading="ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):
    return "\n".join(["ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL", "ΜΟΝΟΜΕΛΕΣ ΠΡΩΤΟΔΙΚΕΙΟ ΒΕΛΜΟΡΑΣ", "Αριθμός απόφασης 401/2026",
                      "Με την κρινόμενη αίτηση ο αιτών ζητεί να ανασταλεί ο πλειστηριασμός." + (" " + recitals if recitals else ""),
                      heading] + list(op_lines) + ["Κρίθηκε και δημοσιεύθηκε στη Βελμόρα."])


SUSP_OP = ["ΔΕΧΕΤΑΙ την αίτηση.", f"ΑΝΑΣΤΕΛΛΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID}."]
ANNUL_OP = ["ΔΕΧΕΤΑΙ την ανακοπή.", f"ΑΚΥΡΩΝΕΙ τον αναγκαστικό πλειστηριασμό του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID} και την κατακύρωση."]
REJECT_OBJ_OP = [f"ΑΠΟΡΡΙΠΤΕΙ την ανακοπή κατά του πλειστηριασμού του ακινήτου με ΚΑΕΚ {KAEK} με κωδικό {AID}."]


def ranswer(quote="ΔΕΧΕΤΑΙ την αίτηση.", outcome="grants", kind="suspension", cond="no", scope="whole", share=100, kaek=KAEK,
            auction=AID, date="", **over):
    body = {"page_kind": "court_ruling", "operative_quote": quote, "outcome": outcome, "type": kind, "conditional": cond,
            "scope": scope, "share_percent": share, "kaek": kaek, "auction_id": auction, "auction_date": date}
    body.update(over)
    return json.dumps(body, ensure_ascii=False)


def rread(e, page, ans, at, url=RURL, aid="1"):
    e.vm.clear_mocks()
    e.vm.warp(iso(at))
    e.vm.sender = e.anyone
    e.vm.mock_web(re.escape(url), {"status": 200, "body": page})
    e.vm.mock_llm(RULING_PROMPT, ans)
    return e.c.read_ruling(aid, url)


def rtwice(e, page, ans, t1, url=RURL):
    rread(e, page, ans, t1, url)
    return rread(e, page, ans, t1 + C, url)


SUSPENSION = (rpage(SUSP_OP), ranswer())
ANNULMENT = (rpage(ANNUL_OP), ranswer("ΔΕΧΕΤΑΙ την ανακοπή.", kind="annulment"))
OBJ_REJECTED = (rpage(REJECT_OBJ_OP), ranswer(REJECT_OBJ_OP[0], outcome="rejects", kind="annulment"))
CONDITIONAL = (rpage([SUSP_OP[0], SUSP_OP[1][:-1] + ", υπό τον όρο ότι ο αιτών θα καταθέσει εγγυοδοσία 5.000 ευρώ."]), ranswer(cond="yes"))


def claim(e, who):
    return int(e.c.get_claimable(to_hex(who)))


def reconciled(e, aid="1"):
    a = e.c.get_auction(aid)
    m = {k: int(v) for k, v in a["money"].items()}
    tot = e.c.totals()
    assert m["deposited"] == m["held"] + m["to_creditor"] + m["refunded"]
    assert int(tot["locked"]) == m["held"]
    return a, m
