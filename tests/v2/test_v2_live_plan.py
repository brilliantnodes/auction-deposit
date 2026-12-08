"""v2: the live run's plan (tools/make_live_v2.py), rehearsed in direct mode
on the exact page text at each planned reading time, with a model answer that
copies the page faithfully. Every case must end as the plan expects, all
twelve of run v2d in one contract (the eight of run v2c and one per fix of
the second audit), with the money reconciled. Every name and ruling is
FICTIONAL.
"""
import json
import re
import sys
from pathlib import Path

import pytest

from tests.v2.conftest import iso, to_hex

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import make_live_v2 as L  # noqa: E402
import make_rulings as MR  # noqa: E402

CONTRACT = __import__("os").environ.get("AD2_CONTRACT", "contracts/auction_deposit_v2.py")
D = 1_800_000_000
HOST = "brilliantnodes.github.io"
CASES = L.CASES + L.NEW_CASES
SITE = f"https://{HOST}/auction-deposit/"


def record_answer(case, t):
    lines, cur = L.text_at(case, D, t)
    lab = L.LABELS[case["lang"]]
    f = lambda k: {"label": lab[k], "value": cur[k]} if k in cur and cur[k] != "-" else {"label": "", "value": ""}  # noqa: E731
    a = {"page_kind": "auction_record", "auction_id_on_page": case["auction_id"], "property_on_page": case["property"],
         "other_auctions_shown": "no", "status": {"label": lab["status"], "value": cur["status"]},
         "winning_bidder": f("winner"), "balance": f("balance")}
    if case["hold"]:
        a["registration"], a["objection"] = f("registration"), f("objection")
    return "\n".join(lines), json.dumps(a, ensure_ascii=False)


def ruling_answer(case, rid="main"):
    r = L.ruling_for(case, rid, D)
    text = MR.text_of(r)
    op = text[text.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):].split("\n")
    e = r["expect"]
    a = {"page_kind": "court_ruling", "operative_quote": r.get("quote") or next(x for x in op if x.startswith(("ΔΕΧΕΤΑΙ", "ΑΠΟΡΡΙΠΤΕΙ"))),
         "outcome": e["outcome"].lower(), "type": e["type"].lower(), "conditional": "yes" if e["conditional"] else "no",
         "scope": e["scope"].lower(), "share_percent": e["share"], "kaek": e["kaek"], "auction_id": e["auction"],
         "auction_date": r.get("date_text", "")}
    return text, json.dumps(a, ensure_ascii=False)


@pytest.fixture
def live(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie):
    direct_vm.warp(iso(D - 1800))
    c = direct_deploy(CONTRACT, json.dumps([HOST]), 60)
    ids = {}
    for case in CASES:
        t, v2 = L.terms(case, D)
        direct_vm.sender = direct_alice
        url = SITE + f"live/rehearse/{case['auction_id'].lower()}.html"
        a = c.open_auction(t["auction_id"], t["property_ref"], url, t["deposit"], t["confirm_seconds"], t["deposits_close"],
                           t["balance_seconds"], t["refund_by"], *v2)
        ids[case["key"]] = (a["id"], url)
        for who, code in ((direct_bob, case["bidders"][0]), (direct_charlie, case["bidders"][1])):
            direct_vm.sender, direct_vm.value = who, t["deposit"]
            assert c.deposit(a["id"], code, a["digest"])["ok"]
            direct_vm.value = 0
    return direct_vm, c, ids, (direct_alice, direct_bob, direct_charlie)


def step(vm, c, case, aid, url, kind, minute, rid="main"):
    at = D + 60 * minute
    vm.clear_mocks()
    vm.warp(iso(at))
    vm.sender = bytes.fromhex("55" * 20)
    if kind == "settle":
        return c.settle(aid)
    if kind == "record":
        pg, ans = record_answer(case, at)
        vm.mock_web(re.escape(url), {"status": 200, "body": pg})
        vm.mock_llm(r"(?s).*official record page.*", ans)
        return c.read_record(aid)["auction"]
    pg, ans = ruling_answer(case, rid)
    rurl = SITE + f"live/rehearse/{L.ruling_for(case, rid, D)['id']}.html"
    if kind == "alias":   # the same page under a ".." alias: refused before any reading
        with pytest.raises(Exception, match=r"\.\. path segments"):
            c.read_ruling(aid, rurl.replace("live/rehearse/", "live/rehearse/x/../"))
        return c.get_auction(aid)
    vm.mock_web(re.escape(rurl), {"status": 200, "body": pg})
    vm.mock_llm(r"(?s).*court decision.*", ans)
    return c.read_ruling(aid, rurl)["auction"]


def check_end(c, case, aid, parties):
    a = c.get_auction(aid)
    dep = int(a["terms"]["deposit"])
    assert a["state"] == "SETTLED" and a["settled_reason"] == case["expect"]["reason"], (case["key"], a["settled_reason"])
    assert int(a["money"]["to_creditor"]) == dep * len(case["expect"]["to_creditor"])
    assert int(a["money"]["refunded"]) == dep * (2 - len(case["expect"]["to_creditor"])) and a["money"]["held"] == "0"


def test_all_cases_in_one_contract(live):
    vm, c, ids, parties = live
    steps = sorted((p[1], i, j, p[0], p[2], p[3] if len(p) > 3 else "main") for i, case in enumerate(CASES) for j, p in enumerate(case["plan"]))
    for m, i, _j, kind, want, rid in steps:
        case = CASES[i]
        a = step(vm, c, case, *ids[case["key"]], kind, m, rid)
        if want:
            assert a["state"] == want, (case["key"], kind, m, a["state"], a["log"][-3:])
    for case in CASES:
        check_end(c, case, ids[case["key"]][0], parties)
    tot = c.totals()
    assert tot["locked"] == "0"
    alice, bob, charlie = parties
    expected_creditor = sum(int(L.terms(cs, D)[0]["deposit"]) * len(cs["expect"]["to_creditor"]) for cs in CASES)
    assert int(c.get_claimable(to_hex(alice))) == expected_creditor
    assert int(c.get_claimable(to_hex(alice))) + int(c.get_claimable(to_hex(bob))) + int(c.get_claimable(to_hex(charlie))) == 2 * len(CASES) * 8400 * 10**18 // 1000


def test_plan_has_v2_on_show():
    keys = {c["key"] for c in L.CASES}
    assert len(L.CASES) == 8 and {"v11-control", "old-ruling"} <= keys
    assert sum(1 for c in L.CASES if c["lang"] == "el") == 7 and {c.get("ruling") for c in L.CASES} >= {"r01", "r02", "r15", "r16", "r20", "h07"}
    for c in L.CASES:
        if c.get("ruling"):
            r = L.ruling_for(c)
            assert "ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ" in MR.text_of(r) and (r["expect"]["kaek"] == c["kaek"]) == (c["ruling"] != "r20")
    old = L.ruling_for(next(c for c in L.CASES if c["key"] == "old-ruling"))
    assert old["expect"]["auction"] == "" and old["expect"]["date"] == "2025-03-12"


def test_v2d_cases_show_each_fix():
    keys = [c["key"] for c in L.NEW_CASES]
    assert keys == ["auction-day", "held-block", "lifted", "date-in-reasons"]
    ad = L.NEW_CASES[0]
    assert L.terms(ad, D)[1][-1] == L.auction_day(D) != L.close_day(D)
    assert L.ruling_for(ad, "close", D)["expect"]["date"] == L.close_day(D) and L.ruling_for(ad, "day", D)["expect"]["date"] == L.auction_day(D)
    hb = L.NEW_CASES[1]
    assert sum(1 for p in hb["plan"] if p[0] == "ruling" and p[3].startswith("s")) == 8 and any(p[0] == "alias" for p in hb["plan"])
    dr = L.ruling_for(L.NEW_CASES[3], "main", D)
    op = " ".join(dr["op"])
    assert dr["expect"]["date"] == "" and L.el_date(L.close_day(D)) not in op and L.el_date(L.close_day(D)) in " ".join(dr["body"])
    for c in L.NEW_CASES:
        for rid in L.rulings_of(c):
            assert "ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ" in MR.text_of(L.ruling_for(c, rid, D))


@pytest.mark.parametrize("close,day", [("2026-12-08", "2026-12-10"), ("2026-12-10", "2026-12-14"), ("2026-12-11", "2026-12-15"),
                                       ("2026-12-12", "2026-12-15")])
def test_auction_day_is_two_working_days_later(close, day):
    from datetime import datetime, timezone
    ts = int(datetime.strptime(close + " 10:00", "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp())
    assert L.close_day(ts) == close and L.auction_day(ts) == day


# ------------------------------------------------------------------ run v2e (contract v2.1, after the third audit of 8 Dec 2026)


def v2e_answer(case, rid="main"):
    """A model answer that copies the code and the date as the operative part prints them; for "code-in-reasons" it
    also copies this auction's code from the reasons (the worst case: code must still refuse it)."""
    r = L.ruling_for(case, rid, D, fix_day=True)
    text = MR.text_of(r)
    op = text[text.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):]
    e = r["expect"]
    printed = next((x for x in (L.OLD_DAY_EL, "12-03-2025", L.el_date(L.close_day(D), "")) if x in op), "")
    a = {"page_kind": "court_ruling", "operative_quote": next(x for x in op.split("\n") if x.startswith(("ΔΕΧΕΤΑΙ", "ΑΠΟΡΡΙΠΤΕΙ"))),
         "outcome": e["outcome"].lower(), "type": e["type"].lower(), "conditional": "yes" if e["conditional"] else "no",
         "scope": e["scope"].lower(), "share_percent": e["share"], "kaek": e["kaek"],
         "auction_id": case["auction_id"] if case["key"] == "code-in-reasons" else e["auction"], "auction_date": printed}
    return r, text, json.dumps(a, ensure_ascii=False)


def test_v2e_cases_in_one_contract(direct_vm, direct_deploy, direct_alice, direct_bob, direct_charlie):
    vm, cases = direct_vm, L.V2E_CASES
    vm.warp(iso(D - 1800))
    c = direct_deploy(CONTRACT, json.dumps([HOST]), 60)
    ids = {}
    for case in cases:
        t, v2 = L.terms(case, D)
        vm.sender = direct_alice
        url = SITE + f"live/rehearse/{case['auction_id'].lower()}.html"
        a = c.open_auction(t["auction_id"], t["property_ref"], url, t["deposit"], t["confirm_seconds"], t["deposits_close"],
                           t["balance_seconds"], t["refund_by"], *v2)
        ids[case["key"]] = (a["id"], url)
        for who, code in ((direct_bob, case["bidders"][0]), (direct_charlie, case["bidders"][1])):
            vm.sender, vm.value = who, t["deposit"]
            assert c.deposit(a["id"], code, a["digest"])["ok"]
            vm.value = 0
    steps = sorted((p[1], i, p[0], p[2], p[3] if len(p) > 3 else "main") for i, case in enumerate(cases) for p in case["plan"])
    for m, i, kind, want, rid in steps:
        case = cases[i]
        aid, url = ids[case["key"]]
        if kind != "ruling":
            a = step(vm, c, case, aid, url, kind, m, rid)
        else:
            r, text, ans = v2e_answer(case, rid)
            vm.clear_mocks()
            vm.warp(iso(D + 60 * m))
            vm.sender = bytes.fromhex("55" * 20)
            rurl = SITE + f"live/rehearse/{r['id']}.html"
            vm.mock_web(re.escape(rurl), {"status": 200, "body": text})
            vm.mock_llm(r"(?s).*court decision.*", ans)
            out = c.read_ruling(aid, rurl)
            assert out["ruling"]["kind"] == "READ" and {k: out["ruling"][k] for k in r["expect"]} == r["expect"], (case["key"], out["ruling"])
            a = out["auction"]
        if want:
            assert a["state"] == want, (case["key"], kind, m, a["state"], a["log"][-3:])
    for case in cases:
        check_end(c, case, ids[case["key"]][0], None)
    assert c.totals()["locked"] == "0"


def test_v2e_pages_show_each_fix():
    by = {c["key"]: c for c in L.V2E_CASES}
    ann = L.ruling_for(by["objection-annulled"], "main", D, fix_day=True)
    assert L.el_date(L.close_day(D), "") in " ".join(ann["op"]) and ann["expect"]["date"] == L.close_day(D)
    assert f"στις {L.el_date(L.close_day(D), '')}, για να δικάσει" in MR.text_of(ann)          # the court sits on the auction's day
    cr = L.ruling_for(by["code-in-reasons"], "main", D, fix_day=True)
    assert "EA-25203" not in " ".join(cr["op"]) and "EA-25203" in " ".join(cr["body"]) and cr["expect"]["auction"] == ""
    od = L.ruling_for(by["code-other-date"], "main", D, fix_day=True)
    assert any("EA-25204" in x and L.OLD_DAY_EL in x for x in od["op"]) and od["expect"]["date"] == "2025-03-12"
    long = MR.text_of(L.ruling_for(by["long-decision"], "main", D, fix_day=True))
    assert len(long) > 30000 and long.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ") > 12000
    # pages of earlier runs are rebuilt as they were: no day substitution before v2e
    assert "25 Νοεμβρίου 2026" in " ".join(L.ruling_for(L.CASES[1], "main", D)["op"])
