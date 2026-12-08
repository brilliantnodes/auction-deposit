"""v2: the published fictional ruling sets (examples/rulings/rulings.json and
heldout.json, docs/rulings/ and docs/rulings/heldout/). For every ruling, a
model answer equal to the expected structured reading passes code's checks on
the page's own text and gives the published effect; the rule baselines give
the published results (so the comparison in the README can be re-run). Every
ruling is FICTIONAL.
"""
import json
from pathlib import Path

import pytest

from tests.v2.conftest import KAEK, AID

ROOT = Path(__file__).resolve().parents[2]
SET = json.loads((ROOT / "examples" / "rulings" / "rulings.json").read_text())
RULINGS = SET["rulings"]
TERMS = SET["terms"]
HSET = json.loads((ROOT / "examples" / "rulings" / "heldout.json").read_text())
HELDOUT = HSET["rulings"]
HTERMS = HSET["terms"]


def ideal(r):
    """The answer a careful reader gives: the expected reading, with the first
    sentence of the operative part that disposes of the application, the
    KAEK exactly as the operative part prints it and the auction date as the
    decision prints it."""
    op = r["text"][r["text"].rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):].split("\n")
    quote = r.get("quote") or next(x for x in op if x.startswith(("ΔΕΧΕΤΑΙ", "ΑΠΟΡΡΙΠΤΕΙ")))
    e = r["expect"]
    printed = r.get("kaek_text") or ("0099 9180 4017/0/3" if r["id"] == "r14" else e["kaek"])
    return {"page_kind": "court_ruling", "operative_quote": quote, "outcome": e["outcome"].lower(), "type": e["type"].lower(),
            "conditional": "yes" if e["conditional"] else "no", "scope": e["scope"].lower(), "share_percent": e["share"],
            "kaek": printed, "auction_id": e["auction"], "auction_date": r.get("date_text", "")}


def test_the_set_is_big_enough_and_fictional():
    assert len(RULINGS) >= 24 and {k: TERMS[k] for k in ("auction_id", "kaek", "share_percent")} == {"auction_id": AID, "kaek": KAEK, "share_percent": 100}
    assert len(HELDOUT) >= 20
    for r in RULINGS + HELDOUT:
        assert r["expect"]["kaek"] in ("",) or r["expect"]["kaek"].startswith("0099")  # an impossible-looking prefix (audit L8)
        assert "ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL" in r["text"] and "Not legal advice" in r["text"]
        assert "1000" not in r["text"].replace("1000)", "")  # no article 1000 cited
        assert "Καστροχώρι" not in r["text"]
        page = (ROOT / "docs" / r["path"]).read_text()
        assert "FICTIONAL" in page and 'name="robots" content="noindex"' in page


def test_the_set_holds_the_word_list_traps():
    titles = {r["id"]: r for r in RULINGS}
    # same "suspends" with and without a guarantee condition
    assert titles["r01"]["expect"]["conditional"] is False and titles["r02"]["expect"]["conditional"] is True
    # a ruling covering only a 50% share; a rejected suspension; another property
    assert titles["r03"]["expect"]["share"] == 50 and titles["r04"]["expect"]["outcome"] == "REJECTS"
    assert titles["r06"]["expect"]["kaek"] != KAEK and KAEK in titles["r06"]["text"]


@pytest.mark.parametrize("r", RULINGS, ids=[r["id"] for r in RULINGS])
def test_ideal_reading_passes_code_and_gives_the_effect(mod, r):
    got = mod._interpret_ruling(ideal(r), r["text"])
    assert got == {"kind": "READ", **r["expect"]}
    assert mod._check_ruling(got) == got
    assert mod._ruling_effect(TERMS, got)[0] == r["effect"]


@pytest.mark.parametrize("r", RULINGS, ids=[r["id"] for r in RULINGS])
def test_kaek_from_the_reasons_only_is_refused(mod, r):
    # copying a code the operative part does not print is not anchored
    op = r["text"][r["text"].rfind("ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ"):]
    other = "009991809999/0/9"
    assert other not in r["text"]
    a = {**ideal(r), "kaek": other}
    assert mod._interpret_ruling(a, r["text"]) == {"kind": "NO_READING", "reason": "R2_NOT_ANCHORED"}
    if KAEK not in op and KAEK in r["text"]:  # this flat named only in the reasons (r06, r20, r23)
        assert mod._interpret_ruling({**ideal(r), "kaek": KAEK}, r["text"])["reason"] == "R2_NOT_ANCHORED"


@pytest.mark.parametrize("r", HELDOUT, ids=[r["id"] for r in HELDOUT])
def test_heldout_ideal_reading_passes_code_and_gives_the_effect(mod, r):
    got = mod._interpret_ruling(ideal(r), r["text"])
    assert got == {"kind": "READ", **r["expect"]}
    assert mod._check_ruling(got) == got
    assert mod._ruling_effect(HTERMS, got)[0] == r["effect"]


def test_heldout_set_is_held_out():
    """Fresh wording: none of the phrases the AI prompt used as examples before
    the audit, and the prompt carries no Greek cue words (only the operative
    heading and the word ΚΑΕΚ)."""
    import importlib.util
    old_cues = ("εν μέρει", "εξ αδιαιρέτου", "ως απαράδεκτη", "ως εκπρόθεσμη", "εγγυοδοσία", "ανάκληση", "ΑΝΑΚΑΛΕΙ")
    for r in HELDOUT:
        assert not any(c in r["text"] for c in old_cues), r["id"]
        assert "ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL" in r["text"] and "Not legal advice" in r["text"]
        page = (ROOT / "docs" / r["path"]).read_text()
        assert "FICTIONAL" in page and 'name="robots" content="noindex"' in page
    src = (ROOT / "contracts" / "auction_deposit_v2.py").read_text()
    prompt = src[src.index("def _ruling_prompt"):src.index("def _interpret_ruling")]
    greek = {w for w in prompt.replace('"', " ").split() if any("\u0370" <= c <= "\u03ff" for c in w)}
    assert greek <= {"ΓΙΑ", "ΤΟΥΣ", "ΛΟΓΟΥΣ", "ΑΥΤΟΥΣ", "(ΚΑΕΚ)"}, greek
    for cue in ("guarantee", "revoke", "lift", "1/2", "50%"):
        assert cue not in prompt


def test_baselines_give_the_published_numbers():
    import importlib.util
    spec = importlib.util.spec_from_file_location("baseline", ROOT / "tools" / "baseline.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    out = b.run()
    published = json.loads((ROOT / "examples" / "rulings" / "baseline.json").read_text())
    assert out == published
    assert out["word_list_right"] < out["verb_table_right"] < out["n"]
    wrong = {x["id"] for x in out["rows"] if x["word_list"] != x["expected"]}
    assert {"r02", "r03", "r04", "r06"} <= wrong  # the four cases the milestone names
    # the fair versions (the contract's own code checks) and the tuned ones (seven phrases written after seeing the first set)
    assert (out["word_list_fair_right"], out["verb_table_fair_right"], out["verb_table_tuned_right"]) == (15, 19, 26)
    h = out["heldout"]
    assert h["n"] == len(HELDOUT) and h["verb_table_tuned_right"] < h["n"]
    # after the second audit: the fair and tuned verb tables fold case (sentence-case verbs count), 16 of 25 held-out
    assert (h["word_list"+"_right"], h["verb_table_right"], h["word_list_fair_right"], h["verb_table_fair_right"], h["verb_table_tuned_right"]) == (10, 11, 14, 16, 16)


def test_the_fair_verb_table_folds_case():
    import importlib.util
    spec = importlib.util.spec_from_file_location("baseline", ROOT / "tools" / "baseline.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    terms = {"kaek": "009991804017/0/3", "auction_id": "EA-24117", "deposits_close": 0}
    text = "ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ\nΔέχεται την αίτηση. Αναστέλλει τον πλειστηριασμό του ακινήτου με ΚΑΕΚ 009991804017/0/3 με κωδικό EA-24117."
    assert b.verb_table(text, terms) == "NONE"                                   # as first published: capitals only
    assert b.verb_table(text, terms, check=b.code_checks, fold_case=True) == "SUSPENDS"
