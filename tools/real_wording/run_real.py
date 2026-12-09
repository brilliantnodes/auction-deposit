#!/usr/bin/env python3
"""Run the real-wording set once on v2.1 (GenLayer Studio), with the ruling probe.

    LIVE_KEY_DIR=/home/claude/ic-keys-auctiondeposit /home/claude/live-venv/bin/python tools/real_wording/run_real.py <tag> [--set2]

The probe (tools/probes/ruling_probe.py) is v2.1's own source with one extra
write that runs read_ruling()'s leader and validator code on one address and
returns the agreed reading and the effect v2.1 derives for the given terms.
Each decision is read exactly once, with its own terms from expected.json
(this property's KAEK, an auction code, the share, deposits closing at noon
on the auction day, Greek time). Nothing is resent: a reading that times out
or is refused counts as a miss. Writes examples/probes/real-wording-<tag>.json
as it goes; score it with tools/real_wording/compare.py. With --set2 it reads
the second set (eval/real-wording-2, pages docs/rulings/real2) and writes
examples/probes/real-wording-2-<tag>.json; score it with compare2.py.
"""
import calendar
import hashlib
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import studio as S  # noqa: E402
from studio import log, utc  # noqa: E402

PROBE = ROOT / "tools" / "probes" / "ruling_probe.py"
SET = ROOT / "eval" / "real-wording"
SITE = "https://brilliantnodes.github.io/auction-deposit/rulings/real/"
LOCK = threading.Lock()


def dubai(ts=None):
    return (datetime.fromtimestamp(ts if ts is not None else time.time(), timezone.utc) + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")


def noon_utc(day: str) -> int:
    y, m, d = (int(x) for x in day.split("-"))
    return calendar.timegm((y, m, d, 10, 0, 0))  # 12:00 or 13:00 in Athens: the same Greek day


def main() -> None:
    global SET, SITE
    tag = sys.argv[1]
    pages, name = "real", "real-wording"
    if "--set2" in sys.argv:
        SET, SITE, pages, name = ROOT / "eval" / "real-wording-2", SITE.replace("/real/", "/real2/"), "real2", "real-wording-2"
    exp = json.loads((SET / "expected.json").read_text(encoding="utf-8"))["readings"]
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    rec_path = ROOT / "examples" / "probes" / f"{name}-{tag}.json"
    rec = {"tag": tag, "net": "studio", "probe_sha256": h(PROBE), "v2_sha256": h(ROOT / "contracts" / "auction_deposit_v2.py"),
           "frozen_sha256": h(SET / "FROZEN.json"), "frozen2_sha256": h(SET / "FROZEN-2.json"),
           "pages_sha256": {k: h(ROOT / "docs" / "rulings" / pages / f"{k}.html") for k in exp}, "site": SITE,
           "started_utc": utc(), "started_dubai": dubai(), "contracts": [], "readings": {}}

    def flush():
        with LOCK:
            rec_path.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str), encoding="utf-8")

    flush()
    ids = sorted(exp)
    groups = [ids[0:5], ids[5:10]]
    S.make_accounts(f"{name}-{tag}", [f"p{i}" for i in range(len(groups))], fund=100)

    def run_group(ig):
        i, ks = ig
        role = f"p{i}"
        tx, addr, res = S._backoff(lambda: S.deploy(role, PROBE.read_text(), [json.dumps(["brilliantnodes.github.io"])]), "deploy")
        with LOCK:
            rec["contracts"].append({"group": i, "address": addr, "deploy_tx": tx, "status": res.get("status"), "execution": res.get("execution")})
        flush()
        log(f"[g{i}] probe at {addr} ({res.get('status')} {res.get('execution')})")
        if res.get("execution") != "SUCCESS":
            return
        for k in ks:
            t = exp[k]["terms"]
            args = [k, SITE + f"{k}.html", t["kaek"], t["auction_id"], t["share_percent"], noon_utc(t["auction_day"])]
            t0 = time.time()
            try:
                tx, res = S.send(role, addr, "probe", args)
            except Exception as e:  # not resent: the protocol is one reading per decision
                tx, res = None, {"status": "SEND_FAILED", "error": str(e)[:300]}
            out = res.get("result") if isinstance(res.get("result"), dict) else {}
            agreed = res.get("status") in ("ACCEPTED", "FINALIZED")
            row = {"id": k, "tx": tx, "args": args, "status": res.get("status"), "execution": res.get("execution"),
                   "ruling": (out.get("reading") or {}) if agreed else {"kind": "NO_READING", "reason": f"NO_AGREED_READING_{res.get('status')}"},
                   "effect": out.get("effect") if agreed else "NONE", "why": out.get("why"), "votes": res.get("votes") or {},
                   "seconds": round(time.time() - t0), "at_utc": utc(), "at_dubai": dubai(), "contract": addr, "error": res.get("error")}
            with LOCK:
                rec["readings"][k] = row
            flush()
            log(f"[g{i} {k}] {row['status']} {json.dumps(row['ruling'], ensure_ascii=False)} effect={row['effect']}")

    with ThreadPoolExecutor(max_workers=len(groups)) as ex:
        list(ex.map(run_group, enumerate(groups)))
    rec["finished_utc"], rec["finished_dubai"] = utc(), dubai()
    flush()
    log("done")


if __name__ == "__main__":
    main()
