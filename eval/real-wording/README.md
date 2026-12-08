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
2. Write the anonymised copies and the builder's readings, and freeze them
   (done, `FROZEN.json`).
3. A second, independent labeller reads the copies in `anon/` (and nothing
   else in this folder) and writes its own readings.
4. Run the set once on the v2.1 contract and score it against both sets of
   readings. Publish the result, misses included.

## Source and use

All ten decisions come from the current case-law section of dsanet.gr, the
legal information service of the Athens Bar Association (Τράπεζα Νομικών
Πληροφοριών ΙΣΟΚΡΑΤΗΣ). The exact address of each is in `sources.json`. Court
decisions are official texts, which Greek copyright law leaves unprotected
(Law 2121/1993, article 2(5)); we cite the source all the same. The
publisher's own summaries are not copied here.

This is a software test. Nothing here is legal advice or a statement about any
real case.
