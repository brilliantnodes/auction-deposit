#!/usr/bin/env python3
"""Check a Try it click-through against the chain.

    /home/claude/live-venv/bin/python tools/try_browser_check.py LOG.json OUT.json

LOG.json is what the page showed during a click-through in a real browser:
the three temporary accounts, the auction number, and for every step the label,
the transaction hash and the page's note (copied from the page; nothing was
sent from here). This script reads every transaction back from GenLayer
Studio (status, sender, contract, the decoded result) and the auction's final
state and money, and writes them next to the page's own words. Read only:
it sends nothing.
"""
import json
import sys
import time
from datetime import datetime, timezone, timedelta

sys.path.insert(0, "/home/claude/auction-deposit/tools")
import studio as S  # noqa: E402  (result decoding only)
from genlayer_py import create_account, create_client  # noqa: E402
from genlayer_py.chains import studionet  # noqa: E402

c = create_client(chain=studionet, account=create_account())  # an unfunded account, for views only


def dub(t):
    return (datetime.fromtimestamp(t, timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")


def retry(f):
    for i in range(8):
        try:
            return f()
        except Exception:
            if i == 7:
                raise
            time.sleep(8)


def main() -> None:
    log = json.load(open(sys.argv[1], encoding="utf-8"))
    addr = log["contract"]
    out = {"contract": addr, "auction": log["auction"], "story": log["story"], "page": log.get("page"), "accounts": log["accounts"], "steps": []}
    who = {v.lower(): k for k, v in log["accounts"].items()}
    for e in log["steps"]:
        t = retry(lambda: S._tx(c, e["hash"]))
        r = S.result(t)
        res = r["result"]
        out["steps"].append({
            "page_label": e["what"], "page_note": e["note"], "page_time_dubai": dub(e["t"]), "tx": e["hash"],
            "from": who.get(str(t.get("from_address", "")).lower(), t.get("from_address")),
            "to_contract": str(t.get("to_address", "")).lower() == addr.lower(),
            "status": r["status"], "execution": r["execution"],
            "result": {k: res.get(k) for k in ("ok", "ruling", "effect", "why", "amount", "error") if k in res} if isinstance(res, dict) else res,
        })
    a = retry(lambda: c.read_contract(address=addr, function_name="get_auction", args=[str(log["auction"])]))
    out["final"] = {
        "state": a["state"], "reason": a["settled_reason"], "money": a["money"],
        "claimable": {k: retry(lambda v=v: c.read_contract(address=addr, function_name="get_claimable", args=[v])) for k, v in log["accounts"].items()},
        "contract_log": a.get("log"), "read_at_dubai": dub(time.time()),
    }
    open(sys.argv[2], "w", encoding="utf-8").write(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n")
    for s in out["steps"]:
        print(s["page_time_dubai"], s["from"], s["status"], s["execution"], s["page_label"], "|", json.dumps(s["result"], ensure_ascii=False, default=str)[:160])
    print("FINAL", json.dumps({k: out["final"][k] for k in ("state", "reason", "money", "claimable")}, default=str))


if __name__ == "__main__":
    main()
