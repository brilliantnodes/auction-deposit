#!/usr/bin/env python3
"""Run AuctionDeposit v2's fictional cases live on GenLayer Studio and
record every transaction (run v2d: twelve cases; run v2e, contract v2.1
after the third audit of 8 Dec 2026: five).

    python3 tools/make_live_v2.py <tag> <D_unix>          # pages first; commit and push them (GitHub Pages)
    LIVE_KEY_DIR=/home/claude/ic-keys-auctiondeposit /home/claude/live-venv/bin/python tools/live_v2.py <tag> <D_unix>

D is when deposits close and every auction starts. Each case runs in its own
v2 contract with its own four throwaway accounts (creditor, two bidders, a
reader), so a stalled Studio queue holds up one case only (run v2a stopped
when one transaction stayed PENDING for over ten minutes and blocked every
later one on the shared contract: examples/aborted/). Before D, per case:
deploy, open, two deposits, and a check that both bidders are registered
(else that case stops). The first case also sends one refused open (a
malformed land-registry code). From D each case follows its plan
(examples/cases_v2-<tag>.json, minutes after D): record readings, ruling
readings and settle calls. A second reading of a pair waits confirm_seconds
+ 60 s after the first one's receipt came back, so "seen twice" holds even
when a transaction waited. If a case is not in the state its plan expects
after a pair, a spare reading of the same kind goes out (at most two). Then
withdrawals; every case checked against its expected outcome, with its
contract's balance, locked and credited amounts.

Resumable (after the second audit of 7 Dec 2026; run v2c's runner was paused
by the container and its last steps were sent by hand): every step has a
fixed id (case, step); it is written to the record as SENDING before it is
sent and updated with its hash as soon as Studio returns one. Started again
with the same tag, the runner reloads the record and the accounts' keys,
skips every step that has a result, waits on chain for a step that has a
hash but no result, and for a step that was being sent when the process
stopped (no hash) checks the contract on chain before sending it again
(readings count, deposits, claimable amounts). A deploy with no address is
redone. The timetable stays as planned, so a step already late goes at once.

Keys in LIVE_KEY_DIR, never printed or committed. Every name, auction,
property, KAEK, decision and figure is fictional; only test GEN moves.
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
       "contracts": {}, "accounts": {}, "auctions": {}, "steps": []}
RESUMED = REC_PATH.exists()
if RESUMED:
    REC = json.loads(REC_PATH.read_text())
    assert REC["deposits_close"] == D and REC["code_sha256"] == hashlib.sha256(CODE.read_bytes()).hexdigest(), "another run or another contract"
STALL = 600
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


def find(sid):
    with LOCK:
        return next((e for e in REC["steps"] if e.get("id") == sid), None)


def already_done(sid, addr, fn, fargs, role):
    """For a step that was being sent when the runner stopped (no hash): did it reach the contract? Checked on chain."""
    try:
        if fn == "deposit":
            return fargs[1] in S.view(addr, "get_auction", [fargs[0]])["bidders"]
        if fn == "withdraw":
            return int(S.view(addr, "get_claimable", [REC["accounts"][role]])) == 0
        if fn == "open_auction":
            return int(S.view(addr, "totals", [])["auctions"]) >= 1
        if fn in ("read_record", "read_ruling", "settle"):
            before = find(sid).get("readings_before")
            a = S.view(addr, "get_auction", [fargs[0]])
            return a["state"] == "SETTLED" if fn == "settle" else (before is not None and a["readings"] > before)
    except Exception as e:
        log(f"  on-chain check for {sid} failed: {str(e)[:100]}")
    return False


def step(case, role, addr, fn, fargs, value=0, why="", sid=None):
    sid = sid or f"{case}:{fn}:{len(REC['steps'])}"
    old = find(sid)
    if old is not None and old.get("status") not in (None, "SENDING"):
        return old  # done before the runner was restarted
    c, _a = S.ACCTS[role]
    if old is not None and old.get("tx"):
        log(f"[{case}] {fn}: resuming, waiting on chain for {old['tx']}")
        try:
            res = S.result(S.wait(c, old["tx"], seconds=STALL))
        except RuntimeError as e:
            res = {"status": "STUDIO_STALL", "error": str(e)[:300]}
        entry, tx, sent = old, old["tx"], old.get("sent_at", time.time())
    elif old is not None and already_done(sid, addr, fn, fargs, role):
        log(f"[{case}] {fn}: was sent before the restart and reached the contract (checked on chain); not sent again")
        old.update({"status": "SENT_BEFORE_RESTART", "note": "the runner stopped while sending; the contract shows the step happened, hash not kept",
                    "done_at": time.time(), "done_utc": utc(), "done_dubai": dubai()})
        save()
        return old
    else:
        log(f"[{case}] {fn} from {role}" + (f" value {value}" if value else "") + (f" ({why})" if why else ""))
        sent = time.time()
        entry = {"id": sid, "case": case, "contract": addr, "fn": fn, "args": fargs, "value": str(value), "from": REC["accounts"].get(role), "why": why,
                 "tx": None, "status": "SENDING", "sent_at": sent, "sent_utc": utc(sent), "sent_dubai": dubai(sent)}
        if fn in ("read_record", "read_ruling"):
            try:
                entry["readings_before"] = S.view(addr, "get_auction", [fargs[0]])["readings"]
            except Exception:
                pass
        with LOCK:
            if old is not None:
                REC["steps"].remove(old)
            REC["steps"].append(entry)
        save()
        tx = None
        try:
            fees = S._backoff(lambda: S._fees(c, _a, addr, fn, fargs, value), "fee estimate")
            tx = S._backoff(lambda: c.write_contract(address=addr, function_name=fn, args=fargs, value=value, fees=fees), fn)
            entry["tx"] = tx
            save()
            res = S.result(S.wait(c, tx, seconds=STALL))
        except RuntimeError as e:
            res = {"status": "STUDIO_STALL" if tx else "SEND_FAILED", "error": str(e)[:300]}
        except Exception as e:
            res = {"status": "SEND_FAILED", "error": str(e)[:300]}
    done = time.time()
    entry.update({"tx": tx, "status": res.get("status"), "execution": res.get("execution"), "result": brief(res), "votes": res.get("votes") or {},
                  "done_utc": utc(done), "done_dubai": dubai(done), "done_at": done})
    if res.get("error"):
        entry["error"] = res["error"]
    save()
    log(f"[{case}]   -> {entry['status']} / {entry['execution']} {json.dumps(entry['result'], ensure_ascii=False, default=str)[:220]}")
    return entry


def state_of(addr, aid):
    try:
        return S.view(addr, "get_auction", [aid])["state"]
    except Exception as e:
        log(f"  could not read auction {aid}: {str(e)[:100]}")
        return "UNKNOWN"


def setup_case(i, case):
    """Deploy this case's contract, open its auction and lodge both deposits. Returns the address or None."""
    k = case["key"]
    cr, b1, b2 = f"c{i}", f"b{i}a", f"b{i}b"
    prev = REC["contracts"].get(k) or {}
    if prev.get("execution") == "SUCCESS" and prev.get("address"):
        addr = prev["address"]
        log(f"[{k}] contract {addr} (deployed before the restart)")
    else:
        try:
            tx, addr, res = S._backoff(lambda: S.deploy(cr, CODE.read_text(), [json.dumps([HOST]), 60, json.dumps([HOST])]), "deploy")
        except Exception as e:
            tx, addr, res = None, None, {"status": "SEND_FAILED", "execution": None, "error": str(e)[:200]}
        REC["contracts"][k] = {"address": addr, "deploy_tx": tx, "status": res.get("status"), "execution": res.get("execution"),
                               "at_utc": utc(), "at_dubai": dubai()}
        save()
        log(f"[{k}] contract {addr} ({tx}) {res.get('status')} {res.get('execution')}")
        if res.get("execution") != "SUCCESS":
            return None
    t, v2 = L.terms(L.case_by_key(TAG, k), D)
    url = SITE + case["record_path"]
    if i == 0 and len(PLAN["cases"]) > 1:
        step("refused open", cr, addr, "open_auction", [t["auction_id"], t["property_ref"], url, t["deposit"], C, D, t["balance_seconds"],
             t["refund_by"], "0099918051/0/1", 100, v2[2], v2[3], "registration"], why="refused: a malformed land-registry code", sid="refused-open")
    e = step(k, cr, addr, "open_auction", [t["auction_id"], t["property_ref"], url, t["deposit"], C, D, t["balance_seconds"], t["refund_by"], *v2],
             why="auction opened", sid=f"{k}:open")
    if e["execution"] != "SUCCESS" and e.get("status") != "SENT_BEFORE_RESTART":
        return None
    a = S.view(addr, "get_auction", ["1"])
    REC["auctions"][k] = {"id": "1", "digest": a["digest"], "deposit": str(t["deposit"]), "url": url, "title": case["title"], "contract": addr,
                          "ruling_url": SITE + case["ruling"]["path"] if case.get("ruling") else "",
                          "ruling_urls": {rid: SITE + r["path"] for rid, r in (case.get("rulings") or {}).items()},
                          "auction_day": a["terms"].get("auction_day", "")}
    save()
    th = [threading.Thread(target=step, args=(k, who, addr, "deposit", ["1", case["bidders"][j], a["digest"]]),
                           kwargs={"value": int(t["deposit"]), "why": "deposit lodged", "sid": f"{k}:deposit-{j + 1}"}) for j, who in enumerate((b1, b2))]
    [x.start() for x in th]
    [x.join() for x in th]
    got = S.view(addr, "get_auction", ["1"])["bidders"]
    if any(c not in got for c in case["bidders"]):
        log(f"[{k}] STOP: deposits missing")
        REC["auctions"][k]["stopped"] = "deposits missing"
        save()
        return None
    return addr


def run_case(i, case):
    addr = setup_case(i, case)
    if not addr:
        return
    until(D - 30)
    aid, role, k = "1", f"r{i}", case["key"]
    last = {}
    prev = [None]

    def ruling_url(rid, alias=False):
        path = (case.get("rulings") or {}).get(rid, case.get("ruling") or {})["path"]
        return SITE + (path.replace(f"live/{TAG}/", f"live/{TAG}/x/../") if alias else path)

    def read(kind, minute, why, rid, sid):
        """The second reading of a pair (the same record, or the same decision) waits confirm_seconds + 60 s after the first came back."""
        at = D + 60 * minute + 7 * i
        what = (kind, rid if kind == "ruling" else "")
        if prev[0] == what:
            at = max(at, last[what] + C + 60)
        until(at)
        if kind == "record":
            e = step(k, role, addr, "read_record", [aid], why=why, sid=sid)
        else:
            e = step(k, role, addr, "read_ruling", [aid, ruling_url(rid)], why=why, sid=sid)
        last[what], prev[0] = e.get("done_at", time.time()), what

    n = {}
    for j, p in enumerate(case["plan"]):
        kind, minute, want = p[0], p[1], p[2]
        rid = p[3] if len(p) > 3 else "main"
        if kind == "settle":
            until(D + 60 * minute + 7 * i)
            if state_of(addr, aid) != "SETTLED" or find(f"{k}:p{j}"):
                step(k, role, addr, "settle", [aid], why="deadline", sid=f"{k}:p{j}")
            continue
        if kind == "alias":
            until(D + 60 * minute + 7 * i)
            step(k, role, addr, "read_ruling", [aid, ruling_url(rid, alias=True)], why="refused: the same decision under a '..' alias address",
                 sid=f"{k}:p{j}")
            continue
        label = f"{kind} reading" if kind == "record" else f"ruling reading ({rid})"
        n[label] = n.get(label, 0) + 1
        read(kind, minute, f"{label} {n[label]}", rid, f"{k}:p{j}")
        later_done = any(find(f"{k}:p{j2}") for j2 in range(j + 1, len(case["plan"])))  # resumed past this step: no spare for it now
        if want and not later_done:
            for spare in (1, 2):
                st = state_of(addr, aid)
                if st == want or st == "SETTLED":
                    if not find(f"{k}:p{j}-spare{spare}"):
                        break
                read(kind, minute, f"spare {label} {spare}: not yet {want} ({st})", rid, f"{k}:p{j}-spare{spare}")
    if state_of(addr, aid) != "SETTLED" or find(f"{k}:final-settle"):
        until(D + 125 * 60)
        step(k, f"c{i}", addr, "settle", [aid], why="final settle", sid=f"{k}:final-settle")
    for who in (f"c{i}", f"b{i}a", f"b{i}b"):
        if int(S.view(addr, "get_claimable", [REC["accounts"][who]])) > 0 or find(f"{k}:withdraw-{who}"):
            step(k, who, addr, "withdraw", [0], why="withdraw everything credited", sid=f"{k}:withdraw-{who}")


def check():
    out, ok = {}, True
    for case in PLAN["cases"]:
        k = case["key"]
        addr = (REC["contracts"].get(k) or {}).get("address")
        if not addr or k not in REC["auctions"] or REC["auctions"][k].get("stopped"):
            out[k] = {"pass": False, "got": {"state": "NOT RUN"}, "want": {}}
            ok = False
            continue
        a = S.view(addr, "get_auction", ["1"])
        dep = int(a["terms"]["deposit"])
        x = case["expect"]
        want = {"state": "SETTLED", "reason": x["reason"], "to_creditor": dep * len(x["to_creditor"]),
                "refunded": dep * (2 - len(x["to_creditor"])), "held": 0}
        got = {"state": a["state"], "reason": a["settled_reason"], "to_creditor": int(a["money"]["to_creditor"]),
               "refunded": int(a["money"]["refunded"]), "held": int(a["money"]["held"])}
        money = {"totals": S.view(addr, "totals", []), "balance": str(S.balance(addr))}
        out[k] = {"pass": got == want, "got": got, "want": want, "winner": a["winner"], "readings": a["readings"], "hold": a.get("hold"),
                  "log": a["log"], "contract": addr, **money}
        ok &= got == want
        log(f"[{k}] {'PASS' if got == want else 'FAIL'} {got['state']} '{got['reason']}' balance {money['balance']}")
    return ok, out


def main():
    roles = [r for i in range(len(PLAN["cases"])) for r in (f"c{i}", f"b{i}a", f"b{i}b", f"r{i}")]
    if RESUMED:
        for r in roles:
            S.load_account(f"ad-v2-{TAG}", r)
        REC.setdefault("restarts", []).append({"utc": utc(), "dubai": dubai()})
        log(f"resumed: {len(REC['steps'])} steps in the record")
    else:
        REC["accounts"] = S.make_accounts(f"ad-v2-{TAG}", roles, fund=40)
        REC["started_utc"], REC["started_dubai"] = utc(), dubai()
    save()
    th = [threading.Thread(target=run_case, args=(i, case)) for i, case in enumerate(PLAN["cases"])]
    [x.start() for x in th]
    [x.join() for x in th]
    ok, cases = check()
    REC["final"] = {"all_pass": ok, "cases": cases, "finished_utc": utc(), "finished_dubai": dubai()}
    save()
    log(f"{'ALL CASES PASS' if ok else 'SOME CASES FAIL'}")


if __name__ == "__main__":
    main()
