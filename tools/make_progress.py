#!/usr/bin/env python3
"""Write PROGRESS.md (the v2 milestone's log) from the repository's records.

    python3 tools/make_progress.py

Every transaction hash, status and time below the narrative comes from
examples/probes/ruling-probe-*.json, examples/live-studio-v2-*.json and
examples/aborted/; nothing is typed by hand. Times are Dubai (UTC+4).
"""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPL = "https://explorer-studio.genlayer.com"


def dubai_of(utc_s: str) -> str:
    try:
        t = datetime.strptime(utc_s[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return (t + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return utc_s


def tx(h):
    return f"[`{h[:12]}…`]({EXPL}/tx/{h})" if h else "–"


def votes(v):
    c = {"agree": 0, "disagree": 0, "timeout": 0, "idle": 0}
    for x in (v or {}).values():
        x = str(x).lower()
        c["agree" if x == "agree" else "disagree" if x == "disagree" else "timeout" if "timeout" in x else "idle"] += 1
    return f'{c["agree"]} agree / {c["disagree"]} disagree' + (f' / {c["timeout"]} timeout' if c["timeout"] else "")


def what(s):
    r = s.get("result") or {}
    if not isinstance(r, dict):
        return str(r or "")[:80]
    out = ""
    if r.get("reading"):
        x = r["reading"]
        out = " ".join(str(v) for v in (x.get("status"), x.get("winner"), x.get("balance"), x.get("registration"), x.get("objection")) if v) if x.get("kind") == "READ" else x.get("reason", "")
    elif r.get("ruling"):
        x = r["ruling"]
        out = (f'{x["outcome"]} {x["type"]}{" conditional" if x["conditional"] else ""} {x["scope"]} {x["share"]}% KAEK {x["kaek"] or "-"} → {r.get("effect")}'
               if x.get("kind") == "READ" else x.get("reason", ""))
    elif r.get("error"):
        out = r["error"]
    elif "amount" in r:
        out = f'{r["amount"]} wei withdrawn'
    if r.get("state"):
        out += f' · {r["state"]}'
    return out.replace("|", "/")


# a case that ended as planned without testing what it was for (third audit, 8 Dec 2026: F1)
ROW_NOTES = {("v2d", "old-ruling"): " (money and end reason; its decision was not read in this run, see run v2d-old)"}


def main():
    lines = ["# AuctionDeposit: progress log", "",
             "Times are Dubai time (UTC+4). Every transaction hash links to GenLayer Studio's explorer. Every auction, property, land-registry code, court decision and party is fictional; only test GEN moved. Not legal advice.", "",
             "## v2 milestone: the ruling moves the deposit (week of Mon 7 Dec 2026)", ""]
    lines += [x for x in (ROOT / "tools" / "progress_notes.txt").read_text().splitlines()] + [""]

    mut = ROOT / "examples" / "mutation-v2.log"
    if mut.exists():
        m = re.search(r"\d+ of \d+ mutants caught.*", mut.read_text())
        if m:
            lines += [f"**Mutation check (v2):** {m.group(0)}; full output in `examples/mutation-v2.log`.", ""]

    for p in sorted((ROOT / "examples" / "probes").glob("ruling-probe-*.json")):
        d = json.loads(p.read_text())
        s = d.get("summary") or {}
        kind = ("Held-out re-check on contract v2.1 (after the third audit), run" if d.get("set") == "heldout.json" and d["tag"] >= "h5" else
                "Held-out re-check on the contract after the second audit, run" if d.get("set") == "heldout.json" and d["tag"] not in ("h1", "h2") else
                "Held-out probe run" if d.get("set") == "heldout.json" else
                "Probe run (first 26 decisions, AI instructions without the trap words)" if d.get("set") == "rulings.json" else "Day-1 gate, probe run")
        lines += [f"## {kind} {d['tag']} ({dubai_of(d['started_utc'])} to {dubai_of(d.get('finished_utc', ''))} Dubai)", "",
                  f"Record: `examples/probes/{p.name}`. Probe built from v2 source sha256 `{d['v2_sha256'][:16]}…`; ruling set sha256 `{d['set_sha256'][:16]}…`. " +
                  (f"Agreed readings: {s['agreed']} of {s['readings']} (a transaction that timed out or was cancelled has no agreed reading and counts as a miss). " if "agreed" in s else "") +
                  f"Result: **{s.get('exact')} of {s.get('readings')} readings exactly the expected structured reading ({s.get('gate_pct')}%"
                  + ("" if d.get("stopped") else f"; gate 90%: {'passed' if s.get('gate_pass') else 'not passed'}") + f")**; money effect right in {s.get('effect_right')} of {s.get('readings')}." + (f" **Stopped:** {d['stopped']}" if d.get("stopped") else ""), "",
                  "Probe contracts: " + ", ".join(f"[`{c['address'][:10]}…`]({EXPL}/address/{c['address']}) (deploy {tx(c['deploy_tx'])})" for c in d["contracts"]), "",
                  "| Dubai | Ruling | Round | Tx | Status | Exactly right | Effect | Validators |", "|---|---|---|---|---|---|---|---|"]
        for r in sorted(d["rows"], key=lambda x: (x["id"], x["round"])):
            lines.append(f'| {r["at_dubai"][11:]} | {r["id"]} | {r["round"]} | {tx(r["tx"])} | {r["status"]} | {"yes" if r["exact"] else "**no**"} | {r.get("effect")} | {votes(r["votes"])} |')
        lines.append("")

    order = ["v2b", "v2c", "v2d", "v2d-old", "v2e"]
    for p in sorted((ROOT / "examples").glob("live-studio-v2-*.json"), key=lambda q: (order + [q.stem]).index(q.stem[len("live-studio-v2-"):]) if q.stem[len("live-studio-v2-"):] in order else 99):
        d = json.loads(p.read_text())
        fin = d.get("final") or {}
        res = fin.get("cases", {})
        lines += [f"## Live run {d['tag']} on GenLayer Studio (from {d.get('started_dubai', '')} Dubai)", "",
                  f"Record: `examples/{p.name}`; plan and pages: `examples/cases_v2-{d['tag']}.json`, `docs/live/{d['tag']}/`. Contract source sha256 `{d['code_sha256'][:16]}…`. "
                  f"Deposits closed (D) at {(datetime.fromtimestamp(d['deposits_close'], timezone.utc) + timedelta(hours=4)).strftime('%Y-%m-%d %H:%M')} Dubai."
                  + (f" Note: {fin['note']}" if fin.get("note") else ""), "",
                  "| Case | Contract | Deploy | Outcome | As planned | Contract balance at the end |", "|---|---|---|---|---|---|"]
        for k, c in d["contracts"].items():
            r = res.get(k, {})
            lines.append(f'| {k} | [`{(c.get("address") or "")[:10]}…`]({EXPL}/address/{c.get("address")}) | {tx(c.get("deploy_tx"))} | {(r.get("got") or {}).get("reason", "")} | '
                         f'{("yes" + ROW_NOTES.get((d["tag"], k), "")) if r.get("pass") else ("**no**" if r else "running")} | {r.get("balance_after_reconcile", r.get("balance", ""))} |')
        lines += ["", "| Sent (Dubai) | Case | Call | Why | Tx | Status | Result |", "|---|---|---|---|---|---|---|"]
        for s in sorted(d["steps"], key=lambda x: x.get("sent_utc", "")):
            lines.append(f'| {s.get("sent_dubai", "")[11:]} | {s["case"]} | `{s["fn"]}` | {s.get("why", "")} | {tx(s.get("tx"))} | {s.get("status")} / {s.get("execution")} | {what(s)} |')
        lines.append("")

    for p in sorted((ROOT / "examples" / "aborted").glob("*.json")):
        d = json.loads(p.read_text())
        lines += [f"## Stopped run {d['tag']} (kept for the record)", "",
                  f"Record: `examples/aborted/{p.name}`. Contract [`{d['contract']['address'][:10]}…`]({EXPL}/address/{d['contract']['address']}) (deploy {tx(d['contract']['deploy_tx'])}). "
                  "Stopped before any deposit: the third `open_auction` stayed PENDING on Studio for more than ten minutes, and every later transaction on the shared contract would have queued behind it. "
                  "Run v2b gives each case its own contract instead.", "",
                  "| Logged (UTC) | Case | Call | Tx | Status |", "|---|---|---|---|---|"]
        for s in d["steps"]:
            lines.append(f'| {s.get("sent_utc", s.get("at", ""))} | {s["case"]} | `{s["fn"]}` | {tx(s.get("tx"))} | {s.get("status")} / {s.get("execution")} |')
        lines.append("")
    lines += ["## Before v2", "", "v1 and v1.1 (accepted 23 Nov 2026): live runs s1 (Studio) and b1 (Bradbury), the Try it page and the article; see the README.", "", "---", "Built by Brilliant Nodes on GenLayer."]
    (ROOT / "PROGRESS.md").write_text("\n".join(lines) + "\n")
    print("PROGRESS.md written")


if __name__ == "__main__":
    main()
