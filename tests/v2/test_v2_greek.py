"""v2: Greek official records. Accents (tonos, dialytika) are dropped and a
final sigma reads as sigma before any comparison, so real-style Greek records
no longer read UNCLEAR. Every auction, property and bidder is fictional.
"""
import pytest

from tests.v2.conftest import (  # noqa: F401  (env and mod are fixtures)
    AID, C, CLOSE, DEP, PAID, PENDING, PROP, claim, env, ganswer, gpage, grec, mod, read, ready, reconciled, twice,
)

T = {"auction_id": AID, "property_ref": PROP}
import json  # noqa: E402


def interp(mod, pg, ans):
    return mod._interpret(T, json.loads(ans), pg)


# ------------------------------------------------------------- folding


@pytest.mark.parametrize("a,b", [
    ("Ανεστάλη", "ΑΝΕΣΤΑΛΗ"), ("Ανεστάλη", "ανεσταλη"), ("Άγονος", "ΑΓΟΝΟΣ"), ("Άγονος", "αγονοσ"),
    ("Εξοφλήθηκε", "ΕΞΟΦΛΗΘΗΚΕ"), ("Υπερθεματιστής", "ΥΠΕΡΘΕΜΑΤΙΣΤΗΣ"), ("ΚΑΤΑΣΤΑΣΗ", "Κατάσταση"),
    ("προϋπόθεση", "προυποθεση"), ("Ϊδέα ΰ ΐ", "ιδεα υ ι"),
    ("Ανεστάλη", "Ανεστάλη"),  # tonos as a combining mark (decomposed text)
])
def test_fold_accents_case_and_final_sigma(mod, a, b):
    assert mod._norm(a) == mod._norm(b)


def test_final_sigma_both_ways(mod):
    # Python's lower() writes a final ς; upper-case input and hand-typed σ must meet it
    assert "ς" not in mod._norm("ΑΓΟΝΟΣ ΠΛΕΙΣΤΗΡΙΑΣΜΟΣ") and mod._norm("άγονος πλειστηριασμός") == mod._norm("ΑΓΟΝΟΣ ΠΛΕΙΣΤΗΡΙΑΣΜΟΣ")
    assert mod._norm("ς") == "σ" and mod._norm("Σ") == "σ"


def test_latin_text_unchanged(mod):
    # the v1.1 normalisation for Latin text: lower case, single spaces, dashes and quotes
    assert mod._norm("  Paid  in Full ") == "paid in full" and mod._norm("Unsuccessful – No bidders") == "unsuccessful - no bidders"
    assert mod._fold("café naïve") == "café naïve"  # only Greek accents are dropped


def test_greek_punctuation(mod):
    assert mod._norm("Τι;;") == "τι;;" and mod._fold("·") == "·"


def test_tables_are_stored_folded(mod):
    for table in (mod.STATUS_TABLE, mod.BALANCE_TABLE, mod.REGISTRATION_TABLE, mod.OBJECTION_TABLE):
        for k in table:
            assert k == mod._norm_phrase(k), k
    for labels in (mod.STATUS_LABELS, mod.WINNER_LABELS, mod.BALANCE_LABELS, mod.AUCTION_LABELS, mod.PROPERTY_LABELS,
                   mod.REGISTRATION_LABELS, mod.OBJECTION_LABELS, mod.QUALIFIERS, mod.OPERATIVE_HEADINGS):
        for k in labels:
            assert k == mod._norm(k), k


# ------------------------------------------------------------- Greek records


@pytest.mark.parametrize("status,want", [
    ("Προγραμματισμένος", "SCHEDULED"), ("Αναβλήθηκε", "ADJOURNED"), ("ΑΝΕΣΤΑΛΗ", "SUSPENDED"), ("Ανεστάλη.", "SUSPENDED"),
    ("Ανεστάλη με δικαστική απόφαση", "SUSPENDED"), ("Ματαιώθηκε", "CANCELLED"), ("Ακυρώθηκε", "CANCELLED"),
    ("Άγονος", "NO_BIDDERS"), ("ΑΓΟΝΟΣ - ΧΩΡΙΣ ΠΛΕΙΟΔΟΤΕΣ", "NO_BIDDERS"), ("Χωρίς προσφορές", "NO_BIDDERS"),
    ("Ανεστάλη προσωρινά", "UNCLEAR"), ("Σε εκκρεμότητα", "UNCLEAR"),
])
def test_greek_status_phrases(mod, status, want):
    r = interp(mod, gpage(status), ganswer(status))
    assert r == {"kind": "READ", "status": want, "winner": "", "balance": ""}


@pytest.mark.parametrize("balance,want", [
    ("Εκκρεμεί", "PENDING"), ("Αναμένεται καταβολή", "PENDING"), ("Εξοφλήθηκε", "PAID_IN_FULL"), ("ΚΑΤΑΒΛΗΘΗΚΕ", "PAID_IN_FULL"),
    ("Υπερήμερος υπερθεματιστής", "DEFAULTED"), ("Κατάπτωση εγγυοδοσίας", "DEFAULTED"), ("Καταβλήθηκε μέρος", "UNCLEAR"),
])
def test_greek_balance_phrases(mod, balance, want):
    r = interp(mod, gpage("Ολοκληρώθηκε", "B-102", balance), ganswer("Ολοκληρώθηκε", "B-102", balance))
    assert r == {"kind": "READ", "status": "COMPLETED", "winner": "B-102", "balance": want}


def test_copy_without_accents_still_anchors(mod):
    # the page prints accents, the model's copy drops them (or writes capitals): same reading
    pg = gpage("Ολοκληρώθηκε", "B-102", "Εξοφλήθηκε")
    for st, bl, lab in (("ολοκληρωθηκε", "εξοφληθηκε", "Κατασταση"), ("ΟΛΟΚΛΗΡΩΘΗΚΕ", "ΕΞΟΦΛΗΘΗΚΕ", "ΚΑΤΑΣΤΑΣΗ")):
        ans = json.loads(ganswer("Ολοκληρώθηκε", "B-102", "Εξοφλήθηκε"))
        ans["status"] = {"label": lab, "value": st}
        ans["balance"]["value"] = bl
        assert mod._interpret(T, ans, pg) == {"kind": "READ", "status": "COMPLETED", "winner": "B-102", "balance": "PAID_IN_FULL"}


def test_greek_label_inside_the_value(mod):
    pg = gpage("Ολοκληρώθηκε", "B-102", "Εκκρεμεί")
    ans = json.loads(ganswer("Ολοκληρώθηκε", "B-102", "Εκκρεμεί"))
    ans["status"]["value"] = "Κατάσταση: Ολοκληρώθηκε"
    assert mod._interpret(T, ans, pg)["status"] == "COMPLETED"


def test_greek_qualifier_on_the_next_line_is_ambiguous(mod):
    pg = gpage("Ανεστάλη").replace("Κατάσταση: Ανεστάλη", "Κατάσταση: Ανεστάλη\n(υπό τον όρο καταβολής εγγυοδοσίας)")
    assert interp(mod, pg, ganswer("Ανεστάλη")) == {"kind": "NO_READING", "reason": "N2_AMBIGUOUS"}
    pg2 = gpage("Ανεστάλη").replace("Κατάσταση: Ανεστάλη", "Κατάσταση: Ανεστάλη\nΠροσωρινά, μέχρι νεωτέρας")
    assert interp(mod, pg2, ganswer("Ανεστάλη"))["reason"] == "N2_AMBIGUOUS"


def test_greek_second_status_line_is_ambiguous(mod):
    pg = gpage("Ανεστάλη", extra="Κατάσταση: Ολοκληρώθηκε")
    assert interp(mod, pg, ganswer("Ανεστάλη"))["reason"] == "N2_AMBIGUOUS"


def test_greek_property_must_match(mod):
    pg = gpage("Ανεστάλη", prop="Διαμέρισμα Γ4, οδός Λαρκσπέρ 12, Βελμόρα")
    assert interp(mod, pg, ganswer("Ανεστάλη", prop="Διαμέρισμα Γ4, οδός Λαρκσπέρ 12, Βελμόρα"))["reason"] == "N1_WRONG_PAGE"


def test_greek_winner_on_a_cancelled_auction_is_a_contradiction(mod):
    pg = gpage("Ματαιώθηκε", "B-102", "-")
    assert interp(mod, pg, ganswer("Ματαιώθηκε", "B-102"))["reason"] == "N2_AMBIGUOUS"


# ------------------------------------------------------------- Greek records move money (hold 0: v1.1 timing)


def test_greek_record_refunds_on_suspension(env):
    ready(env, hold=0, longstop=0)
    a = twice(env, grec("Ανεστάλη με δικαστική απόφαση"), CLOSE + 100)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "the auction was confirmed SUSPENDED"
    assert all(claim(env, w) == DEP for w in (env.b1, env.b2, env.b3))
    reconciled(env)


def test_greek_record_paid_in_full_hold_zero_pays_at_once(env):
    ready(env, hold=0, longstop=0)
    twice(env, grec(*PENDING), CLOSE + 100)
    a = twice(env, grec(*PAID), CLOSE + 3000)["auction"]
    assert a["state"] == "SETTLED" and a["settled_reason"] == "won by B-102, balance paid in full"
    assert claim(env, env.creditor) == DEP and claim(env, env.b2) == 0 and claim(env, env.b1) == DEP
    reconciled(env)


def test_mixed_case_copies_confirm_the_same_state(env):
    # the two readings copy the status differently (accents, capitals): still one state, seen twice
    ready(env, hold=0, longstop=0)
    pg = gpage("Άγονος")
    read(env, (pg, ganswer("Άγονος")), CLOSE + 100)
    a = read(env, (pg, ganswer("ΑΓΟΝΟΣ")), CLOSE + 100 + C)["auction"]
    assert a["state"] == "SETTLED" and "NO_BIDDERS" in a["settled_reason"]
