# Real court wording: a held-out test

Every ruling test so far used decisions we wrote ourselves. This folder holds a
test on real ones: ten published Greek first-instance decisions about
enforcement against real estate, most of which annul or suspend an e-auction.
None of them was looked at while v2.1 was written.

The set was frozen (see `FROZEN.json`) before any contract read any of it.

## What is here

- `raw/`: each decision as published, from the court's own heading to the end.
  Line breaks and spaces are tidied (runs of spaces become one, empty lines are
  dropped). The publisher's header, its summary paragraph and its
  "published by" line are left out. The publisher had already blanked the
  parties' names and most numbers with dots.
- `sources.json`: for each decision, the exact source address, the date it was
  retrieved, what the order does in one line, and two fingerprints (sha256):
  one of the whole page text as read in the browser, one of the file in `raw/`.
- `anon/`: the working copies that the labellers and the contract read. Every
  name, address, tax number, land-registry code (ΚΑΕΚ), e-auction code and
  case number is replaced with a fictional one. Where the publisher had blanked
  a ΚΑΕΚ, an e-auction code or an auction date, the copy fills in a fictional
  value, so the copy reads like an unredacted decision. The legal wording, the
  structure and the length are unchanged. `tools/real_wording/anonymise.py`
  makes `anon/` from `raw/` with fixed replacement lists.

  `raw/` and the replacement lists in `tools/real_wording/anonymise.py` keep,
  as the publisher printed them, the names of the judges, court clerks and
  lawyers and each decision's number (the publisher had already removed the
  parties' names); they are kept so that anyone can check the copies against
  the source. So the copies in `anon/` and `docs/rulings/real/` are
  fictionalised working copies, not anonymous documents: names, land-registry
  codes, auction codes and case numbers are fictional, but the court, the
  hearing dates, the amounts and the cited case law are as published (the
  pages' one-line label, 'every name, address and number in it is
  fictional', says too much; the pages are left unchanged because run r1
  recorded their fingerprints). Anyone named in `raw/` who wants their name
  removed can ask us through a GitHub issue.
- `expected.json`: the builder's reading of each copy, in the fields the
  contract's ruling form asks for, and the effect v2.1's code should derive for
  an auction of that property. Written before any run.
- `FROZEN.json`: fingerprints of all of the above, taken before any reading.

## The ten decisions

| id | decision | what the order does | in scope |
|---|---|---|---|
| d01 | ΜΠρΣύρου 157/2025 | annuls a held e-auction (objection) | yes |
| d02 | ΜΠρ(ΑσφΜ)Αθ 860/2024 | suspends enforcement on a 50% share, if a guarantee is paid | yes (1) |
| d03 | ΜΠρΑθ 1429/2025 | annuls a held e-auction (objection) | yes |
| d04 | ΜΠρ(Ασφ.Μ.)Ρεθύμνης 443/2025 | suspends an auction for six months, if two payments are made | yes |
| d05 | ΜΠρ(Ασφ.Μ.)Πατρών 430/2024 | partly accepts; annuls the notice that set a new auction date | yes |
| d06 | ΠΠρΑθ 144/2026 | suspends enforcement and the e-auction until an appeal is decided | yes (1) |
| d07 | ΜΠρΑθ(Ασφ.Μ.) 68/2025 | suspends all enforcement and the auction (household-debt law) | yes (1) |
| d08 | ΜΠρΙωαννίνων 24/2025 | annuls the payment demand and the seizure; no auction named | control |
| d09 | ΜΠρ(Ασφ.Μ.)Αθ 5180/2024 | partly accepts; suspends the payment order, not the seizure | yes |
| d10 | ΜΠρ(Ασφ.Μ.)Αθ 7553/2025 | rejects a suspension; no auction at all | control |

(1) A first-instance court sitting on an appeal from a lower (magistrates')
court, or on a suspension while an appeal is pending before it.

Eight decisions are in scope and two are controls. Two candidates were read and
left out: ΜΠρ(Ασφ.Μ)Αθ 211/2025 is in fact a decision of the single-judge Court
of Appeal (not first instance), and ΜΠρΡεθ 43/2026 suspends enforcement that
had not reached an auction.

What to expect: in none of these decisions does the order print the property's
land-registry code (d02 prints it, but grants its suspension on a condition and
names no auction). So v2.1, which moves money on a ruling only when the order
names this property and this auction, should move nothing on any of them, and
the record page would decide instead. The test therefore mainly measures
whether the validators read real wording correctly and agree on it, and whether
anything moves that should not.

## Protocol

1. Retrieve and save the texts (done, 8 to 9 Dec 2026).
2. Write the fictionalised working copies and the builder's readings, and freeze them
   (done, `FROZEN.json`).
3. A second, independent labeller reads the copies in `anon/` (and nothing
   else in this folder) and writes its own readings (done: `labels-2.json`,
   committed unchanged with `FROZEN-2.json` before the run).
4. Run the set once on the v2.1 contract and score it against both sets of
   readings. Publish the result, misses included (done, below).

## Result of the one run (run r1, Wed 9 Dec 2026, 00:49 to 00:52 Dubai)

Each decision was read once on GenLayer Studio with the ruling probe, which is
v2.1's own reading code (`tools/real_wording/run_real.py`; record
[`examples/probes/real-wording-r1.json`](../../examples/probes/real-wording-r1.json);
scores [`result-r1.json`](result-r1.json), by the rules in
`tools/real_wording/compare.py`, fixed before the run). All 10 transactions
were accepted; in 8 of them every active validator agreed, in 2 (d01, d08) one
of four disagreed.

| compared with | fields equal | decisions exactly equal |
|---|---|---|
| the builder's readings (`expected.json`) | 68 of 70 | 8 of 10 |
| the second labeller's (`labels-2.json`) | 69 of 70 | 9 of 10 |
| at least one of the two | 69 of 70 | 9 of 10 |

Money: **10 of 10 effects as expected: nothing moved** on any decision.

Put more precisely: on what the court did (outcome, type, condition, share)
the validators matched the second labeller on 40 of 40 fields, and on 8 of
the 9 codes and dates the orders print; the other 21 of the 70 fields are
blank in every reading.

Nine of the ten decisions are longer than 12,000 characters, with the order
at the end. Before v2.1 the contract read only the first 12,000 characters, so
it would have lost all nine orders; v2.1 kept every one
(`tests/v2/test_v2_real_wording.py` checks this on the published pages).

Where the contract differs:
- **d01, the auction date (a miss against both readers).** The order prints the
  date only inside the number of the auction report ("…/21-2-2024 έκθεση").
  Both readers took it as the auction date; v2.1 stored no date. Here that
  changes nothing: the order prints the auction's code, which identifies the
  auction on its own, and no land-registry code, so nothing would move either
  way.
- **d10, the type.** v2.1 read "other", as the second labeller did; the
  builder had "suspension" (the relief asked for). The contract's form defines
  the type by what the application asks, so the builder's reading may be the
  intended one; we leave this as it stands, since the readings were fixed
  before the run and are not changed after it.

The two readers themselves agree on 69 of 70 fields (`agreement.json`).

Limits of this test, stated plainly:
- Both readers are AI models of the same family as the one that wrote the
  contract's instructions (Claude), so their agreement with each other, and
  the contract's agreement with them, is not the same as agreement with an
  independent human lawyer. No Greek lawyer has checked these readings.
- Ten decisions is a small set, and most of the effects are "nothing moves"
  for the same reason (no land-registry code in the order). The set shows
  that real wording is read correctly and moves nothing wrongly. It does not
  show a real decision moving money, because none of these orders names the
  property's land-registry code.
- The copies are fictionalised working copies (see above), and seven blanked
  values were filled with fictional ones (four land-registry codes, two
  auction codes, one auction date). A real deployment would read the
  published decision itself.

## The second set

The same copies with the property's land-registry code added to seven orders,
read once on v2.1 after the expected money effects were frozen: 10 of 10
money effects as frozen (for four of them v2.1's code gave 'every deposit back'; read with the ruling probe, so no deposits were held). See
[`eval/real-wording-2/`](../real-wording-2/).

## Source and use

All ten decisions come from the current case-law section of dsanet.gr, the
legal information service of the Athens Bar Association (Τράπεζα Νομικών
Πληροφοριών ΙΣΟΚΡΑΤΗΣ). The exact address of each is in `sources.json`. Court
decisions are official texts, which Greek copyright law leaves unprotected
(Law 2121/1993, article 2(5)); we cite the source all the same. Ten decisions are not a substantial part of the publisher's database. The
publisher's own summaries are not copied here.

This is a software test. Nothing here is legal advice or a statement about any
real case.
