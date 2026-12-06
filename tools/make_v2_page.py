#!/usr/bin/env python3
"""Build the v2 pages of the site from the repository's own records.

    python3 tools/make_v2_page.py       # docs/v2/index.html and docs/v2/diff.html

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
pre.diff span{display:block;white-space:pre}pre.diff .h{color:var(--text-secondary);background:var(--bg)}
"""

TIP_JS = """<script>
(function(){var tip=document.getElementById('tip');document.querySelectorAll('.fill').forEach(function(el){
function show(e){tip.innerHTML=el.getAttribute('data-tip');tip.style.display='block';var r=el.parentNode.parentNode.parentNode.getBoundingClientRect(),b=el.getBoundingClientRect();
tip.style.left=Math.min(b.right-r.left+8,r.width-310)+'px';tip.style.top=(b.top-r.top-4)+'px';}
el.addEventListener('mouseenter',show);el.addEventListener('focus',show);el.addEventListener('mouseleave',function(){tip.style.display='none'});el.addEventListener('blur',function(){tip.style.display='none'});});})();
</script>"""


def load(p, default=None):
    p = ROOT / p
    return json.loads(p.read_text()) if p.exists() else default


def probes():
    out = []
    for p in sorted((ROOT / "examples" / "probes").glob("ruling-probe-*.json")):
        d = json.loads(p.read_text())
        if d.get("summary"):
            out.append((p.name, d))
    return out


def mutation():
    p = ROOT / "examples" / "mutation-v2.log"
    if not p.exists():
        return None
    m = re.search(r"(\d+) of (\d+) mutants caught \((\d+) from v1.1, (\d+) new in v2\)", p.read_text())
    return m.groups() if m else None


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


def changed_table(n_tests, mut):
    rows = [
        ("Record language", "English phrases only. A Greek record reads UNCLEAR, and everyone waits for the refund deadline.",
         "English and Greek. Code drops Greek accents and reads a final ς as σ before comparing, so «ΑΝΕΣΤΑΛΗ», «Ανεστάλη» and «ανεσταλη» match."),
        ("What validators read", "The auction record only.", "The auction record, and court decisions about the property: new call <code>read_ruling()</code>."),
        ("A court suspends the auction", "Money moves only when the platform's status word says «Suspended».",
         "A confirmed, unconditional suspension for this land-registry code (KAEK) refunds everyone, even while the platform still says «Scheduled». A conditional one, a 50% share only, another property, another auction or a rejected application moves nothing."),
        ("The sale is annulled after payment", "Too late: the winner's deposit was already credited to the creditor.",
         "The winner's deposit is held through the objection period. A confirmed annulment refunds the winner too."),
        ("When the winner's deposit reaches the creditor", "As soon as «Paid in full» is seen twice.",
         "When the objection period ends (counted from registration of the award summary). With an objection pending: at a ruling that ends it, or at the long stop. A hold of 0 is exactly v1.1."),
        ("When record, rulings and deadlines disagree", "Not defined (there were no rulings).", "A written precedence order, tested case by case."),
        ("Contract", "<code>contracts/auction_deposit.py</code>, unchanged byte for byte.",
         "<code>contracts/auction_deposit_v2.py</code>: new <code>read_ruling()</code>, a new HELD state, Greek tables, five new optional terms in <code>open_auction()</code>."),
        ("Tests", "259 tests; 150 of 150 mutants caught.",
         f"{n_tests} new tests; the 259 v1.1 tests pass unchanged against v2" + (f"; {mut[0]} of {mut[1]} mutants caught" if mut else "") + "."),
        ("Limits list", "«The phrase tables are English: a record in Greek would read UNCLEAR.»", "Removed. New limits added: appeals, the ruling host, procedure not reviewed by a Greek lawyer."),
    ]
    body = "\n".join(f'<tr><th>{E(a)}</th><td class="del"><span class="badge del">v1.1</span>{b}</td><td class="add"><span class="badge add">v2</span>{c}</td></tr>'
                     for a, b, c in rows)
    return f'<table><thead><tr><th style="width:18%"></th><th style="width:38%">Before (v1.1, accepted)</th><th>Now (v2)</th></tr></thead><tbody>{body}</tbody></table>'


def chart(base, pr):
    n = base["n"]
    rows = [("Word list (no AI)", base["word_list_right"], n, "Looks for words like «suspends» or «annuls» in the operative part."),
            ("Verb table (no AI)", base["verb_table_right"], n, "Reads the operative verbs in capitals (ΑΚΥΡΩΝΕΙ, ΑΝΑΣΤΕΛΛΕΙ, ΑΠΟΡΡΙΠΤΕΙ).")]
    for name, d in pr:
        s = d["summary"]
        rows.append((f"GenLayer validators ({name.split('-')[-1].split('.')[0]})", s["effect_right"], s["readings"],
                     f"{s['readings']} agreed readings on Studio; {s['exact']} also exactly right on every field."))
    out = ['<div class="chart" role="img" aria-label="Share of rulings whose money effect each method gets right">']
    for label, k, m, why in rows:
        pct = 100 * k / m
        out.append(f'<div class="brow"><div>{E(label)}</div><div class="track"><div class="fill" tabindex="0" style="width:{pct:.1f}%" '
                   f'data-tip="<b>{E(label)}</b><br>{k} of {m} right ({pct:.0f}%)<br>{E(why)}"></div></div><div class="val">{k}/{m}</div></div>')
    out.append('<div class="tip" id="tip"></div></div>')
    return "\n".join(out)


def ruling_table(sett, base, pr):
    agreed = {}
    for _name, d in pr:
        for r in d["rows"]:
            agreed.setdefault(r["id"], []).append(r)
    brow = {x["id"]: x for x in base["rows"]}
    out = ['<table><thead><tr><th>Ruling (fictional)</th><th>Right effect</th><th>Word list</th><th>Verb table</th><th>Validators</th></tr></thead><tbody>']
    for r in sett["rulings"]:
        b = brow[r["id"]]
        mark = lambda got: f'<span class="ok">✓</span> {E(got)}' if got == r["effect"] else f'<span class="no">✗</span> {E(got)}'  # noqa: E731
        vs = agreed.get(r["id"], [])
        vt = f'{sum(1 for x in vs if x["exact"])}/{len(vs)} exact' if vs else "not run"
        out.append(f'<tr><td><a href="../{E(r["path"])}">{r["id"]}</a> {E(r["title"])}<div class="small">{E(r["trap"])}</div></td>'
                   f'<td>{E(r["effect"])}</td><td>{mark(b["word_list"])}</td><td>{mark(b["verb_table"])}</td><td>{E(vt)}</td></tr>')
    out.append("</tbody></table>")
    return "\n".join(out)


def live_section():
    runs = sorted((ROOT / "examples").glob("live-studio-v2-*.json"))
    if not runs:
        return "<p class='small'>The live run's record is not published yet.</p>"
    out = []
    for p in runs:
        rec = json.loads(p.read_text())
        fin = rec.get("final") or {}
        res = fin.get("cases", {})
        n_pass = sum(1 for r in res.values() if r.get("pass"))
        out.append(f'<h3>Run {E(rec["tag"])} on GenLayer Studio, from {E(rec.get("started_dubai", "")[:16])} Dubai</h3>')
        out.append(f'<p class="small">{len(rec["steps"])} transactions after the seven deploys' + (f'; {n_pass} of {len(res)} cases ended as planned' if res else "; running")
                   + f'. Record: <a href="{REPO}/blob/main/examples/{p.name}">examples/{p.name}</a>; log in Dubai time: <a href="{REPO}/blob/main/PROGRESS.md">PROGRESS.md</a>.</p>')
        plan = load(f"examples/cases_v2-{rec['tag']}.json", {"cases": []})
        out.append('<table><thead><tr><th>Case (fictional)</th><th>What happened</th><th>Outcome on chain</th></tr></thead><tbody>')
        for c in plan["cases"]:
            r = res.get(c["key"], {})
            got = r.get("got", {})
            ok = "✓ as planned" if r.get("pass") else ("✗ not as planned" if r else "running")
            addr = (rec.get("contracts", {}).get(c["key"]) or {}).get("address") or ""
            links = f'<a href="../{E(c["record_path"])}">record</a>' + (f' · <a href="../{E(c["ruling"]["path"])}">ruling</a>' if c.get("ruling") else "")
            links += f' · <a href="{EXPL}/address/{E(addr)}">contract</a>' if addr else ""
            bal = f'<br>contract balance at the end: {E(r["balance"])} wei' if r.get("balance") is not None else ""
            out.append(f'<tr><td><b>{E(c["title"])}</b><div class="small">{E(c["auction_id"])} · {links}</div></td><td class="small">{E(c["plain"])}</td>'
                       f'<td class="small"><b>{E(ok)}</b><br>{E(got.get("reason", ""))}{bal}</td></tr>')
        out.append("</tbody></table>")
        steps = [s for s in rec["steps"] if s.get("fn") in ("read_record", "read_ruling", "settle", "withdraw") or s.get("case") == "refused open"]
        out.append('<details><summary class="small">Every reading, ruling, settle and withdrawal (Dubai time)</summary><table><thead><tr><th>Sent (Dubai)</th><th>Case</th><th>Call</th><th>Result</th><th>Tx</th></tr></thead><tbody>')
        for s in sorted(steps, key=lambda x: x.get("sent_utc", "")):
            r = s.get("result") or {}
            what = ""
            if isinstance(r, dict):
                if r.get("reading"):
                    x = r["reading"]
                    what = " ".join(str(v) for v in (x.get("status"), x.get("winner"), x.get("balance"), x.get("registration"), x.get("objection")) if v) if x.get("kind") == "READ" else x.get("reason", "")
                elif r.get("ruling"):
                    x = r["ruling"]
                    what = (f'{x.get("outcome")} {x.get("type")}{" conditional" if x.get("conditional") else ""} {x.get("scope")} KAEK {x.get("kaek") or "-"} → {r.get("effect")}'
                            if x.get("kind") == "READ" else x.get("reason", ""))
                elif r.get("error"):
                    what = r["error"]
                if r.get("state"):
                    what += f' · {r["state"]}'
            tx = s.get("tx") or ""
            out.append(f'<tr><td class="mono">{E(s.get("sent_dubai", "")[11:])}</td><td>{E(s["case"])}</td><td class="mono">{E(s["fn"])}</td>'
                       f'<td class="small">{E(str(s.get("status")))} · {E(what)}</td><td class="mono">' + (f'<a href="{EXPL}/tx/{E(tx)}">{E(tx[:10])}</a>' if tx else "") + "</td></tr>")
        out.append("</tbody></table></details>")
    return "\n".join(out)


def index():
    sett = load("examples/rulings/rulings.json")
    base = load("examples/rulings/baseline.json")
    pr = probes()
    mut = mutation()
    n_tests = sum(len(re.findall(r"^def test_", p.read_text(), re.M)) for p in (ROOT / "tests" / "v2").glob("test_*.py"))
    gate = ""
    if pr:
        tot = sum(d["summary"]["readings"] for _n, d in pr)
        ex = sum(d["summary"]["exact"] for _n, d in pr)
        gate = f"{ex} of {tot} readings exactly right ({100 * ex / tot:.0f}%)"
    rulings_list = " · ".join(f'<a href="../{E(r["path"])}">{r["id"]}</a>' for r in sett["rulings"])
    return head("AuctionDeposit v2: the ruling moves the deposit", "What changed in AuctionDeposit v2: Greek records, court rulings read by GenLayer validators, and an objection hold. Fictional; test GEN; not legal advice.") + f"""
<header><div class="w">
<h1>AuctionDeposit v2: the ruling moves the deposit</h1>
<p><b>We continue building on GenLayer.</b> At a Greek property auction, a bidder's deposit can hang on a judge's order written in Greek legal language, and only about 1 in 7 auctions ends in a sale.</p>
<p>v2 reads the auction record in Greek and reads the judge's order too. Several independent AI validators must agree on what the order does and which property it covers; plain code checks the property's land-registry number exactly; the winner's deposit waits through the objection period before it reaches the creditor.</p>
<span class="pill">Fictional court, platform, parties and properties</span><span class="pill">Test GEN only</span><span class="pill">Not legal advice</span>
<p class="small" style="margin-top:12px"><a href="../">Back to AuctionDeposit (v1.1 site)</a> · <a href="diff.html">Code diff v1.1 → v2</a> · <a href="{REPO}/compare/717ab88...main">Compare on GitHub</a> · <a href="{REPO}/blob/main/contracts/auction_deposit_v2.py">Contract v2</a> · <a href="{REPO}/blob/main/PROGRESS.md">Progress log</a> · <a href="{REPO}/blob/main/MILESTONE.md">Milestone summary</a> · <a href="../app/">Try v2 yourself</a></p>
</div></header>
<main>
<h2>What changed in v2</h2>
<p>Red is how the accepted version (v1.1) behaves; green is v2. The v1.1 contract file is not touched: v2 is a new file, and an auction opened with v1.1's arguments behaves exactly as v1.1.</p>
<div class="card" style="overflow-x:auto">{changed_table(n_tests, mut)}</div>

<h2>Why it needs AI: a word list gets these wrong</h2>
<p>We wrote {len(sett["rulings"])} fictional Greek court decisions about one flat (KAEK {E(sett["terms"]["kaek"])}, auction {E(sett["terms"]["auction_id"])}). For each one we fixed in advance what it does to the deposit. Then we compared two simple rules without AI against GenLayer's validators on Studio. The bars count decisions whose money effect each method gets right.</p>
<div class="card">{chart(base, pr)}
<p class="small">Day-1 gate, set before the run: at least 90% of the validators' agreed readings must be exactly the expected reading on every field (outcome, type, condition, scope, share, KAEK, auction code). Result: {E(gate) or "not run yet"}. Hover a bar for details; the table below is the same data, decision by decision.</p></div>
<p>The four cases a word list cannot see: the same «ΑΝΑΣΤΕΛΛΕΙ» (suspends) with and without a guarantee condition (r01, r02); an order that covers only a 50% share (r03, r12); a rejected suspension application that still contains the word «αναστολή» (r04, r08); and an order about a different property whose code appears in the reasons (r06, r20).</p>
<div class="card" style="overflow-x:auto">{ruling_table(sett, base, pr)}</div>

<h2>The objection hold</h2>
<div class="timeline"><div><b>Paid in full</b><br>seen twice: the winner's deposit is <b>held</b>, not paid out</div><div><b>Registration</b><br>of the award summary seen twice: the objection period starts (60 days in law; minutes in the demo)</div><div><b>Objection pending?</b><br>the hold runs on until a ruling or the long stop</div><div><b>End</b><br>period over, objection rejected, or long stop: the deposit goes to the creditor. Annulment confirmed: everyone is refunded</div></div>
<p>This copies reality rather than adding friction: in Greek procedure the price is not handed to the creditor at once either; it is deposited until the distribution among creditors is settled. At the long stop the deposit goes to the creditor, because the award stands until a court annuls it.</p>
<h3>What wins when they disagree (highest first)</h3>
<ol>
<li>Money already paid out stays paid out: a settled auction reads nothing more.</li>
<li>Deadlines first: a reading or ruling stamped at or after the deadline that applies does not count.</li>
<li>A confirmed annulment refunds everyone, the winner too, whatever the record says («Paid in full» included).</li>
<li>A confirmed suspension refunds everyone before the payment is confirmed; once the deposit is held, it moves nothing.</li>
<li>The record: v1.1's rules; while held, «Cancelled» refunds everyone, «Suspended» and «No bidders» move nothing, an objection pending extends the hold, an objection dismissed ends it.</li>
<li>Rulings that move nothing never block a later one; among rulings, the first confirmed one that moves money decides.</li>
</ol>
<p class="small">Each line has its own test in <a href="{REPO}/blob/main/tests/v2/test_v2_precedence.py">tests/v2/test_v2_precedence.py</a>.</p>

<h2>Live on GenLayer Studio</h2>
<p>Seven fictional auctions, each in its own v2 contract: six with Greek records, one English control with hold 0 (exactly v1.1). Time is compressed: the 60-day objection period is 15 minutes, and «seen twice» means two readings at least 5 minutes apart.</p>
{live_section()}

<h2>The fictional decisions</h2>
<p class="small">Every page is watermarked «ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL»: invented court (Single-Member Court of First Instance of Velmora), invented parties (initials only), invented properties and land-registry codes. {rulings_list}</p>

<h2>Limits</h2>
<ul>
<li>Simplified for a demo; not a statement of Greek law. <b>A Greek lawyer has not yet reviewed these procedure claims.</b></li>
<li>Appeals: v2 treats a confirmed first-instance annulment as final. Some routes allow an appeal; that is not modelled.</li>
<li>Many suspensions are not court rulings (out-of-court debt settlement, creditor withdrawals). The record's status still covers those, as in v1.1.</li>
<li>Greek first-instance rulings are not published online in a consistent way, and published copies hide the land-registry code. A real deployment needs the notary or the platform to attach the ruling to the auction record. In the demo the ruling host is the same site as the record, so the escrow trusts that one host.</li>
<li>A ruling whose operative part prints no land-registry code moves nothing. Not every property is fully registered with the cadastre yet.</li>
<li>Conditional, partial and share-only orders move nothing: the record (or a person) decides what happens next.</li>
<li>The Greek phrase tables are written for this demo and have not been checked against real platform wording.</li>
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
<p>Every line v2 adds (green) or changes (red, then green) in the contract. {adds} lines added, {dels} lines changed or removed. The v1.1 file itself stays as it is in the repository.</p>
<p class="small"><a href="./">What changed in v2, in plain words</a> · <a href="{REPO}/compare/717ab88...main">Compare on GitHub</a></p></div></header>
<main><pre class="diff">{"".join(lines)}</pre></main>
<footer>Built by Brilliant Nodes on GenLayer. Fictional demo; test GEN only; not legal advice.</footer>
</div></body></html>
"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(index())
    (OUT / "diff.html").write_text(diff_page())
    print(json.dumps({"pages": ["docs/v2/index.html", "docs/v2/diff.html"]}))


if __name__ == "__main__":
    main()
