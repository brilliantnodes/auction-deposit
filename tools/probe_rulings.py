#!/usr/bin/env python3
"""The day-1 gate: run every fictional ruling through GenLayer Studio's
validators with the ruling probe (v2's own reading code), and score the agreed
readings against the expected structured readings.

    LIVE_KEY_DIR=/home/claude/ic-keys-auctiondeposit /home/claude/live-venv/bin/python tools/probe_rulings.py <tag> [--rounds 2] [--group 7] [--set heldout]

--set heldout reads the 25 held-out rulings (examples/rulings/heldout.json,
written after the audit of 7 Dec 2026) instead of the first 26. From run g3
on, the reading has one more field, the auction date (read only when the
decision names no auction code), and the probe is given the escrow's
deposits_close so that code can match that date.

Pre-registered before the run (README, "The day-1 gate"): the gate passes if
at least 90% of the readings Studio returns are exactly the expected reading
(outcome, type, conditional, scope, share, KAEK, auction code). Accuracy is
measured against the known answer, not only agreement between validators: a
reading the validators did not agree on, or agreed on wrongly, counts as a
miss. Effect accuracy (what would move money) is reported beside it.

Writes examples/probes/ruling-probe-<tag>.json as it goes (hash, status,
decoded result, validator votes, Dubai and UTC times).
"""
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio as S  # noqa: E402
from studio import log, utc  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "tools" / "probes" / "ruling_probe.py"
SITE = "https://brilliantnodes.github.io/auction-deposit/"
LOCK = threading.Lock()
FIELDS = ("outcome", "type", "conditional", "scope", "share", "kaek", "auction", "date")


def dubai(ts=None):
    return (datetime.fromtimestamp(ts if ts is not None else time.time(), timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")


def votes_of(v) -> dict:
    out = {"agree": 0, "disagree": 0, "timeout": 0, "other": 0}
    for _addr, x in (v or {}).items():
        x = str(x).lower()
        k = "agree" if x == "agree" else ("disagree" if x == "disagree" else ("timeout" if "timeout" in x else "other"))
        out[k] += 1
    return out


def main():
    args = sys.argv[1:]
    tag = args[0]
    rounds = int(args[args.index("--rounds") + 1]) if "--rounds" in args else 1
    group = int(args[args.index("--group") + 1]) if "--group" in args else 7
    set_name = "heldout.json" if "--set" in args and args[args.index("--set") + 1] == "heldout" else "rulings.json"
    SET = json.loads((ROOT / "examples" / "rulings" / set_name).read_text())
    rulings = SET["rulings"]
    rec_path = ROOT / "examples" / "probes" / f"ruling-probe-{tag}.json"
    rec = {"tag": tag, "net": "studio", "probe_sha256": hashlib.sha256(PROBE.read_bytes()).hexdigest(),
           "v2_sha256": hashlib.sha256((ROOT / "contracts" / "auction_deposit_v2.py").read_bytes()).hexdigest(),
           "set": set_name, "set_sha256": hashlib.sha256((ROOT / "examples" / "rulings" / set_name).read_bytes()).hexdigest(),
           "terms": SET["terms"], "started_utc": utc(), "started_dubai": dubai(), "contracts": [], "rows": []}

    def flush():
        with LOCK:
            rec_path.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str))

    flush()
    groups = [rulings[i:i + group] for i in range(0, len(rulings), group)]
    S.make_accounts(f"ruling-probe-{tag}", [f"p{i}" for i in range(len(groups))], fund=100)

    def run_group(ig):
        i, rs = ig
        role = f"p{i}"
        code = PROBE.read_text()
        tx, addr, res = S._backoff(lambda: S.deploy(role, code, [json.dumps(["brilliantnodes.github.io"])]), "deploy")
        with LOCK:
            rec["contracts"].append({"group": i, "address": addr, "deploy_tx": tx, "status": res.get("status"), "execution": res.get("execution")})
        flush()
        log(f"[g{i}] probe deployed at {addr} ({res.get('status')} {res.get('execution')})")
        if res.get("execution") != "SUCCESS":
            return
        for rnd in range(1, rounds + 1):
            for r in rs:
                key = f"{r['id']}-{rnd}"
                t0 = time.time()
                try:
                    tx, res = S.send(role, addr, "probe", [key, SITE + r["path"], SET["terms"]["kaek"], SET["terms"]["auction_id"], SET["terms"]["share_percent"], SET["terms"]["deposits_close"]])
                except Exception as e:
                    tx, res = None, {"status": "SEND_FAILED", "error": str(e)[:200]}
                out = res.get("result") if isinstance(res.get("result"), dict) else {}
                reading = out.get("reading") or {}
                agreed = res.get("status") in ("ACCEPTED", "FINALIZED")  # a timed-out or cancelled transaction has no agreed reading: a miss
                exact = agreed and reading.get("kind") == "READ" and all(reading.get(k) == r["expect"][k] for k in FIELDS)
                row = {"id": r["id"], "round": rnd, "tx": tx, "status": res.get("status"), "execution": res.get("execution"),
                       "reading": reading, "effect": out.get("effect"), "why": out.get("why"), "expected": r["expect"],
                       "expected_effect": r["effect"], "exact": exact, "effect_right": agreed and out.get("effect") == r["effect"],
                       "votes": res.get("votes") or {}, "vote_counts": votes_of(res.get("votes")), "seconds": round(time.time() - t0),
                       "at_utc": utc(), "at_dubai": dubai(), "contract": addr}
                with LOCK:
                    rec["rows"].append(row)
                flush()
                log(f"[g{i} {key}] {row['status']} exact={exact} effect={row['effect']} (want {r['effect']}) votes={row['vote_counts']}")

    with ThreadPoolExecutor(max_workers=len(groups)) as ex:
        list(ex.map(run_group, enumerate(groups)))
    rows = rec["rows"]
    n = len(rows)
    rec["summary"] = {"readings": n, "exact": sum(r["exact"] for r in rows), "effect_right": sum(bool(r["effect_right"]) for r in rows),
                      "gate_pct": round(100 * sum(r["exact"] for r in rows) / n, 1) if n else 0,
                      "gate_pass": bool(n) and sum(r["exact"] for r in rows) >= 0.9 * n}
    rec["finished_utc"], rec["finished_dubai"] = utc(), dubai()
    flush()
    log(f"SUMMARY {rec['summary']}")


if __name__ == "__main__":
    main()
