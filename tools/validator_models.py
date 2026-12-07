#!/usr/bin/env python3
"""Which AI models voted on our Studio transactions.

    python3 tools/validator_models.py [--fetch] <record.json> ...

--fetch saves GenLayer Studio's current validator list (address, provider,
model; a read-only call, no key) to examples/probes/studio-validators.json.
Then, for every transaction in the given records (probe runs and live runs),
each validator's vote is mapped to its model and counted: agree, disagree,
or idle (selected but not voting, or not in the committee). Studio rotates a
small committee per transaction (one leader and a few validators), so only
some models vote on each one. The list is Studio's at the time of --fetch;
a validator that changed model in between would be counted under its new one.
"""
import json
import sys
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "examples" / "probes" / "studio-validators.json"
RPC = "https://studio.genlayer.com/api"


def fetch():
    req = urllib.request.Request(RPC, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "sim_getAllValidators", "params": []}).encode(),
                                 headers={"content-type": "application/json", "user-agent": "curl/8"})
    vals = json.loads(urllib.request.urlopen(req, timeout=30).read())["result"]
    out = {"fetched_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "source": "sim_getAllValidators on GenLayer Studio (read-only)",
           "validators": [{"address": v["address"], "provider": v.get("provider"), "model": v.get("model")} for v in vals]}
    SNAP.write_text(json.dumps(out, indent=1))
    return out


def rows_of(rec):
    for r in rec.get("rows", []):
        yield r.get("votes") or {}
    for s in rec.get("steps", []):
        if s.get("fn") in ("read_record", "read_ruling"):
            yield s.get("votes") or {}


def summary(paths):
    snap = json.loads(SNAP.read_text())
    model = {v["address"].lower(): v["model"] for v in snap["validators"]}
    per = defaultdict(Counter)
    for p in paths:
        rec = json.loads(Path(p).read_text())
        for votes in rows_of(rec):
            for addr, v in votes.items():
                v = str(v).lower()
                per[model.get(addr.lower(), "unknown (not in the current list)")]["agree" if v == "agree" else "disagree" if v == "disagree" else "idle"] += 1
    return {m: dict(c) for m, c in sorted(per.items(), key=lambda x: -sum(x[1].values()))}


def main():
    args = sys.argv[1:]
    if "--fetch" in args:
        args.remove("--fetch")
        fetch()
    print(json.dumps(summary(args), indent=1))


if __name__ == "__main__":
    main()
