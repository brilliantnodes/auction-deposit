"""v2: the "Try it yourself" v2 stories (tools/make_try2_pages.py), rehearsed
in direct mode on the exact page text with a model answer that copies the
page faithfully, on the visitor terms of web/src/main.js. The decisions name
the auction by its date (Greek time), not by a code: each story's decision
for a day moves money in that day's visitor auctions only. Every name and
decision is FICTIONAL.
"""
import json
import re
import sys
from pathlib import Path

import pytest

from tests.v2.conftest import iso

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import make_live_v2 as L  # noqa: E402
import make_rulings as MR  # noqa: E402
import make_try2_pages as T  # noqa: E402

CONTRACT = __import__("os").environ.get("AD2_CONTRACT", "contracts/auction_deposit_v2.py")
HOST = "brilliantnodes.github.io"
SITE = f"https://{HOST}/auction-deposit/"
G = 10**18
CONFIRM, BALANCE, REFUND_AFTER, HOLD, LONGSTOP = 120, 15 * 60, 40 * 60, 300, 1200   # web/src/main.js
D = 1_798_000_200 // 900 * 900          # a slot: 23 Dec 2026, 04:30 UTC


def main_js():
    return (ROOT / "web" / "src" / "main.js").read_text()


def test_visitor_terms_match_the_page():
    js = main_js()
    for k, v in (("CONFIRM", CONFIRM), ("BALANCE_SECONDS", "15 * 60"), ("REFUND_AFTER", "40 * 60")):
        assert re.search(rf"const {k} = {re.escape(str(v))};", js), k
    assert "const HOLD = 300, LONGSTOP = 1200;" in js
    for st, s in T.STORIES.items():
        assert s["kaek"] in js and s["kaek"].startswith("0099")


def ruling_answer(r):
    text = MR.text_of(r)
    op = text[text.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):].split("\n")
    e = r["expect"]
    return text, json.dumps({"page_kind": "court_ruling", "operative_quote": next(x for x in op if x.startswith("ΔΕΧΕΤΑΙ")),
                             "outcome": e["outcome"].lower(), "type": e["type"].lower(), "conditional": "yes" if e["conditional"] else "no",
                             "scope": e["scope"].lower(), "share_percent": e["share"], "kaek": e["kaek"], "auction_id": "",
                             "auction_date": r["date_text"]}, ensure_ascii=False)


def record_answer(case, t):
    lines, cur = L.text_at(case, D, t)
    lab = L.LABELS["el"]
    f = lambda k: {"label": lab[k], "value": cur[k]} if k in cur and cur[k] != "-" else {"label": "", "value": ""}  # noqa: E731
    a = {"page_kind": "auction_record", "auction_id_on_page": case["auction_id"], "property_on_page": case["property"], "other_auctions_shown": "no",
         "status": {"label": lab["status"], "value": cur["status"]}, "winning_bidder": f("winner"), "balance": f("balance"),
         "registration": f("registration"), "objection": f("objection")}
    return "\n".join(lines), json.dumps(a, ensure_ascii=False)


@pytest.fixture
def visitor(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie):
    direct_vm.warp(iso(D - 1200))
    c = direct_deploy(CONTRACT, json.dumps([HOST]), 60, json.dumps([HOST]))
    return direct_vm, c, (direct_alice, direct_bob, direct_charlie)


def open_story(vm, c, parties, story, d=D):
    case = T.case(story, d)
    creditor, b1, b2 = parties
    vm.warp(iso(d - 1200))
    vm.sender = creditor
    url = SITE + f"record/try2/{story}/{case['auction_id'].lower()}.html"
    a = c.open_auction(case["auction_id"], case["property"], url, G, CONFIRM, d, BALANCE, d + REFUND_AFTER, case["kaek"], 100, HOLD, LONGSTOP,
                       "registration")
    for who, code in ((b1, T.WINNER), (b2, T.OTHER)):
        vm.sender, vm.value = who, G
        assert c.deposit(a["id"], code, a["digest"])["ok"]
        vm.value = 0
    return a["id"], url, case


def read_ruling(vm, c, aid, story, day, at):
    r = T.ruling(story, day)
    pg, ans = ruling_answer(r)
    url = SITE + f"rulings/try2/{story}-{day}.html"
    vm.clear_mocks()
    vm.warp(iso(at))
    vm.sender = bytes.fromhex("55" * 20)
    vm.mock_web(re.escape(url), {"status": 200, "body": pg})
    vm.mock_llm(r"(?s).*court decision.*", ans)
    return c.read_ruling(aid, url)


def read_record(vm, c, aid, url, case, at):
    pg, ans = record_answer(case, at)
    vm.clear_mocks()
    vm.warp(iso(at))
    vm.sender = bytes.fromhex("55" * 20)
    vm.mock_web(re.escape(url), {"status": 200, "body": pg})
    vm.mock_llm(r"(?s).*official record page.*", ans)
    return c.read_record(aid)


def test_suspension_story_refunds_everyone(visitor):
    vm, c, parties = visitor
    aid, url, case = open_story(vm, c, parties, "suspension")
    day = MR.greek_day(D)
    read_ruling(vm, c, aid, "suspension", day, D + 30)
    out = read_ruling(vm, c, aid, "suspension", day, D + 30 + CONFIRM + 10)
    assert out["ruling"]["date"] == day and out["effect"] == "SUSPENDS" and out["auction"]["state"] == "SETTLED"


def test_yesterdays_decision_does_not_move_todays_auction(visitor):
    vm, c, parties = visitor
    aid, url, case = open_story(vm, c, parties, "suspension")
    other = MR.greek_day(D - 86400)
    read_ruling(vm, c, aid, "suspension", other, D + 30)
    out = read_ruling(vm, c, aid, "suspension", other, D + 30 + CONFIRM + 10)
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN"


def test_conditional_story_moves_nothing_then_the_record_refunds(visitor):
    vm, c, parties = visitor
    aid, url, case = open_story(vm, c, parties, "conditional")
    day = MR.greek_day(D)
    read_ruling(vm, c, aid, "conditional", day, D + 30)
    out = read_ruling(vm, c, aid, "conditional", day, D + 30 + CONFIRM + 10)
    assert out["effect"] == "NONE" and out["auction"]["state"] == "OPEN"
    read_record(vm, c, aid, url, case, D + 200)
    a = read_record(vm, c, aid, url, case, D + 200 + CONFIRM + 10)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "the auction was confirmed SUSPENDED"


def test_annulled_story_holds_then_refunds_the_winner_too(visitor):
    vm, c, parties = visitor
    aid, url, case = open_story(vm, c, parties, "annulled")
    read_record(vm, c, aid, url, case, D + 200)
    a = read_record(vm, c, aid, url, case, D + 200 + CONFIRM + 10)["auction"]
    assert a["state"] == "HELD" and a["hold"]["objection"] == "PENDING"
    day = MR.greek_day(D)
    read_ruling(vm, c, aid, "annulled", day, D + 500)
    out = read_ruling(vm, c, aid, "annulled", day, D + 500 + CONFIRM + 10)
    assert out["effect"] == "ANNULS" and out["auction"]["state"] == "SETTLED" and out["auction"]["money"]["refunded"] == str(2 * G)


@pytest.mark.parametrize("ts,day", [(1797466500, "2026-12-17"), (1797544740, "2026-12-17"), (1797544800, "2026-12-18"), (1797552000, "2026-12-18")])
def test_a_slot_near_midnight_uses_the_greek_day(ts, day):
    # 21:59 UTC is still the same day in Greece in winter (UTC+2); 22:00 UTC is the next day
    assert MR.greek_day(ts) == day
