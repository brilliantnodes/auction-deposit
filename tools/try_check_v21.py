"""One Try it v2 story ("suspension") on the v2.1 visitor contract, sent by a script with the page's own terms (web/src/main.js),
not clicked in a browser: open, two deposits, the court's decision read twice by its date, withdrawals.

    LIVE_KEY_DIR=/home/claude/ic-keys-auctiondeposit /home/claude/live-venv/bin/python tools/try_check_v21.py suspension <out json>

Record of 8 Dec 2026: examples/try/script-v21-suspension.json. Throwaway keys are kept outside the repo, never printed.
Fictional; test GEN only."""
import json, sys, time
from datetime import datetime, timezone, timedelta
sys.path.insert(0, "/home/claude/auction-deposit/tools")
import studio as S
import make_rulings as MR
ADDR = "0xD6625C6a692A2158cc2aFCcEAD64C7C2AD010262"
SITE = "https://brilliantnodes.github.io/auction-deposit"
STORY, OUT = sys.argv[1], sys.argv[2]
ST = {"suspension": ("S", "009991809101/0/1", "Διαμέρισμα Α1, οδός Μαργαρίτας 7, Βελμόρα")}[STORY]
G, CONFIRM, BAL, REFUND, HOLD, LONG = 10**18, 120, 15 * 60, 40 * 60, 300, 1200
REC = {"contract": ADDR, "story": STORY, "steps": []}
def dub(t=None): return (datetime.fromtimestamp(t or time.time(), timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")
def save(): open(OUT, "w").write(json.dumps(REC, indent=1, ensure_ascii=False, default=str))
def step(role, fn, args, value=0, why=""):
    t0 = time.time()
    tx, res = S.send(role, ADDR, fn, args, value)
    r = res.get("result")
    e = {"fn": fn, "why": why, "tx": tx, "sent_dubai": dub(t0), "status": res.get("status"), "execution": res.get("execution"),
         "result": {k: r.get(k) for k in ("ok", "ruling", "effect", "why", "amount") if isinstance(r, dict) and k in r} if isinstance(r, dict) else r,
         "state": (r.get("auction") or {}).get("state") if isinstance(r, dict) and isinstance(r.get("auction"), dict) else None}
    REC["steps"].append(e); save(); print(json.dumps(e, ensure_ascii=False)[:300], flush=True)
    return e
now = int(time.time()); d = (now // 900 + 1) * 900
if d - now < 360: d += 900
aid = f"TRY2-{ST[0]}-" + datetime.fromtimestamp(d, timezone.utc).strftime("%y%m%d%H%M")
REC.update({"auction_id": aid, "deposits_close": d, "deposits_close_dubai": dub(d)})
acc = S.make_accounts("ad-try-check-v21", ["creditor", "b1", "b2", "reader"], fund=5)
REC["accounts"] = acc; save()
rec_url = f"{SITE}/record/try2/{STORY}/{aid.lower()}.html"
rul_url = f"{SITE}/rulings/try2/{STORY}-{MR.greek_day(d)}.html"
REC["record_url"], REC["ruling_url"] = rec_url, rul_url
e = step("creditor", "open_auction", [aid, ST[2], rec_url, G, CONFIRM, d, BAL, d + REFUND, ST[1], 100, HOLD, LONG, "registration"], why="open, the page's terms")
aidx, a = None, None
for i in range(int(S.view(ADDR, "totals", [])["auctions"]), 0, -1):
    x = S.view(ADDR, "get_auction", [str(i)])
    if x["terms"]["auction_id"] == aid and x["creditor"].lower() == acc["creditor"].lower():
        aidx, a = str(i), x; break
REC["auction"] = aidx; save()
step("b1", "deposit", [aidx, "B-201", a["digest"]], G, "deposit B-201")
step("b2", "deposit", [aidx, "B-202", a["digest"]], G, "deposit B-202")
S.until(d + 20)
e1 = step("reader", "read_ruling", [aidx, rul_url], why="decision reading 1")
S.until(time.time() + CONFIRM + 30)
e2 = step("reader", "read_ruling", [aidx, rul_url], why="decision reading 2")
for k in range(2):
    if S.view(ADDR, "get_auction", [aidx])["state"] == "SETTLED": break
    S.until(time.time() + CONFIRM + 10)
    step("reader", "read_ruling", [aidx, rul_url], why=f"spare decision reading {k + 1}")
a = S.view(ADDR, "get_auction", [aidx])
for r in ("b1", "b2"):
    if int(S.view(ADDR, "get_claimable", [acc[r]])) > 0:
        step(r, "withdraw", [0], why="withdraw")
a = S.view(ADDR, "get_auction", [aidx])
REC["final"] = {"state": a["state"], "reason": a["settled_reason"], "money": a["money"], "totals": S.view(ADDR, "totals", []),
                "claimable": {r: S.view(ADDR, "get_claimable", [acc[r]]) for r in ("creditor", "b1", "b2")}, "at_dubai": dub()}
save(); print("FINAL", json.dumps(REC["final"]))
