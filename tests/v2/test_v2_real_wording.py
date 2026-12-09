"""The real-wording sets (eval/real-wording, eval/real-wording-2): what the contract's own code does with them.

No model and no validators here: these tests run v2.1's pure functions on the published pages.
- Nine of the ten real decisions are longer than PAGE_CHARS, with the order at the end. The pre-v2.1 cut
  (the first PAGE_CHARS characters) loses all nine orders; v2.1's cut keeps every one (F4, on real wording).
- The builder's expected readings are consistent with the code: run through _interpret_ruling on the page
  as validators get it and through _ruling_effect with the frozen terms, each gives the expected effect.
"""
import calendar
import html
import json
import re
from pathlib import Path

import pytest

from tests.v2.conftest import env, mod  # noqa: F401  (fixtures)

ROOT = Path(__file__).resolve().parents[2]
SETS = {"real": ROOT / "eval" / "real-wording", "real2": ROOT / "eval" / "real-wording-2"}
IDS = [f"d{i:02d}" for i in range(1, 11)]


def page_text(sub: str, k: str) -> str:
    """The page as text, one paragraph per line (what a text render of these plain pages gives)."""
    raw = (ROOT / "docs" / "rulings" / sub / f"{k}.html").read_text(encoding="utf-8")
    return "\n".join(html.unescape(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", raw, flags=re.S))


def noon_utc(day: str) -> int:
    y, m, d = (int(x) for x in day.split("-"))
    return calendar.timegm((y, m, d, 10, 0, 0))


def answer_from(form: dict, page: str) -> dict:
    """The builder's form as a validator's answer; the quote is the order's first line that accepts or rejects."""
    op = page[page.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):]
    lines = [x.strip().lstrip("- ").strip() for x in op.split("\n")]
    quote = next((x for x in lines if "ΔΕΧΕΤΑΙ" in x), None) or next(x for x in lines if x.startswith("ΑΠΟΡΡΙΠΤΕΙ"))
    return {**form, "operative_quote": quote}


def test_nine_of_ten_real_decisions_are_longer_than_a_page_and_v21_keeps_every_order(mod):
    long_ = 0
    for k in IDS:
        t = page_text("real", k)
        h = mod._operative_start(t)
        assert h > 0, k
        order = t[h:]
        kept = mod._clean_ruling_page(t)
        assert kept.endswith(order), k  # v2.1 keeps the whole order
        if len(t) > mod.PAGE_CHARS:
            long_ += 1
            assert mod._operative_start(mod._clean_page(t)) == -1, k  # the pre-v2.1 cut loses it
            assert len(kept) <= mod.PAGE_CHARS
        else:
            assert kept == t
    assert long_ == 9


@pytest.mark.parametrize("sub", ["real", "real2"])
def test_the_builders_expected_effects_follow_from_the_expected_readings(mod, sub):
    exp = json.loads((SETS[sub] / "expected.json").read_text(encoding="utf-8"))["readings"]
    for k in IDS:
        e = exp[k]
        page = mod._clean_ruling_page(page_text(sub, k))
        r = mod._interpret_ruling(answer_from(e["form"], page), page)
        assert r["kind"] == "READ", (k, r)
        assert r["kaek"] == e["form"]["kaek"] and r["auction"] == e["form"]["auction_id"].upper(), (k, r)
        t = {**e["terms"], "deposits_close": noon_utc(e["terms"]["auction_day"])}
        effect, why = mod._ruling_effect(t, r)
        assert effect == e["effect"] and e["effect_why"].startswith(why), (k, effect, why)  # the frozen first set adds notes after the reason


def test_the_second_set_changes_only_the_orders():
    for k in IDS:
        a = (SETS["real"] / "anon" / f"{k}.txt").read_text(encoding="utf-8")
        b = (SETS["real2"] / "texts" / f"{k}.txt").read_text(encoding="utf-8")
        h = a.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ")
        assert a[:h] == b[:h] and b.rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ") == h, k
