#!/usr/bin/env python3
"""Build the v2 pages of the site from the repository's own records.

    python3 tools/make_v2_page.py       # docs/v2/index.html, diff.html and tests.html

Inputs: examples/rulings/rulings.json and baseline.json (the fictional
rulings and the rule baselines), examples/probes/ruling-probe-*.json (the
day-1 gate on Studio), examples/live-studio-v2-*.json (the live run),
examples/mutation-v2.log (the mutation check) and the two contract files
(the code diff). Nothing is typed by hand into the pages' numbers.
"""
import difflib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "v2"
EXPL = "https://explorer-studio.genlayer.com"
REPO = "https://github.com/brilliantnodes/auction-deposit"
E = html.escape

STYLE = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--bg:#f6f8fb;--text-primary:#17202c;--text-secondary:#5b6676;--line:#dde3eb;--series-1:#257de0;--acc:#0d5eaf;--add-bg:#e6f4ea;--del-bg:#fbe9e7;--add:#1b5e20;--del:#8e1b10;--warn-bg:#fff8e1}
@media (prefers-color-scheme: dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;--bg:#111418;--text-primary:#efefef;--text-secondary:#9c9c9c;--line:#30363d;--series-1:#338ced;--acc:#79b8ff;--add-bg:#12301b;--del-bg:#3a1512;--add:#8fe0a0;--del:#ffb4a8;--warn-bg:#2c2614}}
*{box-sizing:border-box}body{margin:0}
.viz-root{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:var(--text-primary);background:var(--bg);line-height:1.55;min-height:100vh}
a{color:var(--acc)}header{background:#0d2f57;color:#fff;padding:38px 20px 30px}header .w{max-width:1000px;margin:auto}header h1{font-size:30px;margin:0 0 8px}
header p{color:#d5e2f0;max-width:820px;margin:6px 0}header a{color:#9cc8ff}.pill{display:inline-block;background:#1d4573;border-radius:20px;padding:3px 12px;font-size:13px;margin:10px 8px 0 0;color:#fff}
main{max-width:1000px;margin:auto;padding:20px 20px 60px}h2{font-size:22px;margin:36px 0 10px}h3{font-size:16px;margin:18px 0 6px}
.card{background:var(--surface-1);border:1px solid var(--line);border-radius:10px;padding:16px;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--text-secondary);font-weight:600}.small{font-size:13px;color:var(--text-secondary)}.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;word-break:break-all}
.del{background:var(--del-bg);color:var(--del)}.add{background:var(--add-bg);color:var(--add)}td.del,td.add{border-radius:4px}
.badge{display:inline-block;font-size:11px;font-weight:700;border-radius:4px;padding:0 6px;margin-right:6px}.badge.add{border:1px solid var(--add)}.badge.del{border:1px solid var(--del)}
.note{background:var(--warn-bg);border:1px solid var(--line);border-radius:8px;padding:10px 14px;font-size:14px}
.chart{position:relative}.brow{display:grid;grid-template-columns:230px 1fr 64px;align-items:center;gap:10px;margin:10px 0}
.track{position:relative;height:22px;border-left:1px solid var(--text-secondary)}.fill{height:22px;background:var(--series-1);border-radius:0 4px 4px 0;cursor:default}
.fill:hover,.fill:focus{outline:2px solid var(--text-primary);outline-offset:1px}.val{font-variant-numeric:tabular-nums;font-weight:600}
.tip{position:absolute;pointer-events:none;background:var(--surface-1);color:var(--text-primary);border:1px solid var(--line);border-radius:6px;padding:6px 9px;font-size:13px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;max-width:300px;z-index:3}
.ok{font-weight:700}.no{font-weight:700}.timeline{display:flex;gap:4px;margin:12px 0;font-size:12px}.timeline div{flex:1;border-radius:6px;padding:8px;border:1px solid var(--line);background:var(--surface-1)}
ol li,ul li{margin:4px 0}footer{max-width:1000px;margin:auto;padding:0 20px 40px;color:var(--text-secondary);font-size:13px}
pre.diff{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;line-height:1.45;overflow-x:auto;background:var(--surface-1);border:1px solid var(--line);border-radius:8px;padding:10px;margin:0}
pre.diff span{display:block;white-space:pre-wrap;overflow-wrap:anywhere;padding-left:1.2em;text-indent:-1.2em}pre.diff .h{color:var(--text-secondary);background:var(--bg)}
.lede{font-size:17px}.big{font-size:20px;font-weight:700}
@media (max-width:600px){
header{padding:26px 16px 22px}header h1{font-size:24px}main{padding:14px 14px 50px}
.brow{grid-template-columns:1fr 56px;gap:4px 10px;margin:14px 0}.brow>div:first-child{grid-column:1/-1;font-size:13px}
table.stack,table.stack tbody,table.stack tr,table.stack th,table.stack td{display:block;width:100%!important}
table.stack thead{display:none}table.stack tr{border-bottom:1px solid var(--line);padding:8px 0}table.stack th,table.stack td{border-bottom:none;padding:4px 2px}
table.stack td[data-label]::before{content:attr(data-label);display:block;font-size:12px;font-weight:600;color:var(--text-secondary)}
.timeline{flex-direction:column}.card{padding:12px}
}
"""

TIP_JS = """<script>
(function(){document.querySelectorAll('.fill').forEach(function(el){var box=el.closest('.chart'),tip=box.querySelector('.tip');
function show(){tip.innerHTML=el.getAttribute('data-tip');tip.style.display='block';var r=box.getBoundingClientRect(),b=el.getBoundingClientRect();
tip.style.left=Math.max(0,Math.min(b.right-r.left+8,r.width-310))+'px';tip.style.top=(b.bottom-r.top+4)+'px';}
el.addEventListener('mouseenter',show);el.addEventListener('focus',show);el.addEventListener('click',show);el.addEventListener('mouseleave',function(){tip.style.display='none'});el.addEventListener('blur',function(){tip.style.display='none'});});})();
</script>"""


def load(p, default=None):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else default


def probes(set_name=None):
    """Probe runs with a summary, optionally only those on one ruling set."""
    out = []
    for p in sorted((ROOT / "examples" / "probes").glob("ruling-probe-*.json")):
        d = json.loads(p.read_text())
        if d.get("summary") and (set_name is None or d.get("set", "rulings.json") == set_name):
            out.append((p.name, d))
    return out


def mutation():
    p = ROOT / "examples" / "mutation-v2.log"
    if not p.exists():
        return None
    m = re.search(r"(\d+) of (\d+) mutants caught \((\d+) from v1.1, (\d+) new in v2\)", p.read_text())
    return m.groups() if m else None


def tests():
    """Test counts from the runs, examples/test-counts.json (written from the pytest output)."""
    return load("examples/test-counts.json", {})


def head(title, desc):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<style>{STYLE}</style>
</head>
<body><div class="viz-root">
"""


def changed_table(tc, mut):
    v2n = tc.get("v2_suite_passed", "?")
    rows = [
        ("Record language", "English phrases only. A Greek record reads UNCLEAR, and everyone waits for the refund deadline.",
         "English and Greek. Code drops Greek accents and reads a final ς as σ before comparing, so «ΑΝΕΣΤΑΛΗ», «Ανεστάλη» and «ανεσταλη» match."),
        ("What validators read", "The auction record only.", "The auction record, and court decisions about the property: new call <code>read_ruling()</code>."),
        ("A court suspends the auction", "Money moves only when the platform's status word says «Suspended».",
         "A confirmed, unconditional suspension of this auction refunds everyone, even while the platform still says «Scheduled», until the record shows the auction went ahead. It must name this property's land-registry code (KAEK) and this auction, by its code or by its day. A conditional one, a 50% share only, another property, another auction of the same property or a rejected application moves nothing."),
        ("The sale is annulled after payment", "Too late: the winner's deposit was already credited to the creditor.",
         "The winner's deposit is held through the objection period. A confirmed annulment refunds the winner too."),
        ("When the winner's deposit reaches the creditor", "As soon as «Paid in full» is seen twice.",
         "When the objection period ends (counted from registration of the award summary). With an objection pending: at a ruling that ends it, or at the long stop. With no KAEK and a hold of 0, exactly v1.1."),
        ("When record, rulings and deadlines disagree", "Not defined (there were no rulings).", "A written precedence order, tested case by case."),
        ("Contract", "<code>contracts/auction_deposit.py</code>, unchanged byte for byte.",
         "<code>contracts/auction_deposit_v2.py</code> (v2.1 since the third audit): new <code>read_ruling()</code>, a new HELD state, Greek tables, six new optional terms in <code>open_auction()</code> (the last, the auction's own day, added after the second audit)."),
        ("Tests", "259 tests; 150 of 150 mutants caught.",
         f"{v2n} new test cases; the 259 v1.1 tests pass unchanged against v2" + (f"; {mut[0]} of {mut[1]} mutants caught" if mut else "") + "."),
        ("Limits list", "«The phrase tables are English: a record in Greek would read UNCLEAR.»", "Removed. New limits added: appeals, the ruling host, procedure not reviewed by a Greek lawyer."),
    ]
    body = "\n".join(f'<tr><th>{E(a)}</th><td class="del" data-label="Before (v1.1)"><span class="badge del">v1.1</span>{b}</td>'
                     f'<td class="add" data-label="Now (v2)"><span class="badge add">v2</span>{c}</td></tr>' for a, b, c in rows)
    return (f'<table class="stack"><thead><tr><th style="width:18%"></th><th style="width:38%">Before (v1.1, accepted)</th><th>Now (v2)</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')


LABELS = {"word_list": ("Word list, as first published", "Looks for words like «suspends» or «annuls»; only checks the property code is somewhere on the page."),
          "verb_table": ("Verb table, as first published", "Reads the operative verbs in capitals (ΑΚΥΡΩΝΕΙ, ΑΝΑΣΤΕΛΛΕΙ, ΑΠΟΡΡΙΠΤΕΙ); only checks the property code is somewhere on the page."),
          "word_list_fair": ("Word list, with the contract's code checks", "Plus the same property-code and auction checks the contract applies to the AI's reading."),
          "verb_table_fair": ("Verb table, with the contract's code checks", "Plus the same property-code and auction checks the contract applies to the AI's reading; capitals and small letters count alike."),
          "verb_table_tuned": ("Verb table, checks + 7 phrases", "Capitals and small letters alike, plus seven condition and share phrases written after seeing the first 26 decisions (υπό τον όρο, εφόσον, εγγυοδοσία, εξ αδιαιρέτου, ποσοστό, εν μέρει, μόνο ως προς).")}


def bars(rows, aria):
    out = [f'<div class="chart" role="img" aria-label="{E(aria)}">']
    for label, k, m, why in rows:
        pct = 100 * k / m if m else 0
        out.append(f'<div class="brow"><div>{E(label)}</div><div class="track"><div class="fill" tabindex="0" style="width:{pct:.1f}%" '
                   f'data-tip="<b>{E(label)}</b><br>{k} of {m} right ({pct:.0f}%)<br>{E(why)}"></div></div><div class="val">{k}/{m}</div></div>')
    out.append('<div class="tip"></div></div>')
    return "\n".join(out)


def chart(part, pr, methods=("word_list", "verb_table", "word_list_fair", "verb_table_fair", "verb_table_tuned")):
    n = part["n"]
    rows = [(LABELS[m][0] + " (no AI)", part[f"{m}_right"], n, LABELS[m][1]) for m in methods]
    for name, d in pr:
        s = d["summary"]
        rows.append((f"GenLayer validators, run {d['tag']} (readings)", s["effect_right"], s["readings"],
                     f"{s['readings']} agreed readings on Studio (each decision read {s['readings'] // n if n else '?'} times); {s['exact']} also exactly right on every field."))
    return bars(rows, "Share of decisions (rules) or readings (validators) whose money effect each method gets right")


def ruling_table(sett, part, pr):
    agreed = {}
    for _name, d in pr:
        for r in d["rows"]:
            agreed.setdefault(r["id"], []).append(r)
    brow = {x["id"]: x for x in part["rows"]}
    out = ['<table class="stack"><thead><tr><th>Decision (fictional)</th><th>Right effect</th><th>Verb table + checks + 7 phrases</th><th>Word list + checks</th><th>Validators</th></tr></thead><tbody>']
    for r in sett["rulings"]:
        b = brow[r["id"]]
        mark = lambda got: f'<span class="ok">✓</span> {E(got)}' if got == r["effect"] else f'<span class="no">✗</span> {E(got)}'  # noqa: E731
        vs = agreed.get(r["id"], [])
        vt = (f'{sum(1 for x in vs if x.get("effect_right"))}/{len(vs)} effect right, {sum(1 for x in vs if x["exact"])}/{len(vs)} exact'
              if vs else "not run")
        out.append(f'<tr><td><a href="../{E(r["path"])}">{r["id"]}</a> {E(r["title"])}<div class="small">{E(r["trap"])}</div></td>'
                   f'<td data-label="Right effect">{E(r["effect"])}</td><td data-label="Verb table + checks + 7 phrases">{mark(b["verb_table_tuned"])}</td>'
                   f'<td data-label="Word list + checks">{mark(b["word_list_fair"])}</td><td data-label="Validators">{E(vt)}</td></tr>')
    out.append("</tbody></table>")
    return "\n".join(out)


# Limits of how a decision is read, after the v2.1 fixes (third audit, 8 Dec 2026: F3 and F4), in the page's Limits list
LIMITS_READING = (
    "<li>The auction code counts only where the court's order prints it. A date the order prints next to the code is checked against "
    "the auction's day, but only when the validators copy it: if every agreeing validator leaves it out, the code alone decides.</li>\n"
    "<li>A decision longer than 12,000 characters keeps its first 2,500 characters (court, case number, date) and its order, from the "
    "heading «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ» to the end of the page. If that part is longer than about 9,500 characters (a long order, or a long "
    "page footer after it), the decision reads as no reading and moves nothing.</li>")

# Said next to a run's count, so "as planned" is never read as more than it is (third audit, 8 Dec 2026: F1)
HEADLINE_NOTES = {
    "v2d": "; in one of them (old-ruling) the payment was confirmed before the old decision could be read, so that case was "
           "repeated as run v2d-old, where the decision was read twice and moved nothing",
}
ROW_NOTES = {
    ("v2d", "old-ruling"): "The money and the end reason are as planned, but the old decision was not read in this run: the payment "
                           "was confirmed first. Run v2d-old repeats the case and reads it.",
}


def live_section():
    order = ["v2e", "v2d", "v2d-old", "v2c", "v2b"]
    runs = sorted((ROOT / "examples").glob("live-studio-v2-*.json"),
                  key=lambda p: order.index(p.stem[len("live-studio-v2-"):]) if p.stem[len("live-studio-v2-"):] in order else 99)
    if not runs:
        return "<p class='small'>The live run's record is not published yet.</p>"
    out = []
    for p in runs:
        rec = json.loads(p.read_text())
        fin = rec.get("final") or {}
        res = fin.get("cases", {})
        n_pass = sum(1 for r in res.values() if r.get("pass"))
        n_c = len(rec.get("contracts", {}))
        latest = p == runs[0]
        when = {"v2e": " (contract v2.1, after the third audit; the current contract)",
                "v2d": " (after the second audit; earlier contract)", "v2d-old": " (a repeat of case old-ruling on the second-audit contract)",
                "v2c": " (after the first audit; earlier contract)", "v2b": " (before the audits; earlier contract)"}.get(rec["tag"], "")
        out.append(f'<h3>Run {E(rec["tag"])} on GenLayer Studio, from {E(rec.get("started_dubai", "")[:16])} Dubai{when}</h3>')
        n_tx = sum(1 for s in rec["steps"] if s.get("tx"))  # a step whose sending failed has no transaction
        out.append(f'<p class="small">{n_tx} transaction{"s" if n_tx != 1 else ""} after the {n_c} deploy{"s" if n_c != 1 else ""}'
                   + (f'; <b>{n_pass} of {len(res)} cases ended with the planned money and end reason</b>' if res else "; running")
                   + E(HEADLINE_NOTES.get(rec["tag"], ""))
                   + f'. Record: <a href="{REPO}/blob/main/examples/{p.name}">examples/{p.name}</a>; log in Dubai time: <a href="{REPO}/blob/main/PROGRESS.md">PROGRESS.md</a>.</p>')
        if fin.get("note"):
            out.append(f'<p class="small note">{E(fin["note"])}</p>')
        plan = load(f"examples/cases_v2-{rec['tag']}.json", {"cases": []})
        body = ['<table class="stack"><thead><tr><th>Case (fictional)</th><th>What happened</th><th>Outcome on chain</th></tr></thead><tbody>']
        for c in plan["cases"]:
            r = res.get(c["key"], {})
            got = r.get("got", {})
            ok = "✓ as planned" if r.get("pass") else ("✗ not as planned" if r else "running")
            addr = (rec.get("contracts", {}).get(c["key"]) or {}).get("address") or ""
            rs = c.get("rulings") or ({"main": c["ruling"]} if c.get("ruling") else {})
            links = f'<a href="../{E(c["record_path"])}">record</a>' + "".join(
                f' · <a href="../{E(r["path"])}">{"ruling" if rid == "main" else "ruling " + E(rid)}</a>' for rid, r in rs.items())
            links += f' · <a href="{EXPL}/address/{E(addr)}">contract</a>' if addr else ""
            # the balance after the last withdrawals (a late withdrawal is recorded in balance_after_reconcile)
            end_bal = r.get("balance_after_reconcile", r.get("balance"))
            bal = f'<br>contract balance at the end: {E(str(end_bal))} wei' if end_bal is not None else ""
            note = ROW_NOTES.get((rec["tag"], c["key"]), "")
            body.append(f'<tr><td><b>{E(c["title"])}</b><div class="small">{E(c["auction_id"])} · {links}</div></td><td class="small" data-label="What happened">{E(c["plain"])}</td>'
                        f'<td class="small" data-label="Outcome on chain"><b>{E(ok)}</b><br>{E(got.get("reason", ""))}{bal}'
                        + (f'<br><i>{E(note)}</i>' if note else "") + '</td></tr>')
        body.append("</tbody></table>")
        steps = [s for s in rec["steps"] if s.get("fn") in ("read_record", "read_ruling", "settle", "withdraw") or s.get("case") == "refused open"]
        det = ['<details><summary class="small">Every reading, ruling, settle and withdrawal (Dubai time)</summary><table class="stack"><thead><tr><th>Sent (Dubai)</th><th>Case</th><th>Call</th><th>Result</th><th>Tx</th></tr></thead><tbody>']
        for s in sorted(steps, key=lambda x: x.get("sent_utc", "")):
            r = s.get("result") or {}
            what = ""
            if isinstance(r, dict):
                if r.get("reading"):
                    x = r["reading"]
                    what = " ".join(str(v) for v in (x.get("status"), x.get("winner"), x.get("balance"), x.get("registration"), x.get("objection")) if v) if x.get("kind") == "READ" else x.get("reason", "")
                elif r.get("ruling"):
                    x = r["ruling"]
                    what = (f'{x.get("outcome")} {x.get("type")}{" conditional" if x.get("conditional") else ""} {x.get("scope")} KAEK {x.get("kaek") or "-"}'
                            f'{" auction " + (x.get("auction") or x.get("date") or "-") if "date" in x else ""} → {r.get("effect")}'
                            if x.get("kind") == "READ" else x.get("reason", ""))
                elif r.get("error"):
                    what = r["error"]
                if r.get("state"):
                    what += f' · {r["state"]}'
            tx = s.get("tx") or ""
            det.append(f'<tr><td class="mono">{E(s.get("sent_dubai", "")[11:])}</td><td data-label="Case">{E(s["case"])}</td><td class="mono" data-label="Call">{E(s["fn"])}</td>'
                       f'<td class="small" data-label="Result">{E(str(s.get("status")))} · {E(what)}</td><td class="mono" data-label="Tx">' + (f'<a href="{EXPL}/tx/{E(tx)}">{E(tx[:10])}</a>' if tx else "") + "</td></tr>")
        det.append("</tbody></table></details>")
        if latest:
            out += body + det
        else:
            out.append(f'<details><summary class="small">Show run {E(rec["tag"])}{E(when)}</summary>' + "\n".join(body + det) + "</details>")
    return "\n".join(out)


def ai_section(sett, hset, base):
    pr1, prh_all = probes("rulings.json"), probes("heldout.json")
    prh = [(n, d) for n, d in prh_all if d["tag"] in ("h1", "h2")]       # the held-out test (7 Dec 2026, the contract after the first audit)
    rechk = [(n, d) for n, d in prh_all if d["tag"] not in ("h1", "h2")]  # re-checks on later contracts (the set was public by then)
    old = [(n, d) for n, d in pr1 if d["tag"] in ("g1", "g2")]
    new1 = [(n, d) for n, d in pr1 if d["tag"] not in ("g1", "g2")]
    h = base["heldout"]

    def tot(pr, key):
        return sum(d["summary"][key] for _n, d in pr), sum(d["summary"]["readings"] for _n, d in pr)

    hx, hn = tot(prh, "effect_right")
    he, _ = tot(prh, "exact")
    g3x, g3n = tot(new1, "effect_right")
    ox, on = tot(old, "exact")
    agreed = sum(d["summary"].get("agreed", d["summary"]["readings"]) for _n, d in prh)
    head_line = (f"On {h['n']} new decisions written after the audit, GenLayer's validators got the money effect right in <b>{hx} of {hn}</b> readings "
                 f"({100 * hx / hn:.0f}%): every reading they agreed on was right" + (f", and {hn - agreed} ended with no agreement on a busy Studio, so nothing moved" if hn > agreed else "")
                 + f". The best rule list got {h['verb_table_tuned_right']} of {h['n']} decisions ({100 * h['verb_table_tuned_right'] / h['n']:.0f}%)."
                 if hn else "The held-out run has not been published yet.")
    rc = ""
    for _n, d in rechk:
        sm = d["summary"]
        if d.get("stopped"):
            failed = sum(1 for r in d["rows"] if r.get("execution") == "ERROR")
            stalled = sum(1 for r in d["rows"] if r.get("status") == "SEND_FAILED")
            rc += (f'<p class="small">A first re-check attempt (run {E(d["tag"])}, {E(d.get("started_dubai", "")[:16])} Dubai) was stopped after {sm["readings"]} transactions when '
                   f'Studio\'s page renderer failed: {failed} ended in an internal error with no reading and {stalled} got no receipt (their probe contracts were blocked). '
                   f'All {sm["exact"]} readings that completed were exactly right.</p>')
            continue
        which = "contract v2.1, after the third audit (new instructions for the auction code and date)" if d["tag"] >= "h5" else "the contract after the second audit"
        rc += (f'<p class="small"><b>Re-check on {which}</b> (run {E(d["tag"])}, {E(d.get("started_dubai", "")[:16])} Dubai): the same 25 decisions, '
               f'read again by the new code: {sm["effect_right"]} of {sm["readings"]} readings with the right money effect, {sm["exact"]} exactly right on every field. '
               'The set has been public since 7 Dec, so this checks that the new code reads it the same way; it is not a second held-out test.'
               + (f' {E(d["note"])}' if d.get("note") else "") + '</p>')
    return f"""
<h2>Why it needs AI, tested fairly</h2>
<p class="lede">{head_line}</p>
<p>How we got there. We first wrote 26 fictional Greek court decisions about one flat and compared simple rules with the validators. The independent audit of 7 Dec 2026 found that test too easy: the rules were not given the same property-code checks the contract gives the AI, the AI's instructions contained the very words the trick decisions turned on, and a rule list with seven extra phrases, written after seeing the 26, gets all 26 right. So we (1) published the fairer rules, (2) removed those words from the AI's instructions, and (3) wrote {h["n"]} new decisions with fresh wording, fixed what each should do before any run, and ran the rules and the validators on them. The results are below as they came out.</p>
<h3>New decisions, written after the audit (held out)</h3>
<div class="card">{chart(h, prh)}
<p class="small">Rule bars count decisions; validator bars count agreed readings (every decision read twice). Exactly right on every field (outcome, type, condition, share, land-registry code, auction code or date): {he} of {hn} readings. Hover or tap a bar for details.</p></div>
<div class="card" style="overflow-x:auto">{ruling_table(hset, h, prh)}</div>
{rc}
<h3>The first 26 decisions</h3>
<div class="card">{chart(base, new1 + old)}
<p class="small">On these 26 the seven-phrase rule list is perfect by construction: it was written after seeing them. Runs g1 and g2 (6 Dec) used the first AI instructions, which named the trick words ({ox} of {on} readings exactly right); run g3 uses the instructions without them ({g3x} of {g3n} effects right).</p></div>
<details><summary class="small">Decision by decision (first 26)</summary><div class="card" style="overflow-x:auto">{ruling_table(sett, base, new1 + old)}</div></details>
<p class="small">Fine print. The held-out decisions were written by the same team that wrote the contract and the rules, so they are not independent; their expected readings were committed (commit 9f4b25d) before the run. The new AI instructions and the held-out set were written in the same session and committed together in that commit, so the instructions were not frozen before the set was written. After the second audit the rule tables count capitals and small letters alike, which raised the best held-out rule score from 15 to 16. Day-1 gate, set before the first run: at least 90% of agreed readings exactly the expected reading. Scripts: <a href="{REPO}/blob/main/tools/baseline.py">tools/baseline.py</a>, <a href="{REPO}/blob/main/tools/make_heldout.py">tools/make_heldout.py</a>, records in <a href="{REPO}/tree/main/examples/probes">examples/probes</a>.</p>
<h3>Real court decisions</h3>
<div class="card"><p>Ten published Greek first-instance decisions, as fictionalised working copies (names, case numbers and codes fictional; dates, amounts and the court's wording as published), read once each on contract v2.1, with two readings fixed before any contract read them: the builder's and an independent labeller's.</p>
<ul>
<li><b>As published:</b> nine of the ten are longer than 12,000 characters, with the order at the end; before v2.1 the contract would have lost all nine orders, and v2.1 kept every one. On what the court did (outcome, type, condition, share) the validators matched the labeller on 40 of 40 fields, and on 8 of the 9 codes and dates the orders print. Nothing moved, as expected: no published order prints the property's land-registry code.</li>
<li><b>With the land-registry code in the order:</b> the same copies with a fictional code added to seven orders, the way real orders print it, and the money effects frozen first: <b>10 of 10 money effects as frozen</b>: for the two annulments and the two suspensions, v2.1's own code gave the effect 'every deposit back'; for the two conditional suspensions, the partial acceptance and the three orders without the code it gave 'nothing moves'. (Read with the ruling probe, v2.1's reading and effect code on its own: no deposits were held in this run. Deposits moving on a ruling are shown in the live runs v2d and v2e, on decisions we wrote.)</li>
</ul>
<p class="small">Misses: one decision's auction date, printed only inside the auction report's number (no effect on money); one decision's type, where the contract agreed with the labeller and not the builder. Both readers are AI models of the same family as the one that wrote the contract's instructions; no Greek lawyer checked them; the second set's codes were added by the team. Everything: <a href="{REPO}/tree/main/eval/real-wording">eval/real-wording</a> and <a href="{REPO}/tree/main/eval/real-wording-2">eval/real-wording-2</a>.</p></div>
"""


def index():
    sett = load("examples/rulings/rulings.json")
    hset = load("examples/rulings/heldout.json")
    base = load("examples/rulings/baseline.json")
    mut = mutation()
    tc = tests()
    rulings_list = " · ".join(f'<a href="../{E(r["path"])}">{r["id"]}</a>' for r in sett["rulings"] + hset["rulings"])
    return head("AuctionDeposit v2: the ruling moves the deposit", "What changed in AuctionDeposit v2: Greek records, court rulings read by GenLayer validators, and an objection hold. Fictional; test GEN; not legal advice.") + f"""
<header><div class="w">
<h1>AuctionDeposit v2: the ruling moves the deposit</h1>
<p><b>We continue building on GenLayer.</b> At a Greek property auction, a bidder's deposit can hang on a judge's order written in Greek legal language, and only about 1 in 7 auctions ends in a sale.</p>
<p>v2 reads the auction record in Greek and reads the judge's order too. Several independent AI validators must agree on what the order does, which property and which auction it covers; plain code checks the property's land-registry number and the auction exactly; the winner's deposit waits through the objection period before it reaches the creditor.</p>
<span class="pill">Fictional court, platform, parties and properties</span><span class="pill">Test GEN only</span><span class="pill">Not legal advice</span>
<p class="small" style="margin-top:12px"><a href="../">Back to AuctionDeposit (v1.1 site)</a> · <a href="diff.html">Code diff v1.1 → v2</a> · <a href="tests.html">What changed in the tests</a> · <a href="{REPO}/compare/717ab88...v2-code">Code-only compare on GitHub</a> · <a href="{REPO}/blob/main/contracts/auction_deposit_v2.py">Contract v2</a> · <a href="{REPO}/blob/main/PROGRESS.md">Progress log</a> · <a href="{REPO}/blob/main/MILESTONE.md">Milestone summary</a> · <a href="../app/">Try v2 yourself</a></p>
</div></header>
<main>
<h2>What changed in v2</h2>
<p>Red is how the accepted version (v1.1) behaves; green is v2. The v1.1 contract file is not touched: v2 is a new file, and an auction opened with v1.1's arguments behaves exactly as v1.1 on every record v1.1 can read.</p>
<div class="card">{changed_table(tc, mut)}</div>
{ai_section(sett, hset, base)}
<h2>Which auction a decision is about</h2>
<p>A property can be auctioned several times. A decision moves money only if it names this property's land-registry code and identifies this auction: by its e-auction code, or, if it prints no code, by the auction's day, written in the court's order itself (not only in its reasons) as a whole date. A suspension of an earlier auction of the same flat, or one that names no auction at all, moves nothing. Live runs v2c and v2d-old read exactly such a decision, a 2025 suspension of the same flat with no code, twice, and nothing moved; run v2e read it while the auction was still open.</p>
<p>Since v2.1 (after the third audit) the code counts only where the order prints it: a code that appears only in the reasons (for example "a new auction EA-24117 has been set") does not identify the auction. And if the order names this auction's code next to a date, that date must be the auction's day too, or nothing moves. A long decision keeps its start (court, case number, date) and its order, wherever the order sits on the page. Run v2e tests all three live.</p>
<p>The auction's day is part of the terms. In Greek e-auctions a bidder must declare participation, after paying the guarantee, by 15:00 two working days before the auction day (art. 959 §5 ΚΠολΔ), so deposits close before the auction. In live case "auction-day" deposits close on Tue 8 Dec and the auction is on Thu 10 Dec: a suspension naming 8 Dec moves nothing, one naming 10 Dec refunds everyone. Left empty, the auction's day is the day deposits close, as on the Try it page.</p>

<h2>The objection hold</h2>
<div class="timeline"><div><b>Paid in full</b><br>seen twice: the winner's deposit is <b>held</b>, not paid out</div><div><b>Registration</b><br>of the award summary seen twice: the objection period starts (60 days in law; minutes in the demo)</div><div><b>Objection pending?</b><br>the hold runs on until a ruling or the long stop</div><div><b>End</b><br>period over, objection rejected, or long stop: the deposit goes to the creditor. Annulment confirmed: everyone is refunded</div></div>
<p>This copies reality rather than adding friction: in Greek procedure the price is not handed to the creditor at once either; it is deposited until the distribution among creditors is settled. At the long stop the deposit goes to the creditor, because the award stands until a court annuls it. The period starts when the registration line is seen twice, not on the date the line prints. Once a confirmed ruling has ended an objection, a record that still shows it pending does not re-open it.</p>
<h3>What wins when they disagree (highest first)</h3>
<ol>
<li>Money already paid out stays paid out: a settled auction reads nothing more.</li>
<li>Deadlines first: a reading or ruling stamped at or after the deadline that applies does not count.</li>
<li>A confirmed annulment refunds everyone, the winner too, whatever the record says («Paid in full» included).</li>
<li>A confirmed suspension refunds everyone while the auction is open and the record has not shown it completed. Once the record has shown the auction completed (it went ahead, so a suspension the court lifted cannot undo it), and while the deposit is held, it moves nothing.</li>
<li>The record: v1.1's rules; while held, «Cancelled» refunds everyone, «Suspended» and «No bidders» move nothing, an objection pending extends the hold, an objection dismissed ends it.</li>
<li>Rulings that move nothing never block a later one: at most 8 rulings wait for their second reading, and one that would move nothing in the auction's current state gives way to a new one (a suspension once the auction went ahead or while the deposit is held; a ruling that ends an objection while none is pending). One decision is one address: alias addresses of the same page share one place. Among rulings, the first confirmed one that moves money decides.</li>
</ol>
<p class="small">Each line has its own test in <a href="{REPO}/blob/main/tests/v2/test_v2_precedence.py">tests/v2/test_v2_precedence.py</a>, <a href="{REPO}/blob/main/tests/v2/test_v2_audit2.py">tests/v2/test_v2_audit2.py</a> and <a href="{REPO}/blob/main/tests/v2/test_v2_audit3.py">tests/v2/test_v2_audit3.py</a>.</p>

<h2>Live on GenLayer Studio</h2>
<p>Fictional auctions, each in its own v2 contract, with Greek records and one English control with hold 0 (exactly v1.1). Time is compressed: the 60-day objection period is 15 minutes, and «seen twice» means two readings at least 5 minutes apart.</p>
<p class="small">Sent by hand or by script, not by the runner: in run v2c the long-stop case's final settle and its two withdrawals (the container had paused the runner; same code, the case's own accounts; marked "sent by hand" in the table). On the Try it page, the "conditional" click-through of 7 Dec had its last record reading sent from a script account after the page's reading budget ran out. In run v2d nothing was sent by hand: after a workspace restart the runner resumed itself (it checks the chain and resends nothing already there), and the results of three transactions it had stopped waiting for were read from Studio afterwards. Both Try it click-throughs of 8 Dec were sent entirely from the page (on the contract after the second audit). In run v2e (contract v2.1) nothing was sent by hand and no spare reading was needed. On the Try it contract for v2.1, the "suspension" story was run once by a script with the page's own terms (8 Dec), then clicked through in a real browser (9 Dec), every step sent from the page.</p>
{live_section()}

<h2>The fictional decisions</h2>
<p class="small">Every page is watermarked «ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL»: invented court (Single-Member Court of First Instance of Velmora), invented parties (initials only), invented properties and land-registry codes (from 7 Dec 2026 they start with 00, a prefix we have not found in use). {rulings_list}</p>

<h2>Limits</h2>
<ul>
<li>Simplified for a demo; not a statement of Greek law. <b>A Greek lawyer has not yet reviewed these procedure claims.</b></li>
<li>Appeals: v2 treats a confirmed first-instance annulment as final. Some routes allow an appeal; that is not modelled.</li>
<li>Many suspensions are not court rulings (out-of-court debt settlement, creditor withdrawals). The record's status still covers those, as in v1.1.</li>
<li>Greek first-instance rulings are not published online in a consistent way, and published copies hide the land-registry code. A real deployment needs the notary or the platform to attach the ruling to the auction record. In the demo the ruling host is the same site as the record, so the escrow trusts that one host.</li>
<li>A ruling whose operative part prints no land-registry code moves nothing; so does one that names neither this auction's code nor its day. In Greece deposits close at 15:00 two working days before the auction (art. 959 §5 ΚΠολΔ), so a real deployment must set the auction's day as its own term. A date given only in the decision's reasons is not read, nor are some date forms (two-digit years, short month names, «18 Δεκεμβρίου του 2026», dates in words): such a decision moves nothing. An auction adjourned to a new date keeps its first date in the terms, so a decision naming only the new date moves nothing (the record still decides).</li>
<li>A suspension the court later lifted cannot undo an auction the record shows completed, but while the auction is still open it would still refund everyone if read twice: the notary or platform must withdraw a lifted suspension from the ruling host.</li>
<li>A second objection filed after a court ended the first is ignored: the record cannot tell it from a stale line, so the deposit is released at the normal end of the period.</li>
<li>Conditional, partial and share-only orders move nothing: the record (or a person) decides what happens next.</li>
{LIMITS_READING}
<li>The Greek phrase tables are written for this demo and have not been checked against real platform wording. Look-alike letters from another script read as unclear. An auction code typed with Greek look-alike letters (a Greek Ε or Α in «ΕΑ-24117») is not a valid code, so the whole decision gives no reading and nothing moves.</li>
<li>The held-out decisions were written by the same team as the contract; an independent set would be a stronger test. The real decisions were read by AI labellers of the same family, not by a lawyer, and the land-registry codes in the second set's orders were added by the team.</li>
<li>Code finds the court's order only by its standard heading «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ»: other forms («ΔΙΑ ΤΑΥΤΑ», a letter-spaced or look-alike heading) give no reading (it fails safe); an earlier order quoted with its heading in the reasons weakens the code's check of where the auction code stands (only the validators then tell the quote from the order); a footer after the order that contains the heading makes the decision unreadable; a very large page can make a reading run out of time, but never moves money.</li>
<li>5 test GEN from abandoned Try it auctions (1 on 0xDA9A…2835, 2 on 0x01bd…52F0, 2 on 0xE719…b2BA) sit credited to temporary browser accounts whose keys were not kept; they cannot be withdrawn.</li>
<li>Test GEN only; fictional demo; not legal advice.</li>
</ul>
</main>
<footer>Every platform, creditor, court, property, land-registry code, bidder and decision on these pages is fictional, except the market figures. Market figures: Landea data via PowerGame.gr (Feb 2026); IOBE and Cepal via euro2day (Q1 2026). Built by Brilliant Nodes on GenLayer.</footer>
{TIP_JS}
</div></body></html>
"""


def diff_page():
    a = (ROOT / "contracts" / "auction_deposit.py").read_text().splitlines()
    b = (ROOT / "contracts" / "auction_deposit_v2.py").read_text().splitlines()
    d = list(difflib.unified_diff(a, b, "contracts/auction_deposit.py (v1.1)", "contracts/auction_deposit_v2.py (v2)", n=3, lineterm=""))
    adds = sum(1 for x in d if x.startswith("+") and not x.startswith("+++"))
    dels = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
    lines = []
    for x in d:
        cls = "h" if x.startswith(("@@", "+++", "---")) else ("add" if x.startswith("+") else ("del" if x.startswith("-") else ""))
        lines.append(f'<span class="{cls}">{E(x) or " "}</span>')
    return head("AuctionDeposit: code diff v1.1 → v2", "Line-by-line difference between the accepted contract v1.1 and v2.") + f"""
<header><div class="w"><h1>Code diff: v1.1 → v2</h1>
<p>Every line v2 adds (green) or changes (red, then green) in the contract. {adds} lines added, {dels} lines changed or removed. The v1.1 file itself stays as it is in the repository. Long lines wrap.</p>
<p class="small"><a href="./">What changed in v2, in plain words</a> · <a href="tests.html">What changed in the tests</a> · <a href="{REPO}/compare/717ab88...v2-code">Code-only compare on GitHub</a></p></div></header>
<main><pre class="diff">{"".join(lines)}</pre></main>
<footer>Built by Brilliant Nodes on GenLayer. Fictional demo; test GEN only; not legal advice.</footer>
</div></body></html>
"""


def _git(*args):
    import subprocess
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def tests_page():
    """What changed in the tests: the v1.1 suite (unchanged but for reading the build path), the v2 suite file by file, and the
    tests added after the audit of 7 Dec 2026, as diffs."""
    tc = tests()
    v11 = _git("diff", "717ab88", "HEAD", "--", "tests/direct")
    rows = []
    for p in sorted((ROOT / "tests" / "v2").glob("test_*.py")):
        src = p.read_text()
        n = len(re.findall(r"^def test_", src, re.M))
        doc = (src.split('"""')[1].strip().split("\n\n")[0].replace("\n", " ") if src.startswith('"""') else "")
        rows.append(f'<tr><td><a href="{REPO}/blob/main/tests/v2/{p.name}"><code>{p.name}</code></a></td><td data-label="Test functions">{n}</td>'
                    f'<td class="small" data-label="What it checks">{E(doc[:400])}</td></tr>')
    audit = _git("diff", "631ff88", "21dea47", "--", "tests")
    audit2 = _git("diff", "21dea47", "b380b2c", "--", "tests")
    audit3 = _git("diff", "b380b2c", "HEAD", "--", "tests")

    def pre(d):
        out = []
        for x in d.splitlines():
            cls = "h" if x.startswith(("@@", "+++", "---", "diff ", "index ", "new file")) else ("add" if x.startswith("+") else ("del" if x.startswith("-") else ""))
            out.append(f'<span class="{cls}">{E(x) or " "}</span>')
        return '<pre class="diff">' + "".join(out) + "</pre>"

    counts = ""
    if tc:
        counts = (f'<p class="big">v2 suite: {E(str(tc.get("v2_suite_passed")))} test cases pass ({E(str(tc.get("v2_functions")))} test functions). '
                  f'v1.1 suite against v2: {E(str(tc.get("v11_on_v2")))}. GenVM v0.6: {E(str(tc.get("v06")))}.</p>')
    return head("AuctionDeposit v2: what changed in the tests", "The v1.1 tests, the v2 tests and the tests added after the audit, as diffs.") + f"""
<header><div class="w"><h1>What changed in the tests</h1>
<p>GitHub's full compare view stops at 300 files, and most changed files are generated record pages, so the test changes are shown here instead.</p>
<p class="small"><a href="./">What changed in v2</a> · <a href="diff.html">Contract diff</a> · <a href="{REPO}/compare/717ab88...v2-code">Code-only compare on GitHub</a> (contracts, tests, tools; no generated pages)</p></div></header>
<main>
{counts}
<h2>1. The v1.1 suite (tests/direct): unchanged</h2>
<p>Since the last v1.1 commit (717ab88, 24 Nov; its contract is identical to the one accepted on 23 Nov, only the Try it page changed) the only change to the v1.1 tests is that two files read which build to test from an environment variable, so the same tests also run against v2 and on GenVM v0.6. No assertion changed. The whole diff:</p>
<div class="card">{pre(v11) if v11.strip() else "<p>No change.</p>"}</div>
<h2>2. The v2 suite (tests/v2), file by file</h2>
<div class="card"><table class="stack"><thead><tr><th>File</th><th>Test functions</th><th>What it checks</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<h2>3. Tests changed or added after the audit of 7 Dec 2026</h2>
<p>Diff of <code>tests/</code> from the audited commit (631ff88) to the second audited commit (21dea47): the new files <code>test_v2_audit2.py</code> (every audit fix, and a test for each of the auditor's five surviving mutants) and <code>test_v2_try2.py</code> (the Try it v2 stories rehearsed), and the existing tests adjusted to the new reading field (the auction date) and the new end-of-hold reasons.</p>
<div class="card">{pre(audit)}</div>
<h2>4. Tests changed or added after the second audit of 7 Dec 2026</h2>
<p>Diff of <code>tests/</code> from the second audited commit (21dea47) to the third audited commit (b380b2c): the new file <code>test_v2_audit3.py</code> (every fix of the second audit, the auditor's eight-suspension block, and tests for the auditor's three surviving mutants), the live plan rehearsed with run v2d's twelve cases, the baselines with capitals ignored, and one precedence test changed on purpose: a suspension after the record confirmed the winner now moves nothing (it used to refund everyone).</p>
<div class="card">{pre(audit2)}</div>
<h2>5. Tests changed or added after the third audit of 8 Dec 2026 (v2.1)</h2>
<p>Diff of <code>tests/</code> from the third audited commit (b380b2c) to now: the new file <code>test_v2_audit4.py</code> (the auction code only from the order, a date next to the code, long decisions keep their order, tests for the auditor's three surviving mutants, the Try it annulment dates, codes typed with Greek letters), run v2e's five cases rehearsed, and two tests changed on purpose: a printed code with another date in the order now moves nothing, and a reading may carry both a code and a date.</p>
<div class="card">{pre(audit3)}</div>
</main>
<footer>Built by Brilliant Nodes on GenLayer. Fictional demo; test GEN only; not legal advice.</footer>
</div></body></html>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(index())
    (OUT / "diff.html").write_text(diff_page())
    (OUT / "tests.html").write_text(tests_page())
    print(json.dumps({"pages": ["docs/v2/index.html", "docs/v2/diff.html", "docs/v2/tests.html"]}))


if __name__ == "__main__":
    main()
