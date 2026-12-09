#!/usr/bin/env python3
"""Mutation check for contract v2: break contracts/auction_deposit_v2.py on
purpose, one change at a time, and confirm the tests catch every break.

    PYTHONPATH=. venv/bin/python tools/mutate_v2.py [--jobs 4]

Mutants: v1.1's 150 (tools/mutate.py) applied to v2, where a v1.1 line now
appears twice (read_record and read_ruling, _apply_reading and _apply_ruling)
each copy is broken separately, and the four lines v2 rewrote are broken in
their v2 form; then the v2 mutants below (Greek folding, the hold, rulings).
After the audit of 7 Dec 2026 the auditor's five surviving mutants and the
mutants of every fix (H1 identification by code or date, M2 idle rulings
giving way, L1 folding, L9 reasons) are added. After the second audit (also
7 Dec 2026) the second auditor's three surviving extra mutants and the
mutants of every fix (M-B the auction day, M-C rule 6 against the current
state and plain ruling addresses, M-D a suspension once the auction went
ahead, M-E the date in the operative part as a whole token) are added.
After the third audit (8 Dec 2026, v2.1) the third auditor's three surviving
mutants (F6) and the mutants of the two code fixes (F3 the auction code in
the order only and a date next to it, F4 a long decision keeps its order)
are added. After the final check (9 Dec 2026) its eight surviving mutants
(V, R, G, C, D, M, FF, HH; tests in tests/v2/test_v2_final.py) are added.
Every run writes a header line to the log with the sha256 of the contract
and of the tests it ran, so the log shows which code it tested.
Resumable: with --log FILE every result is appended to FILE as it comes, and
a rerun with the same FILE skips the mutants already there.
Each mutant runs tests/v2 and the whole v1.1 suite (tests/direct) against it
(AD2_CONTRACT and AD_CONTRACT). contracts/auction_deposit_v2.py itself is
never modified.
"""
import hashlib
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mutate as v11  # noqa: E402

SRC = (ROOT / "contracts" / "auction_deposit_v2.py").read_text()

# v1.1 mutants whose line v2 rewrote: the same break, on v2's line
ADAPTED = {
    "payment window not used for readings": ('    return _balance_due(t, s) if s["state"] == "WON_PENDING" else t["refund_by"]', '    return t["refund_by"]', 1),
    "refund_by not used for readings": ('    return _balance_due(t, s) if s["state"] == "WON_PENDING" else t["refund_by"]', '    return _balance_due(t, s) if s["state"] == "WON_PENDING" else 2**63', 1),
    "deadline through a reading not kept": ('            if s["_was"] in ("OPEN", "WON_PENDING", "HELD"):', '            if False:', None),
    "reading a settled auction": ('        if s["state"] not in ("OPEN", "WON_PENDING", "HELD"):\n            if s["_was"]', '        if False:\n            if s["_was"]', None),
}


def v11_mutants():
    out = []
    for name, old, new in v11.MUTANTS:
        if name in ADAPTED:
            old, new, occ = ADAPTED[name]
        else:
            occ = None
        n = SRC.count(old)
        if n == 1:
            out.append((f"v1.1: {name}", old, new, 1))
        elif occ is None and n > 1:
            for k in range(1, n + 1):
                out.append((f"v1.1: {name} (copy {k} of {n})", old, new, k))
        else:
            out.append((f"v1.1: {name}", old, new, occ))
    return out


NR = '{"kind": "NO_READING", "reason": '
V2 = [
    # A. Greek folding and tables
    ("fold not applied", '    return _fold(" ".join(s.split()).lower())', '    return " ".join(s.split()).lower()'),
    ("final sigma not folded", '"ς": "σ", ', ''),
    ("tonos on omicron kept", '"ό": "ο", ', ''),
    ("combining accents kept", '"" if "\\u0300" <= c <= "\\u036f" or c in GREEK_SPACING_MARKS else', '"" if c in GREEK_SPACING_MARKS else'),
    ("tables folded without lower case", '" ".join(_fold(x.lower()).split())', '" ".join(_fold(x).split())'),
    ("Greek status table missing", 'STATUS_TABLE = {**STATUS_TABLE, **{_folded((k,))[0]: v for k, v in GREEK_STATUS.items()}}', 'STATUS_TABLE = dict(STATUS_TABLE)'),
    ("Greek balance table missing", 'BALANCE_TABLE = {**BALANCE_TABLE, **{_folded((k,))[0]: v for k, v in GREEK_BALANCE.items()}}', 'BALANCE_TABLE = dict(BALANCE_TABLE)'),
    ("Greek status keys not folded", '{_folded((k,))[0]: v for k, v in GREEK_STATUS.items()}', '{k: v for k, v in GREEK_STATUS.items()}'),
    ("Greek status labels missing", 'STATUS_LABELS = STATUS_LABELS + _folded(', 'STATUS_LABELS = STATUS_LABELS + () and _folded('),
    ("Greek winner labels missing", 'WINNER_LABELS = WINNER_LABELS + _folded(', 'WINNER_LABELS = WINNER_LABELS + () and _folded('),
    ("Greek balance labels missing", 'BALANCE_LABELS = BALANCE_LABELS + _folded(', 'BALANCE_LABELS = BALANCE_LABELS + () and _folded('),
    ("Greek auction labels missing", 'AUCTION_LABELS = AUCTION_LABELS + _folded(', 'AUCTION_LABELS = AUCTION_LABELS + () and _folded('),
    ("Greek property labels missing", 'PROPERTY_LABELS = PROPERTY_LABELS + _folded(', 'PROPERTY_LABELS = PROPERTY_LABELS + () and _folded('),
    ("Greek qualifiers missing", 'QUALIFIERS = QUALIFIERS + _folded(', 'QUALIFIERS = QUALIFIERS + () and _folded('),
    # C. the record's registration and objection lines
    ("hold lines not read", '    return _hold_fields(ans, page, r) if t.get("hold_seconds") else r', '    return r'),
    ("hold prompt not used", '        ans = _parse_llm_json(gl.nondet.exec_prompt(_record_prompt(t, page)))', '        ans = _parse_llm_json(gl.nondet.exec_prompt(_prompt(t, page)))'),
    ("printed line left out accepted", '            if any(_norm_phrase(_line_value(pl, x, labels)) not in EMPTY_VALUES for x in lines):', '            if False:'),
    ("hold line label unchecked", '        if lab not in labels:\n            return ' + NR + '"N2_LABEL"}\n        at, end', '        if False:\n            return ' + NR + '"N2_LABEL"}\n        at, end'),
    ("hold line value not anchored", '        if at < 0:\n            return ' + NR + '"N2_NOT_ANCHORED"}\n        if any(x != at for x in lines)', '        if False:\n            return ' + NR + '"N2_NOT_ANCHORED"}\n        if any(x != at for x in lines)'),
    ("second hold line accepted", '        if any(x != at for x in lines) or _qualified_next(pl, end):', '        if _qualified_next(pl, end):'),
    ("qualified hold line accepted", '        if any(x != at for x in lines) or _qualified_next(pl, end):', '        if any(x != at for x in lines):'),
    ("hold lines read on a no-sale", '    if r["status"] != "COMPLETED":\n        return out', '    if False:\n        return out'),
    ("unknown hold phrase not unclear", '            out[key] = table.get(v, "UNCLEAR")', '            out[key] = table.get(v, empty)'),
    ("registration date not read", '        elif key == "registration" and _is_date(v):', '        elif False:'),
    ("date month unchecked", ' and 1 <= int(m) <= 12', ''),
    ("date day unchecked", ' and 1 <= int(d) <= 31', ''),
    ("date year length unchecked", 'return len(y) == 4 and ', 'return '),
    ("hold line value from the shortest label", 'lab = max((x for x in labels if rest.startswith(x)), key=len, default="")', 'lab = min((x for x in labels if rest.startswith(x)), key=len, default="")'),
    ("hold fields unchecked", '        if rg not in REGISTRATIONS or ob not in OBJECTIONS:', '        if False:'),
    ("hold fields with a no-sale accepted", '        if (out["status"] == "COMPLETED") != (rg != "" and ob != ""):', '        if False:'),
    ("hold fields dropped", '        out = {**out, "registration": rg, "objection": ob}', '        pass'),
    ("hold fields not compared", '    if (a.get("registration", ""), a.get("objection", "")) != (b.get("registration", ""), b.get("objection", "")):', '    if False:'),
    ("hold fields not in the key", '        return ["COMPLETED", r["winner"], r["balance"], r["registration"], r["objection"]]', '        return ["COMPLETED", r["winner"], r["balance"]]'),
    ("unclear hold field confirms", '        if "UNCLEAR" in (r["registration"], r["objection"]):\n            return None', '        if False:\n            return None'),
    # C. the hold engine
    ("hold not used", '    elif balance == "PAID_IN_FULL" and t.get("hold_seconds", 0) > 0:', '    elif False:'),
    ("held state not routed", '    if s["state"] == "HELD":\n        _confirm_held(t, s, key, at, pays)\n        return', '    if False:\n        _confirm_held(t, s, key, at, pays)\n        return'),
    ("hold_from payment ignored", '        if t["hold_from"] == "payment":', '        if False:'),
    ("registration ignored", '    if reg == "REGISTERED" and s["hold_start"] == 0:', '    if False:'),
    ("registration restarts the period", '    if reg == "REGISTERED" and s["hold_start"] == 0:', '    if reg == "REGISTERED":'),
    ("objection ignored", '    elif obj == "PENDING" and s["objection"] != "PENDING":', '    elif False:'),
    ("dismissal ignored", '    elif obj == "DISMISSED" and s["objection"] == "PENDING":', '    elif False:'),
    ("dismissal does not release", '        _log(s, at, "OBJECTION", "the record shows the objection dismissed")\n        _release_if_due(t, s, at, pays)', '        _log(s, at, "OBJECTION", "the record shows the objection dismissed")'),
    ("cancelled while held ignored", '    if key[0] == "CANCELLED":', '    if False:'),
    ("suspended while held refunds", '    if key[0] == "CANCELLED":', '    if key[0] in NO_SALE:'),
    ("another winner while held accepted", '    elif key[0] == "COMPLETED" and key[1] == s["winner"] and len(key) == 5:', '    elif key[0] == "COMPLETED" and len(key) == 5:'),
    ("objection does not extend the hold", '    if s["objection"] == "PENDING" or s["hold_start"] == 0:', '    if s["hold_start"] == 0:'),
    ("period runs before it starts", '    if s["objection"] == "PENDING" or s["hold_start"] == 0:', '    if s["objection"] == "PENDING":'),
    ("long stop does not cap", '    return min(s["hold_start"] + t["hold_seconds"], _longstop(t, s))', '    return s["hold_start"] + t["hold_seconds"]'),
    ("long stop from the win", '    return s["paid_at"] + t["longstop_seconds"]', '    return s["winner_at"] + t["longstop_seconds"]'),
    ("hold end not a deadline for readings", '    if s["state"] == "HELD":\n        return _hold_end(t, s)', '    if False:\n        return _hold_end(t, s)'),
    ("hold never ends", '    elif s["state"] == "HELD" and now >= _hold_end(t, s) + GRACE_SECONDS:', '    elif False:'),
    ("hold ends without grace", '    elif s["state"] == "HELD" and now >= _hold_end(t, s) + GRACE_SECONDS:', '    elif s["state"] == "HELD" and now >= _hold_end(t, s):'),
    ("long stop reason never given", '        if s["objection"] == "PENDING" or s["hold_start"] == 0 or _hold_end(t, s) == _longstop(t, s):', '        if False:'),
    ("release pays the winner back", '    _pay_bidder(s, pays, s["winner"], "creditor", f"{why}: the deposit goes', '    _pay_bidder(s, pays, s["winner"], "bidder", f"{why}: the deposit goes'),
    ("release before the period ends", '    if s["state"] == "HELD" and s["objection"] != "PENDING" and s["hold_start"] and at >= _hold_end(t, s):', '    if s["state"] == "HELD" and s["objection"] != "PENDING" and s["hold_start"]:'),
    ("held auction cannot be read", '("OPEN", "WON_PENDING", "HELD"):\n            if s["_was"] in ("OPEN", "WON_PENDING", "HELD"):\n                self._commit(a, s, held, 0, pays)\n                return {"ok": True, "read": False, "note": "a deadline applied: " + s["settled_reason"], "auction": self.get_auction(auction_id)}\n            raise gl.vm.UserError("the auction is " + s["state"])\n        frozen',
     '("OPEN", "WON_PENDING"):\n            if s["_was"] in ("OPEN", "WON_PENDING", "HELD"):\n                self._commit(a, s, held, 0, pays)\n                return {"ok": True, "read": False, "note": "a deadline applied: " + s["settled_reason"], "auction": self.get_auction(auction_id)}\n            raise gl.vm.UserError("the auction is " + s["state"])\n        frozen'),
    # terms
    ("kaek form unchecked in terms", '    if not isinstance(t["kaek"], str) or (t["kaek"] != "" and _kaek(t["kaek"]) == ""):', '    if False:'),
    ("share unchecked in terms", '    if _int_in(t["share_percent"], 1, 100) is None:', '    if False:'),
    ("share without kaek", '    if t["kaek"] == "" and t["share_percent"] != 100:', '    if False:'),
    ("hold of any length", '    if _int_in(h, 0, MAX_HORIZON_SECONDS) is None or 0 < h < 2 * c:', '    if _int_in(h, 0, MAX_HORIZON_SECONDS) is None:'),
    ("hold without bounds", '    if _int_in(h, 0, MAX_HORIZON_SECONDS) is None or 0 < h < 2 * c:', '    if 0 < h < 2 * c:'),
    ("long stop without a hold", '        if t["longstop_seconds"] != 0:', '        if False:'),
    ("long stop too short", '_int_in(t["longstop_seconds"], h + 2 * c, MAX_HORIZON_SECONDS)', '_int_in(t["longstop_seconds"], h, MAX_HORIZON_SECONDS)'),
    ("long stop without bound", '_int_in(t["longstop_seconds"], h + 2 * c, MAX_HORIZON_SECONDS)', '_int_in(t["longstop_seconds"], h + 2 * c, 2**63)'),
    ("hold_from unchecked", '    if t["hold_from"] not in HOLD_FROM:', '    if False:'),
    ("v2 terms unchecked", '            p = _v2_terms_problem(t)', '            p = ""'),
    ("v2 terms only with a kaek", '        v2 = (kaek, share_percent, hold_seconds, longstop_seconds, hold_from, auction_day) != ("", 100, 0, 0, "registration", "")', '        v2 = bool(kaek)'),
    ("v2 terms always", '        v2 = (kaek, share_percent, hold_seconds, longstop_seconds, hold_from, auction_day) != ("", 100, 0, 0, "registration", "")', '        v2 = True'),
    ("kaek spaces kept in terms", '"kaek": "".join(kaek.split()) if isinstance(kaek, str) else kaek', '"kaek": kaek'),
    # B. reading a ruling
    ("kaek spaces kept", '    s = "".join(v.split())\n    head', '    s = v\n    head'),
    ("kaek of any length", '    if len(head) != KAEK_DIGITS or any(c not in DIGITS for c in head):', '    if any(c not in DIGITS for c in head):'),
    ("kaek of any characters", '    if len(head) != KAEK_DIGITS or any(c not in DIGITS for c in head):', '    if len(head) != KAEK_DIGITS:'),
    ("kaek suffix of any parts", '        if len(parts) != 2 or any(', '        if any('),
    ("kaek suffix of any length", 'any(not 1 <= len(x) <= 4 or', 'any(not 1 <= len(x) or'),
    ("kaek suffix of any characters", ' or any(c not in DIGITS for c in x) for x in parts):', ' for x in parts):'),
    ("ruling page kind unchecked", '    if str(ans.get("page_kind", "")).strip().lower() != "court_ruling":', '    if False:'),
    ("no operative part accepted", '    if h < 0:\n        return ' + NR + '"R2_NO_OPERATIVE_PART"}', '    if False:\n        return ' + NR + '"R2_NO_OPERATIVE_PART"}'),
    ("first operative heading", '    h = max(page_n.rfind(x) for x in OPERATIVE_HEADINGS)', '    h = max(page_n.find(x) for x in OPERATIVE_HEADINGS)'),
    ("quote anywhere on the page", '    if len(quote) < MIN_QUOTE or quote not in op:', '    if len(quote) < MIN_QUOTE or quote not in page_n:'),
    ("short quote accepted", '    if len(quote) < MIN_QUOTE or quote not in op:', '    if quote not in op:'),
    ("outcome unchecked", 'if outcome not in RULING_OUTCOMES or kind not in', 'if kind not in'),
    ("type unchecked", ' or kind not in RULING_TYPES or cond not in', ' or cond not in'),
    ("conditional unchecked", ' or cond not in ("yes", "no") or scope not in RULING_SCOPES or share is None:', ' or scope not in RULING_SCOPES or share is None:'),
    ("scope unchecked", ' or scope not in RULING_SCOPES or share is None:', ' or share is None:'),
    ("share unchecked", ' or scope not in RULING_SCOPES or share is None:', ' or scope not in RULING_SCOPES:'),
    ("scope and share may disagree", '    if (scope == "WHOLE") != (share == 100):\n        return ' + NR + '"R2_FORMAT"}', '    if False:\n        return ' + NR + '"R2_FORMAT"}'),
    ("kaek anywhere on the page", '        if not _token_on_page(op, k_raw):', '        if not _token_on_page(page_n, k_raw):'),
    ("kaek not anchored", '        if not _token_on_page(op, k_raw):', '        if False:'),
    ("kaek form unchecked", '        kaek = _kaek(k_raw)\n        if kaek == "":', '        kaek = "".join(k_raw.split())\n        if kaek == "":'),
    ("auction code form unchecked", '        auction = _code(a_raw) or ""', '        auction = a_raw.upper()'),
    ("auction code not anchored", '        if not _token_on_page(page_n, a_raw):\n            return ' + NR + '"R2_NOT_ANCHORED"}', '        if False:\n            return ' + NR + '"R2_NOT_ANCHORED"}'),
    ("conditional inverted", '"conditional": cond == "yes"', '"conditional": cond == "no"'),
    ("dark ruling page read", '    if page.strip() == "":\n        return ' + NR + '"R1_PAGE_DARK"}', '    if False:\n        return ' + NR + '"R1_PAGE_DARK"}'),
    ("unknown ruling reason accepted", '        if r.get("reason") not in RULING_NO_READING:', '        if False:'),
    ("ruling outcome unchecked", 'if out["outcome"] not in RULING_OUTCOMES or out["type"]', 'if out["type"]'),
    ("ruling type unchecked", ' or out["type"] not in RULING_TYPES or out["scope"]', ' or out["scope"]'),
    ("ruling scope unchecked", ' or out["scope"] not in RULING_SCOPES:', ':'),
    ("ruling conditional any type", 'if not isinstance(out["conditional"], bool) or ', 'if '),
    ("ruling share unchecked", '_int_in(out["share"], 1, 100) is None or (out', '(out'),
    ("ruling scope and share may disagree", ' or (out["scope"] == "WHOLE") != (out["share"] == 100):', ':'),
    ("ruling kaek unchecked", '    if not isinstance(out["kaek"], str) or (out["kaek"] != "" and _kaek(out["kaek"]) != out["kaek"]):', '    if False:'),
    ("ruling auction unchecked", '    if not isinstance(out["auction"], str) or (out["auction"] != "" and _code(out["auction"]) != out["auction"]):', '    if False:'),
] + [(f"ruling {f} not compared", '    return all(a[k] == b[k] for k in ("outcome", "type", "conditional", "scope", "share", "kaek", "auction", "date"))',
      '    return all(a[k] == b[k] for k in ' + repr(tuple(x for x in ("outcome", "type", "conditional", "scope", "share", "kaek", "auction", "date") if x != f))
      .replace("'", '"') + ')') for f in ("outcome", "type", "conditional", "share", "kaek", "auction", "date")] + [
    # B. the effect
    ("no kaek reason lost", '    if r["kaek"] == "":\n        return "NONE", "the operative part prints no land-registry code"', '    if False:\n        return "NONE", "the operative part prints no land-registry code"'),
    ("kaek not compared", '    if r["kaek"] != t["kaek"]:', '    if False:'),
    ("kaek root accepted", '    if r["kaek"] != t["kaek"]:', '    if not t["kaek"].startswith(r["kaek"]):'),
    ("auction not compared", '    if r["auction"] != "" and r["auction"] != t["auction_id"].upper():', '    if False:'),
    ("ruling without an auction code refused", '    if r["auction"] != "" and r["auction"] != t["auction_id"].upper():', '    if r["auction"] != t["auction_id"].upper():'),
    ("any rejection clears", '    if r["type"] == "ANNULMENT" and r["outcome"] in ("REJECTS", "INADMISSIBLE"):', '    if r["outcome"] in ("REJECTS", "INADMISSIBLE"):'),
    ("inadmissible does not clear", 'r["outcome"] in ("REJECTS", "INADMISSIBLE"):', 'r["outcome"] in ("REJECTS",):'),
    ("partial grants", '    if r["outcome"] != "GRANTS":', '    if r["outcome"] not in ("GRANTS", "PARTIAL"):'),
    ("condition ignored", '    if r["conditional"]:\n        return "NONE"', '    if False:\n        return "NONE"'),
    ("share ignored", '    if r["scope"] == "SHARE" and r["share"] != t["share_percent"]:', '    if False:'),
    ("any share refused", '    if r["scope"] == "SHARE" and r["share"] != t["share_percent"]:', '    if r["scope"] == "SHARE":'),
    ("other decisions suspend", '    if r["type"] == "SUSPENSION":', '    if r["type"] in ("SUSPENSION", "OTHER"):'),
    ("suspension read as annulment", '        return "SUSPENDS", "the court suspends the auction"', '        return "ANNULS", "the court suspends the auction"'),
    ("annulment read as suspension", '        return "ANNULS", "the court annuls the auction"', '        return "SUSPENDS", "the court annuls the auction"'),
    # B. rulings move money
    ("ruling before close counts", '    if r["kind"] != "READ" or at < t["deposits_close"]:', '    if r["kind"] != "READ":'),
    ("ruling deadline ignored", '    if at >= _due(t, s):\n        _log(s, at, "IGNORED", "a ruling stamped', '    if False:\n        _log(s, at, "IGNORED", "a ruling stamped'),
    ("ruling run kept after confirming", '            del runs[slot]', '            pass'),
    ("ruling run limit ignored", '    if run is None and len(runs) >= MAX_RULING_RUNS:', '    if False:'),
    ("ruling run limit blocks waiting rulings", '    if run is None and len(runs) >= MAX_RULING_RUNS:', '    if len(runs) >= MAX_RULING_RUNS:'),
    ("annulment ignored while held", '    if effect == "ANNULS":\n        after', '    if effect == "ANNULS" and s["state"] != "HELD":\n        after'),
    ("suspension refunds while held", '    elif effect == "SUSPENDS" and s["state"] == "HELD":', '    elif False:'),
    ("suspension ignored", '    elif effect == "SUSPENDS":\n        after', '    elif False:\n        after'),
    ("objection ruling ignored", '    elif effect == "CLEARS_OBJECTION" and s["state"] == "HELD" and s["objection"] == "PENDING":', '    elif False:'),
    ("objection ruling does not release", '        _log(s, at, "OBJECTION", f"a confirmed ruling ends the objection: {why}")\n        _release_if_due(t, s, at, pays)', '        _log(s, at, "OBJECTION", f"a confirmed ruling ends the objection: {why}")'),
    ("rulings without a kaek read", '        if not t.get("kaek"):', '        if False:'),
    ("ruling hosts not checked", '        p = _url_problem(url, json.loads(self.ruling_hosts_json))', '        p = ""'),
    ("ruling validator agrees blindly", '            return _same_ruling(leader, _read_ruling(url))', '            return True'),
    ("ruling stamped at the auction clock", '        _apply_ruling(t, s, url, r, stamp, pays)', '        _apply_ruling(t, s, url, r, now, pays)'),
    ("ruling hosts default empty", ' else list(hosts)', ' else []'),
    ("ruling host problems ignored", '                raise gl.vm.UserError("ruling_hosts: " + p)', '                pass'),
    ("duplicate ruling hosts", ' or len(set(r_hosts)) != len(r_hosts):', ':'),
    # ---- after the audit of 7 Dec 2026: the auditor's five surviving mutants, in the fixed code
    ("audit M5: a stale record re-opens a ruled objection", '    if obj == "PENDING" and s["objection"] == "RULED":', '    if False:'),
    ("audit M6: KAEK flat suffix parts limited to 3 digits", 'any(not 1 <= len(x) <= 4 or', 'any(not 1 <= len(x) <= 3 or'),
    ("audit M9: registration date accepts day 0", ' and 1 <= int(d) <= 31', ' and 0 <= int(d) <= 31'),
    ("audit M10: MAX_RULING_RUNS 8 -> 9", 'MAX_RULING_RUNS = 8', 'MAX_RULING_RUNS = 9'),
    ("audit M11: a larger-share ruling applies to a smaller-share auction", '    if r["scope"] == "SHARE" and r["share"] != t["share_percent"]:', '    if r["scope"] == "SHARE" and r["share"] < t["share_percent"]:'),
    # ---- H1: which auction
    ("H1: a ruling naming no auction moves money", '    if r["auction"] == "" and r["date"] == "":\n        return "NONE"', '    if False:\n        return "NONE"'),
    ("H1: the auction date not compared", '    if r["auction"] == "" and r["date"] != _auction_day(t):', '    if False:'),
    ("H1/F3: the date not read when the order prints a code (as before v2.1)", '    if d_raw != "":\n        # the date must stand', '    if auction == "" and d_raw != "":\n        # the date must stand'),
    ("H1: the date not anchored", ' and _token_on_page(op, d_raw)', ''),
    ("H1: the date text not limited", '        in_op = len(d_raw) <= MAX_DATE_TEXT and ', '        in_op = '),
    ("H1: two dates accepted", '        if len(found) != 1:', '        if len(found) == 0:'),
    ("H1: the date not checked from other nodes", ' or (out["date"] != "" and _dates_in(out["date"]) != [out["date"]]):', ':'),
    ("H1: the date not in the ruling's key", ' r["auction"], r["date"]]', ' r["auction"]]'),
    ("H1: Greek summer time ignored", '    offset = 3 if marks[0] <= ts < marks[1] else 2', '    offset = 2'),
    ("H1: Greek time read as UTC", '    offset = 3 if marks[0] <= ts < marks[1] else 2', '    offset = 0'),
    ("H1: summer time from the wrong Sunday", '(last.weekday() + 1) % 7', 'last.weekday() % 7'),
    ("H1: the auction day from refund_by", '    return t.get("auction_day") or _greek_day(t["deposits_close"])', '    return t.get("auction_day") or _greek_day(t["refund_by"])'),
    ("H1: an impossible date accepted", '    except ValueError:\n        return ""', '    except ValueError:\n        return f"{y}-{m:02d}-{int(d):02d}"'),
    ("H1: a two-digit year accepted", '    if len(y) != 4 or not 1 <= len(d) <= 2', '    if not 1 <= len(d) <= 2'),
    ("H1: month names not read", '        if i + 2 < len(words) and words[i + 1] in MONTHS:', '        if False:'),
    ("H1: ordinal endings not stripped", '                if d.endswith(end) and d[: -len(end)] != "":', '                if False:'),
    ("H1: day and month swapped", '(parts[0], parts[1], parts[2]) if len(parts[0]) == 4 else (parts[2], parts[1], parts[0])', '(parts[0], parts[1], parts[2]) if len(parts[0]) == 4 else (parts[2], parts[0], parts[1])'),
    # ---- M2: rulings that move nothing give way
    ("M2: idle rulings never give way", '        idle = sorted((x["at"], u) for u, x in runs.items() if not _moves_money(s, x["effect"]))', '        idle = []'),
    ("M2: money-moving rulings give way", '        idle = sorted((x["at"], u) for u, x in runs.items() if not _moves_money(s, x["effect"]))', '        idle = sorted((x["at"], u) for u, x in runs.items())'),
    ("M2: only rulings that never move money give way (as before the second audit)", 'if not _moves_money(s, x["effect"]))', 'if x["effect"] == "NONE")'),
    ("M2: the newest idle ruling gives way", '        del runs[idle[0][1]]', '        del runs[idle[-1][1]]'),
    # ---- L1: folding
    ("L1: polytonic letters not folded", 'GREEK_FOLD.update({POLYTONIC[i]: POLYTONIC[i + 1] for i in range(0, len(POLYTONIC), 2)})', 'pass'),
    ("L1: spacing marks kept", ' or c in GREEK_SPACING_MARKS else', ' else'),
    # ---- L9: reasons
    ("L9: ruled objection reason lost", '        elif s["objection"] == "RULED":\n', '        elif False:\n'),
    ("L9: record-dismissed reason lost", '        elif s["objection"] == "DISMISSED":\n', '        elif False:\n'),
    # ---- after the second audit of 7 Dec 2026: the second auditor's three surviving extra mutants, in the fixed code
    ("audit2 (a): the month's length unchecked", '                if 1 <= len(m) <= 2 and _ymd(y, int(m), d):', '                if _ymd(y, int(m), d):'),
    ("audit2 (i): objection rulings always give way", '        return s["state"] == "HELD" and s["objection"] == "PENDING"', '        return False'),
    ("audit2 (j): the date anchored on the whole page", ' and _token_on_page(op, d_raw)', ' and _token_on_page(page_n, d_raw)'),
    # ---- M-B: the auction's own day
    ("M-B: auction_day ignored", '    return t.get("auction_day") or _greek_day(t["deposits_close"])', '    return _greek_day(t["deposits_close"])'),
    ("M-B: auction_day form unchecked", '        if not _is_ymd(d):', '        if False:'),
    ("M-B: auction_day before the close accepted", '        if not _greek_day(t["deposits_close"]) <= d <= _greek_day(', '        if not d <= _greek_day('),
    ("M-B: auction_day without an upper bound", ' <= d <= _greek_day(t["deposits_close"] + MAX_AUCTION_DAY_AFTER_CLOSE * 86400):', ' <= d:'),
    ("M-B: auction_day 30 days after the close at most", 'MAX_AUCTION_DAY_AFTER_CLOSE = 31', 'MAX_AUCTION_DAY_AFTER_CLOSE = 30'),
    ("M-B: auction_day without a kaek", '        if t["kaek"] == "":\n            return "auction_day needs a kaek"', '        if False:\n            return "auction_day needs a kaek"'),
    ("M-B: auction_day not in the v2 switch", ', hold_from, auction_day) != ("", 100, 0, 0, "registration", "")', ', hold_from) != ("", 100, 0, 0, "registration")'),
    ("M-B: the default auction day not stored", '            if t["auction_day"] == "" and t["kaek"]:', '            if False:'),
    ("M-B: auction_day spaces kept", '"auction_day": auction_day.strip() if isinstance(auction_day, str) else auction_day', '"auction_day": auction_day'),
    ("M-B: a date of any length accepted as YYYY-MM-DD", '    return (isinstance(d, str) and len(d) == 10 and ', '    return (isinstance(d, str) and '),
    ("M-B: an impossible YYYY-MM-DD accepted", '            and _ymd(d[:4], int(d[5:7]), d[8:]) == d)', '            and _ymd(d[:4], int(d[5:7]), d[8:]) != "x")'),
    # ---- M-C: rule 6 against the current state; plain ruling addresses
    ("M-C: suspensions keep their slot while held or after the auction went ahead", '        return s["state"] == "OPEN" and not _went_ahead(s)', '        return True'),
    ("M-C: objection rulings never give way", '        return s["state"] == "HELD" and s["objection"] == "PENDING"', '        return True'),
    ("M-C: annulments give way", '    if effect == "ANNULS":\n        return True', '    if effect == "ANNULS":\n        return False'),
    ("M-C: ruling address form unchecked", '        p = _ruling_url_problem(url)', '        p = ""'),
    ("M-C: upper-case host accepted", '    if host != host.lower():', '    if False:'),
    ("M-C: trailing slash accepted", '    if path == "" or path.endswith("/"):', '    if path == "":'),
    ("M-C: %-escapes accepted", '    if any(c not in RULING_PATH_CHARS for c in path):', '    if False:'),
    ("M-C: dot segments accepted", '    if any(seg in ("", ".", "..") for seg in path.split("/")):', '    if any(seg == "" for seg in path.split("/")):'),
    ("M-C: empty segments accepted", '    if any(seg in ("", ".", "..") for seg in path.split("/")):', '    if any(seg in (".", "..") for seg in path.split("/")):'),
    ("M-C: waiting slot by the address as written", '    slot = _ruling_slot(url)\n', '    slot = url\n'),
    ("M-C: run key by the address as written", '    return [_ruling_slot(url), r["outcome"]', '    return [url, r["outcome"]'),
    ("M-C: .htm not stripped", '    for end in (".html", ".htm"):', '    for end in (".html",):'),
    ("M-C: /index not stripped", '    if url.endswith("/index"):', '    if False:'),
    ("M-C: index stripped without its slash", '    if url.endswith("/index"):\n        url = url[: -len("/index")]', '    if url.endswith("index"):\n        url = url[: -len("index")]'),
    # ---- M-D: a suspension once the auction went ahead
    ("M-D: suspension refunds after the record showed the auction completed", '    elif effect == "SUSPENDS" and _went_ahead(s):', '    elif False:'),
    ("M-D: completed reading not recorded", '        s["went_ahead"] = at  #', '        pass  #'),
    ("M-D: only a confirmed winner counts as went ahead", '    return bool(s.get("went_ahead")) or s["state"] in ("WON_PENDING", "HELD")', '    return s["state"] in ("WON_PENDING", "HELD")'),
    ("M-D: any reading counts as went ahead", '    if key[0] == "COMPLETED" and "rulings" in s', '    if "rulings" in s'),
    ("M-D: went ahead counted before deposits close", '    if at < t["deposits_close"]:\n        return  # before the auction: nothing to count', '    if at < t["deposits_close"] and False:\n        return  # before the auction: nothing to count'),
    # ---- M-E: the date in the operative part, as a whole token
    ("M-E: the date a substring of the operative part", ' and _token_on_page(op, d_raw)', ' and d_raw in op'),
    # ---- after the third audit of 8 Dec 2026 (v2.1): the third auditor's three surviving mutants (F6)
    ("audit3 A5: a ruling stamped exactly at the deadline counts", '    if at >= _due(t, s):\n        _log(s, at, "IGNORED", "a ruling stamped', '    if at > _due(t, s):\n        _log(s, at, "IGNORED", "a ruling stamped'),
    ("audit3 A13: the long-stop reason lost after a late registration", ' or _hold_end(t, s) == _longstop(t, s):', ':'),
    ("audit3 A16: the auction day stored without a kaek", 'if t["auction_day"] == "" and t["kaek"]:', 'if t["auction_day"] == "":'),
    # ---- F3: the auction code in the order only; a date next to the code
    ("F3: a code from the reasons accepted", '        if not _token_on_page(op, a_raw):\n            auction = ""', '        if False:\n            auction = ""'),
    ("F3: a code from the reasons refused as no reading", '        if not _token_on_page(op, a_raw):\n            auction = ""', '        if not _token_on_page(op, a_raw):\n            return ' + NR + '"R2_NOT_ANCHORED"}'),
    ("F3: with a code, a date from the reasons refused", '        if auction == "" and not in_op:', '        if not in_op:'),
    ("F3: with a code, a date from the reasons read", '        if in_op:\n            found = _dates_in(d_raw)', '        if True:\n            found = _dates_in(d_raw)'),
    ("F3: this code with another date moves money", '    if r["auction"] != "" and r["date"] != "" and r["date"] != _auction_day(t):', '    if False:'),
    ("F3: a reading with a code and a date refused", '(out["date"] != "" and _dates_in(out["date"]) != [out["date"]])', '(out["date"] != "" and (out["auction"] != "" or _dates_in(out["date"]) != [out["date"]]))'),
    ("F3: the prompt asks for the code from the whole decision", 'code of the auction the operative part decides about, copied exactly as the operative part prints it', 'code the decision gives for the auction it concerns, copied exactly as printed'),
    ("F3: the prompt asks for the date from the whole decision", 'held or is to be held, copied exactly as the operative part prints it', 'held or is to be held, copied exactly as the decision prints it'),
    # ---- F4: a long decision keeps its order
    ("F4: rulings cut like records", '    page = _fetch_ruling(url)', '    page = _fetch(url)'),
    ("F4: a long page kept whole", '    if len(text) <= PAGE_CHARS:\n        return text\n    h = _operative_start(text)', '    if True:\n        return text\n    h = _operative_start(text)'),
    ("F4: a page with no heading kept whole", '        return _clean_page(text)  # no operative heading', '        return text  # no operative heading'),
    ("F4: an order too long to keep is cut", '    if room < 0:\n        return TOO_LONG', '    if room < 0:\n        return head + CUT + op'),
    ("F4: the start not kept", '    head = _line_cut(text[:min(RULING_HEAD_CHARS, h)], keep_end=False)', '    head = ""'),
    ("F4: the text before the heading not kept", '    before = _line_cut(text[max(len(head), h - room):h], keep_end=True) if room > 0 else ""', '    before = ""'),
    ("F4: the first heading taken, not the last", '    h = max(flat.rfind(x) for x in OPERATIVE_HEADINGS)', '    h = max(flat.find(x) for x in OPERATIVE_HEADINGS)'),
    ("F4: the heading's place in the folded text, not the raw text", '    return where[h] if h >= 0 else -1', '    return h if h >= 0 else -1'),
    ("F4: white space not collapsed", '            if not space:\n                chars.append(" ")', '            if True:\n                chars.append(" ")'),
    ("F4: the heading compared without folding", '        f = _fold(c.lower())\n', '        f = c\n'),
    ("F4: a piece cut mid-line at its start", '            return text[i + 1:] if keep_end else text[:i]', '            return text[i - 5:] if keep_end else text[:i]'),
    ("F4: the kept start ten times longer", 'RULING_HEAD_CHARS = 2500', 'RULING_HEAD_CHARS = 25000'),
    # ---- after the final check of 9 Dec 2026: its eight surviving mutants (tests/v2/test_v2_final.py)
    ("final V: the code in the order matched as a plain substring", '        if not _token_on_page(op, a_raw):\n            auction = ""', '        if a_raw not in op:\n            auction = ""'),
    ("final R: the heading search collapses ASCII white space only", '        if c.isspace():', '        if c in " \\t\\n\\r":'),
    ("final G: a marker line not stripped from a decision page", '    text = str(text or "").replace(PAGE_BEGIN, " ").replace(PAGE_END, " ").replace("=====", " ")', '    text = str(text or "").replace(PAGE_BEGIN, " ").replace(PAGE_END, " ")'),
    ("final C: the cut mark not counted in the budget", '    room = PAGE_CHARS - len(head) - len(CUT) - len(op)', '    room = PAGE_CHARS - len(head) - len(op)'),
    ("final D: no room left read as too long", '    if room < 0:\n        return TOO_LONG', '    if room <= 0:\n        return TOO_LONG'),
    ("final M: a page of exactly the limit cut", '    if len(text) <= PAGE_CHARS:\n        return text\n    h = _operative_start(text)', '    if len(text) < PAGE_CHARS:\n        return text\n    h = _operative_start(text)'),
    ("final FF: a dropped mark ends a white-space run", '        if f:\n            space = False', '        if True:\n            space = False'),
    ("final HH: the kept start not stopped at the heading", '    head = _line_cut(text[:min(RULING_HEAD_CHARS, h)], keep_end=False)', '    head = _line_cut(text[:RULING_HEAD_CHARS], keep_end=False)'),
]

EQUIVALENT_V2 = [
    # An empty copied value is handled before anchoring (the EMPTY_VALUES check above), so this branch is never reached.
    ("empty hold line value not empty", '        if v in EMPTY_VALUES:\n            out[key] = empty', '        if False:\n            out[key] = empty'),
    # With no start the hold ends only at the long stop, and nothing stamped at or after the long stop is processed.
    ("release without a start", '    if s["state"] == "HELD" and s["objection"] != "PENDING" and s["hold_start"] and at >= _hold_end(t, s):', '    if s["state"] == "HELD" and s["objection"] != "PENDING" and at >= _hold_end(t, s):'),
    # Scope and share are tied (WHOLE exactly when share is 100) in every checked reading, so comparing share compares scope.
    ("ruling scope not compared", '    return all(a[k] == b[k] for k in ("outcome", "type", "conditional", "scope", "share", "kaek", "auction", "date"))', '    return all(a[k] == b[k] for k in ("outcome", "type", "conditional", "share", "kaek", "auction", "date"))'),
    # Runs are kept per address, so the address inside the run's key never decides anything.
    ("ruling key without the address", '    return [_ruling_slot(url), r["outcome"]', '    return [r["outcome"]'),
    # _release_if_due is only called right after a pending objection ended, so its objection test is belt and braces.
    ("release with an objection pending", ' and s["objection"] != "PENDING" and s["hold_start"] and at >= _hold_end(t, s):', ' and s["hold_start"] and at >= _hold_end(t, s):'),
]


def tests_sha256() -> str:
    h = hashlib.sha256()
    for f in sorted(p for p in (ROOT / "tests").rglob("*.py") if "__pycache__" not in p.parts):
        h.update(str(f.relative_to(ROOT)).encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()


def nth_replace(src, old, new, k):
    i = -1
    for _ in range(k):
        i = src.find(old, i + 1)
        if i < 0:
            return None
    return src[:i] + new + src[i + len(old):]


def run_one(i, name, path, env):
    # one pytest run over both suites, the one most likely to catch the break first (-x stops at the first failure)
    e = {**env, "AD_CONTRACT": str(path), "AD2_CONTRACT": str(path)}
    order = ["tests/direct", "tests/v2"] if name.startswith("v1.1") else ["tests/v2", "tests/direct"]
    r = subprocess.run([sys.executable, "-m", "pytest", *order, "-q", "-x", "-p", "no:cacheprovider"], cwd=ROOT, env=e,
                       capture_output=True, text=True)
    return i, name, r.returncode != 0


def main() -> int:
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    tmp = Path(tempfile.mkdtemp(prefix="ad2-mutants-"))
    mutants = v11_mutants() + [(f"v2: {n}", o, w, 1) for n, o, w in V2]
    work = []
    for i, (name, old, new, k) in enumerate(mutants, 1):
        n = SRC.count(old)
        if n == 0 or (k == 1 and n != 1 and "copy" not in name):
            print(f"SETUP ERROR  {i} {name}: pattern found {n} times")
            return 2
        if only and only not in name:
            continue
        path = tmp / f"mutant_{i:03d}.py"
        path.write_text(nth_replace(SRC, old, new, k))
        work.append((i, name, path))
    logf = Path(sys.argv[sys.argv.index("--log") + 1]) if "--log" in sys.argv else None
    done = {}
    if logf and logf.exists():
        for line in logf.read_text().splitlines():
            parts = line.split(None, 2)
            if len(parts) == 3 and parts[0] in ("caught", "MISSED") and parts[1].isdigit():
                done[(int(parts[1]), parts[2])] = parts[0] == "caught"
    if "--list" in sys.argv:
        print(f"{len(work)} mutants ({len(done)} already in the log)")
        return 0
    if logf:
        with logf.open("a") as f:
            f.write(f"# run {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())} UTC: contracts/auction_deposit_v2.py sha256 "
                    f"{hashlib.sha256(SRC.encode('utf-8')).hexdigest()}, tests sha256 {tests_sha256()} "
                    f"(every .py file under tests/, in path order); mutants to run now: {len([w for w in work if (w[0], w[1]) not in done])}\n")
    caught = sum(1 for i, name, _p in work if done.get((i, name)))
    for i, name, _p in work:
        if (i, name) in done:
            print(f"{'caught ' if done[(i, name)] else 'MISSED '} {i:3d} {name} (from the log)", flush=True)
    todo = [w for w in work if (w[0], w[1]) not in done]
    with ThreadPoolExecutor(jobs) as ex:
        for i, name, ok in ex.map(lambda w: run_one(*w, env), todo):
            caught += ok
            line = f"{'caught ' if ok else 'MISSED '} {i:3d} {name}"
            print(line, flush=True)
            if logf:
                with logf.open("a") as f:
                    f.write(line + "\n")
    print(f"\n{len(EQUIVALENT_V2)} further changes listed as equivalent in tools/mutate_v2.py, with the reasons")
    print(f"\n{caught} of {len(work)} mutants caught ({sum(1 for m in mutants if m[0].startswith('v1.1'))} from v1.1, "
          f"{sum(1 for m in mutants if m[0].startswith('v2'))} new in v2)")
    return 0 if caught == len(work) else 1


if __name__ == "__main__":
    sys.exit(main())
