#!/usr/bin/env python3
"""Run AuctionDeposit v2's seven fictional cases live on GenLayer Studio and
record every transaction.

    python3 tools/make_live_v2.py <tag> <D_unix>          # pages first; commit and push them (GitHub Pages)
    LIVE_KEY_DIR=/home/claude/ic-keys-auctiondeposit /home/claude/live-venv/bin/python tools/live_v2.py <tag> <D_unix>

D is when deposits close and every auction starts. Before D: deploy v2, one
refused open (a malformed land-registry code), seven opens, fourteen deposits
and a check that every bidder is registered (else stop). From D, each case
follows its plan (examples/cases_v2-<tag>.json, minutes after D): record
readings, ruling readings and settle calls. A second reading of a pair waits
confirm_seconds + 60 s after the first one's receipt came back, so "seen
twice" holds even when a transaction waited. If a case is not in the state
its plan expects after a pair, one spare reading of the same kind goes out.
Then withdrawals by all three parties; totals and the contract's balance
reconciled; every case checked against its expected outcome.

Throwaway Studio accounts funded from Studio's faucet; keys in LIVE_KEY_DIR,
never printed or committed. Every name, auction, property, KAEK, decision
and figure is fictional; only test GEN moves.
"""
import hashlib
import json
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_live_v2 as L  # noqa: E402
import studio as S  # noqa: E402
from studio import log, until, utc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://brilliantnodes.github.io/auction-deposit/"
HOST = "brilliantnodes.github.io"
CODE = ROOT / "contracts" / "auction_deposit_v2.py"
LOCK = threading.Lock()
TAG, D = sys.argv[1], int(sys.argv[2])
PLAN = json.loads((ROOT / "examples" / f"cases_v2-{TAG}.json").read_text())
REC_PATH = ROOT / "examples" / f"live-studio-v2-{TAG}.json"
REC = {"net": "studio", "tag": TAG, "deposits_close": D, "site": SITE, "code_sha256": hashlib.sha256(CODE.read_bytes()).hexdigest(),
       "contract": {}, "accounts": {}, "auctions": {}, "steps": []}
C = PLAN["confirm_seconds"]


def dubai(ts=None):
    return (datetime.fromtimestamp(ts if ts is not None else time.time(), timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")


def save():
    with LOCK:
        REC_PATH.write_text(json.dumps(REC, indent=1, ensure_ascii=False, default=str))


def brief(res):
    r = res.get("result")
    if not isinstance(r, dict):
        return r if isinstance(r, str) else None
    out = {k: r[k] for k in ("ok", "error", "read", "note", "effect", "why") if k in r}
    if "reading" in r:
        out["reading"] = r["reading"]
    if "ruling" in r:
        out["ruling"] = r["ruling"]
    a = r.get("auction") if isinstance(r.get("auction"), dict) else (r if "state" in r else None)
    if a:
        out["state"], out["settled_reason"] = a.get("state"), a.get("settled_reason")
        if a.get("hold"):
            out["hold"] = a["hold"]
    return out


def step(case, role, addr, fn, fargs, value=0, why=""):
    log(f"[{case}] {fn} from {role}" + (f" value {value}" if value else "") + (f" ({why})" if why else ""))
    sent = time.time()
    try:
        tx, res = S.send(role, addr, fn, fargs, value)
    except Exception as e:
        tx, res = None, {"status": "SEND_FAILED", "error": str(e)[:300]}
    done = time.time()
    entry = {"case": case, "fn": fn, "args": fargs, "value": str(value), "from": REC["accounts"].get(role), "why": why, "tx": tx,
             "status": res.get("status"), "execution": res.get("execution"), "result": brief(res), "votes": res.get("votes") or {},
             "sent_utc": utc(sent), "sent_dubai": dubai(sent), "done_utc": utc(done), "done_dubai": dubai(done), "done_at": done}
    if res.get("error"):
        entry["error"] = res["error"]
    with LOCK:
        REC["steps"].append(entry)
    save()
    log(f"[{case}]   -> {entry['status']} / {entry['execution']} {json.dumps(entry['result'], ensure_ascii=False, default=str)[:220]}")
    return entry


def state_of(addr, aid):
    try:
        return S.view(addr, "get_auction", [aid])["state"]
    except Exception as e:
        log(f"  could not read auction {aid}: {str(e)[:100]}")
        return "UNKNOWN"


def run_case(i, case, addr):
    au = REC["auctions"][case["key"]]
    aid, role = au["id"], f"reader{i}"
    last = {"record": 0.0, "ruling": 0.0}
    prev = [None]

    def read(kind, minute, why):
        at = D + 60 * minute + 7 * i
        if prev[0] == kind:
            at = max(at, last[kind] + C + 60)
        until(at)
        if kind == "record":
            e = step(case["key"], role, addr, "read_record", [aid], why=why)
        else:
            e = step(case["key"], role, addr, "read_ruling", [aid, SITE + case["ruling"]["path"]], why=why)
        last[kind], prev[0] = e["done_at"], kind

    n = {"record": 0, "ruling": 0}
    for kind, minute, want in case["plan"]:
        if kind == "settle":
            until(D + 60 * minute + 7 * i)
            if state_of(addr, aid) != "SETTLED":
                step(case["key"], role, addr, "settle", [aid], why="deadline")
            continue
        n[kind] += 1
        read(kind, minute, f"{kind} reading {n[kind]}")
        if want:
            for spare in (1, 2):
                st = state_of(addr, aid)
                if st == want or st == "SETTLED":
                    break
                read(kind, minute, f"spare {kind} reading {spare}: not yet {want} ({st})")


def check(addr):
    out, ok = {}, True
    for case in PLAN["cases"]:
        a = S.view(addr, "get_auction", [REC["auctions"][case["key"]]["id"]])
        dep = int(a["terms"]["deposit"])
        x = case["expect"]
        want = {"state": "SETTLED", "reason": x["reason"], "to_creditor": dep * len(x["to_creditor"]),
                "refunded": dep * (2 - len(x["to_creditor"])), "held": 0}
        got = {"state": a["state"], "reason": a["settled_reason"], "to_creditor": int(a["money"]["to_creditor"]),
               "refunded": int(a["money"]["refunded"]), "held": int(a["money"]["held"])}
        out[case["key"]] = {"pass": got == want, "got": got, "want": want, "winner": a["winner"], "readings": a["readings"], "hold": a.get("hold")}
        ok &= got == want
        log(f"[{case['key']}] {'PASS' if got == want else 'FAIL'} {got['state']} '{got['reason']}'")
    return ok, out


def main():
    roles = ["creditor", "bidder1", "bidder2"] + [f"reader{i}" for i in range(len(PLAN["cases"]))]
    REC["accounts"] = S.make_accounts(f"ad-v2-{TAG}", roles, fund=60)
    REC["started_utc"], REC["started_dubai"] = utc(), dubai()
    save()
    tx, addr, res = S._backoff(lambda: S.deploy("creditor", CODE.read_text(), [json.dumps([HOST]), 60, json.dumps([HOST])]), "deploy")
    REC["contract"] = {"address": addr, "deploy_tx": tx, "status": res.get("status"), "execution": res.get("execution"),
                       "at_utc": utc(), "at_dubai": dubai()}
    save()
    log(f"AuctionDeposit v2 deployed at {addr} ({tx}) {res.get('status')} {res.get('execution')}")
    if res.get("execution") != "SUCCESS":
        sys.exit(2)
    c0 = PLAN["cases"][0]
    t0, v20 = L.terms(next(c for c in L.CASES if c["key"] == c0["key"]), D)
    step("refused open", "creditor", addr, "open_auction", [t0["auction_id"], t0["property_ref"], SITE + c0["record_path"], t0["deposit"], C, D,
         t0["balance_seconds"], t0["refund_by"], "2507318051/0/1", 100, v20[2], v20[3], "registration"], why="refused: a malformed land-registry code")
    for case in PLAN["cases"]:
        t, v2 = L.terms(next(c for c in L.CASES if c["key"] == case["key"]), D)
        url = SITE + case["record_path"]
        step(case["key"], "creditor", addr, "open_auction", [t["auction_id"], t["property_ref"], url, t["deposit"], C, D, t["balance_seconds"],
             t["refund_by"], *v2], why="auction opened")
        ids = S.view(addr, "get_auctions_of", [REC["accounts"]["creditor"]])
        a = next(b for b in (S.view(addr, "get_auction", [x]) for x in reversed(ids)) if b["terms"]["auction_id"] == case["auction_id"])
        REC["auctions"][case["key"]] = {"id": a["id"], "digest": a["digest"], "deposit": str(t["deposit"]), "url": url, "title": case["title"],
                                        "ruling_url": SITE + case["ruling"]["path"] if case.get("ruling") else ""}
        save()

    def lodge(b):
        role = f"bidder{b + 1}"
        for case in PLAN["cases"]:
            au = REC["auctions"][case["key"]]
            step(case["key"], role, addr, "deposit", [au["id"], case["bidders"][b], au["digest"]], value=int(au["deposit"]), why="deposit lodged")

    th = [threading.Thread(target=lodge, args=(b,)) for b in range(2)]
    [t.start() for t in th]
    [t.join() for t in th]
    missing = []
    for case in PLAN["cases"]:
        a = S.view(addr, "get_auction", [REC["auctions"][case["key"]]["id"]])
        missing += [f"{case['key']}:{c}" for c in case["bidders"] if c not in a["bidders"]]
    if missing:
        REC["stopped"] = f"deposits missing {missing}"
        save()
        log(f"STOP: deposits missing {missing}")
        sys.exit(2)
    log(f"all 14 deposits registered; {int(D - time.time())} s before deposits close")
    th = [threading.Thread(target=run_case, args=(i, case, addr)) for i, case in enumerate(PLAN["cases"])]
    [t.start() for t in th]
    [t.join() for t in th]
    still = [c for c in PLAN["cases"] if state_of(addr, REC["auctions"][c["key"]]["id"]) != "SETTLED"]
    if still:
        log(f"still open: {[c['key'] for c in still]}; final settle at D + 125 min")
        until(D + 125 * 60)
        for c in still:
            step(c["key"], "creditor", addr, "settle", [REC["auctions"][c["key"]]["id"]], why="final settle")
    for role in ("creditor", "bidder1", "bidder2"):
        if int(S.view(addr, "get_claimable", [REC["accounts"][role]])) > 0:
            step("withdraw", role, addr, "withdraw", [0], why="withdraw everything credited")
    ok, cases = check(addr)
    REC["final"] = {"all_pass": ok, "cases": cases, "totals": S.view(addr, "totals", []), "balance": str(S.balance(addr)),
                    "claimable": {r: S.view(addr, "get_claimable", [REC["accounts"][r]]) for r in ("creditor", "bidder1", "bidder2")},
                    "finished_utc": utc(), "finished_dubai": dubai()}
    save()
    log(f"{'ALL CASES PASS' if ok else 'SOME CASES FAIL'}; balance {REC['final']['balance']} totals {REC['final']['totals']}")


if __name__ == "__main__":
    main()
