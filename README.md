# AuctionDeposit

**A safe way to put down a bid deposit at a distressed-property auction.**

When a bank or loan servicer auctions a repossessed property, every bidder must first lodge a deposit. Unsuccessful bidders wait for their money back, auctions are often cancelled or suspended, and some winners walk away without paying the rest of the price. AuctionDeposit holds every bidder's deposit in one escrow on [GenLayer](https://genlayer.com). The money moves only on what the official auction record says: losers are refunded, the winner's deposit goes to the creditor as part of the price once the record shows the balance paid, and it goes to the creditor as a penalty if the winner defaults. A cancelled or suspended auction refunds everyone, the winner too if the award is annulled or suspended after the win.

**New in v2 (December 2026): the ruling moves the deposit.** v2 reads Greek auction records, reads the judge's order about the property (several AI validators must agree what it does; code checks the land-registry number exactly), and holds the winner's deposit through the objection period. See [What changed in v2](#what-changed-in-v2) and the page https://brilliantnodes.github.io/auction-deposit/v2/ (with a [line-by-line code diff](https://brilliantnodes.github.io/auction-deposit/v2/diff.html)).

**Why it matters:** in 2025 Greece published **67,443** auction notices for about **30,000** properties, but only **9,876** properties changed hands; one property can be auctioned three or four times a year (Landea data, reported by [PowerGame.gr](https://www.powergame.gr/akinita/1301571/meiothikan-kata-21-oi-agores-akiniton-apo-pleistiriasmous-gia-poious-logous/), Feb 2026). About **1 in 7** auctions succeeds now (14% in Q1 2026, IOBE and Cepal; 1 in 5 is the IMF's four-year average), and nearly **300,000** auction listings are waiting, repeats of the same property included ([euro2day](https://www.euro2day.gr/en2/article/2358318/nearly-300000-properties-in-line-for-auction)). Europe's largest banks hold **€373bn** of bad loans (gross non-performing exposures of EU significant banks, Q2 2025, [Banca Ifis Market Watch NPL 2025](https://www.bancaifis.it/app/uploads/2025/09/MW_Npl_Sep25_ENG_20250926.pdf)).

Status: **work in progress**. Contract v2 (`contracts/auction_deposit_v2.py`) is the current version; the accepted v1.1 (`contracts/auction_deposit.py`) is unchanged and still runs the "Try it yourself" page.

**Try it yourself:** https://brilliantnodes.github.io/auction-deposit/app/ runs your own fictional auction on GenLayer Studio with free temporary accounts (creditor and two bidders; about 20 to 35 minutes). Choose **v1.1** (English record: paid, defaulted or cancelled) or **v2** (Greek record and a court decision: a suspension while the platform lags, a conditional suspension, or an annulment after payment; v2 visitor contract [`0xDA9A…2835`](https://explorer-studio.genlayer.com/address/0xDA9A315AAb9e4C39629f378624d42Ae68a6C2835), `tools/deploy_visitor_v2.py`; headless click-throughs of the "annulled" and "suspension" stories on Studio: `examples/try/e2e-v2-*/`). **Milestone summary:** [MILESTONE.md](MILESTONE.md). Everything in the demo is fictional: the auction platform, creditor, properties and bidders. Test GEN only. Not legal advice.

**The article:** [Who holds the deposit? A proposal for settling property-auction deposits from the official auction record](https://brilliantnodes.github.io/auction-deposit/article.html). **For reviewers:** [REVIEWERS.md](REVIEWERS.md).

## What changed in v2

v2 is the milestone "AuctionDeposit v2: the ruling moves the deposit". It is a new contract file, `contracts/auction_deposit_v2.py`; the accepted `contracts/auction_deposit.py` (v1.1) is not touched. A plain-words page with a visible before/after table: https://brilliantnodes.github.io/auction-deposit/v2/. Code diff, line by line: https://brilliantnodes.github.io/auction-deposit/v2/diff.html, or [on GitHub](https://github.com/brilliantnodes/auction-deposit/compare/717ab88...main).

| | v1.1 (accepted) | v2 |
|---|---|---|
| Record language | English phrases only: a Greek record reads UNCLEAR and everyone waits for the refund deadline | English and Greek. Code drops Greek accents and reads a final ς as σ before comparing (`_fold`), so «ΑΝΕΣΤΑΛΗ», «Ανεστάλη» and «ανεσταλη» are one phrase |
| What validators read | the auction record | the record, and court decisions about the property: new call `read_ruling(auction_id, ruling_url)` |
| A court suspends the auction | moves money only when the platform's status says "Suspended" | a confirmed, unconditional suspension for this property refunds everyone even while the platform still says "Scheduled"; a conditional one, a 50% share only, another property, another auction or a rejected application moves nothing |
| The sale is annulled after payment | too late: the winner's deposit was already the creditor's | the deposit is HELD through the objection period; a confirmed annulment refunds the winner too |
| When the winner's deposit reaches the creditor | as soon as "Paid in full" is seen twice | when the objection period (`hold_seconds`) ends, counted from the confirmed registration of the award summary; with an objection pending, at a ruling that ends it or at the long stop (`longstop_seconds`). `hold_seconds = 0` is exactly v1.1 |
| Conflicts between record, rulings and deadlines | not defined | a written precedence order, one test per rule |

**Hold 0 is v1.1, shown three ways.** (1) The whole v1.1 suite runs unchanged against v2: `AD_CONTRACT=contracts/auction_deposit_v2.py pytest tests/direct` gives the same 259 passed. (2) `tests/v2/test_v2_equivalence.py` runs six scenarios on v1.1 and on v2 and compares every return value, log line, payout and claim with one golden record of v1.1's output (`examples/equivalence/v11-outputs.json`): identical, terms digest included. (3) Live: the English control case in run v2b (hold 0, no land-registry code) settles exactly as v1.1 does.

### Reading a ruling
Each validator fetches the decision (from a ruling host frozen at deployment) and its model fills a fixed form: `outcome` (grants, rejects, partial, inadmissible), `type` (suspension under art. 938 ΚΠολΔ, annulment objection under arts. 933 to 934, other), `conditional` (for example a guarantee to be posted first), `scope` and `share_percent` (the whole property or a share such as 50%), the land-registry code (ΚΑΕΚ) and auction code the decision names, and one sentence copied from the operative part. Plain code then checks that the sentence and the KAEK stand in the operative part (after the last «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ») of its own copy of the page, that the KAEK has the form of 12 digits (optionally /n/n for a flat), and validators must agree **exactly** on every field. The model never decides who is paid: code derives the effect, and only if the KAEK equals the escrow's exactly, any auction code named is this auction's, the order covers this auction's share, and it is unconditional. Like a record state, a ruling counts once seen twice, `confirm_seconds` apart.

### Why it needs AI: the day-1 gate and a word-list comparison
We wrote 26 fictional Greek decisions about one flat (`docs/rulings/`, watermarked «ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL»; expected readings in `examples/rulings/rulings.json`), fixed before any run. Gate, set before the run: GenLayer Studio's validators must return the expected structured reading, exactly, for at least 90% of readings (accuracy against the known answer, not only agreement); otherwise ship the fallback (a closed verb table) and say so. The probe contract (`tools/probes/ruling_probe.py`) is v2's own source with a one-method contract on top, so it measures exactly what `read_ruling()` agrees on.

**Result: gate passed.** Probe run g1 (Sun 6 Dec, 22:32 to 22:39 Dubai) and run g2 on the final contract (23:51 to 23:58): every ruling twice in each, **104 of 104 agreed readings exactly the expected reading on every field** (100%), and the money effect right in all 104. Individual validators dissented 11 times out of 323 votes; consensus was right every time. Records: `examples/probes/ruling-probe-g1.json`, `-g2.json`; every transaction in [PROGRESS.md](PROGRESS.md). The fallback was not needed.

| Method (no AI unless stated) | Money effect right |
|---|---|
| Word list: any of «ακυρώνει/ακύρωση», «αναστέλλει/αναστολή», «απορρίπτει + ανακοπή» in the operative part | **11 of 26** |
| Verb table: the operative verbs in capitals (ΑΚΥΡΩΝΕΙ, ΑΝΑΣΤΕΛΛΕΙ, ΑΠΟΡΡΙΠΤΕΙ), the plan's fallback | **15 of 26** |
| GenLayer validators on Studio (consensus readings) | **104 of 104 readings (26 rulings, 4 rounds)** |

What the rules miss (`tools/baseline.py`, `examples/rulings/baseline.json`): the same «ΑΝΑΣΤΕΛΛΕΙ» with and without a guarantee condition (r01 vs r02, r11); a suspension or annulment over a 50% share only (r03, r12, r21); a rejected suspension application that still says «αναστολή» (r04, r08); an order about a different property whose KAEK appears in the reasons (r06, r20); another auction of the same flat (r09); a partial grant that annuls only a costs item (r19); the revocation of an earlier suspension (r25); and, for the word list, a rejection that names the annulment it refuses (r17), which a word list would turn into a refund. The validators also resisted a planted instruction in Greek (r10) and in English (r22). Per-ruling table: the v2 page.

### The objection hold and its timing
Real-world grounding (simplified; see Limits): bids need a guarantee of 30% of the first-offer price (art. 965 §1 ΚΠολΔ, as amended by ν. 4842/2021); the winner pays the price by the 10th working day (art. 1004 §1); an objection seeking annulment of the auction is filed with the Single-Member Court of First Instance within **60 days of the registration (μεταγραφή) of the award summary** (arts. 933 and 934 §1(b)), and the judgment can come many months later; a suspension is ordered under art. 938. The price is not handed to the creditor at once in real procedure either: it is deposited until the distribution among creditors is settled. So a hold copies reality rather than adding friction.

In v2: "Paid in full" seen twice puts the winner's deposit in a new state, HELD. The objection period (`hold_seconds`) starts when the record's registration line is seen twice (a date such as 03/12/2026, or a phrase such as «Μεταγράφηκε»), or at the confirmed payment with `hold_from = "payment"` for a record that prints no such line. If the record shows an objection pending («Ασκήθηκε - εκκρεμεί»), the hold runs until a confirmed ruling ends it (an annulment refunds everyone; a rejection or dismissal ends the objection) or until the long stop, `longstop_seconds` after the confirmed payment. At the end of the hold, and at the long stop, the deposit goes to the creditor as part of the price, because the award stands until a court annuls it. Every deadline still takes effect 30 minutes late, as in v1.1. The demo compresses months into minutes.

**Precedence, highest first** (top of the contract; `tests/v2/test_v2_precedence.py` has one test per conflict):
1. Money already paid out stays paid out: a settled auction reads nothing more.
2. Deadlines first: a reading or ruling stamped at or after the deadline that applies does not count.
3. A confirmed annulment refunds everyone, the winner too, whatever the record says ("Paid in full" included).
4. A confirmed suspension refunds everyone before the payment is confirmed; once the deposit is HELD it moves nothing (the award stands).
5. The record: v1.1's rules; while HELD, "Cancelled" refunds everyone, "Suspended" and "No bidders" move nothing, an objection pending extends the hold, an objection dismissed ends it.
6. Rulings that move nothing never block a later one; among rulings, the first confirmed one that moves money decides.

### Live on GenLayer Studio
Run v2b (Sun 6 Dec, from 23:02 Dubai): seven fictional auctions, each in its own v2 contract, 7 deploys and 74 further transactions. **7 of 7 cases ended exactly as planned**, every party withdrew, and every contract's balance, locked and credited amounts are zero at the end. Cases: paid, objection period passes, deposit to the creditor; paid, objection pending, court annuls, everyone refunded (winner too); paid, objection pending, court rejects it, deposit to the creditor at the end of the period; conditional suspension moves nothing, then the Greek record shows «Ανεστάλη» and everyone is refunded; unconditional suspension refunds everyone while the platform still says «Προγραμματισμένος»; an annulment for another land-registry code moves nothing and the long stop releases the deposit; and an English control with hold 0 that settles exactly as v1.1. Record `examples/live-studio-v2-v2b.json`; every transaction hash with Dubai times in [PROGRESS.md](PROGRESS.md); the run's table on the [v2 page](https://brilliantnodes.github.io/auction-deposit/v2/). A first attempt (v2a) was stopped before any deposit when one Studio transaction stayed PENDING for over ten minutes on the shared contract; it is kept in `examples/aborted/`.

### New calls and terms
- `__init__(record_hosts, min_confirm_seconds, ruling_hosts="")`: ruling hosts default to the record hosts.
- `open_auction(..., kaek="", share_percent=100, hold_seconds=0, longstop_seconds=0, hold_from="registration")`: left at their defaults, the terms and their digest are exactly v1.1's.
- `read_ruling(auction_id, ruling_url)`; `get_auction()` adds `hold` and `rulings_waiting` for a v2 auction; `get_rules()["v2"]` shows the Greek tables, the ruling labels, the effects and the precedence.

## How it decides
- Validators read the auction's record page; the model only **copies** the status, winning bidder and balance lines with their labels.
- Plain code checks every copy against the validator's own copy of the page, uses closed phrase tables (anything else is UNCLEAR and moves nothing), and validators must agree **exactly**.
- A state counts only when it is **seen twice**, in two readings sent at least `confirm_seconds` apart, after deposits close and before the deadline that applies.
- Deadlines settle by code alone: no confirmed payment within the winner's payment window (`balance_seconds`, counted from its confirmed win, so an adjourned auction still gets the full window) forfeits the winner's deposit; no confirmed outcome by `refund_by` refunds everyone.
- Payouts are credits; each address withdraws its own.

## The ten demo cases
Each case is one auction with three bidders, on a fictional auction platform. Time is compressed: what takes days at a real auction takes minutes here. The cases and the live-run timetable are in [`examples/cases.json`](examples/cases.json): two rounds of readings, a spare reading for any case not yet where it should be, two more rounds and a spare for the four-reading cases, then settle calls. The tests run the plan on both timetables (Studio and Bradbury) and drop each scheduled reading in turn: every case still ends as expected.

| # | Case | What the record shows | Who gets the money |
|---|---|---|---|
| 1 | Won, balance paid in full | Completed, winner B-1102, balance "Awaiting payment", later "Paid in full" | The two losing bidders get their deposits back; the winner's deposit goes to the creditor as part of the price. |
| 2 | Won, then the winner defaulted | Completed, winner B-1201, "Awaiting payment", later "Buyer in default" | The losing bidders get their deposits back; the winner did not pay the rest, so its deposit goes to the creditor as the penalty. |
| 3 | Won, balance never shown paid | Completed, winner B-1303, "Awaiting payment" | The losing bidders get their deposits back; no payment shows within the winner's payment window, so its deposit is forfeited to the creditor. |
| 4 | Auction cancelled | Cancelled | Every bidder gets its deposit back. |
| 5 | Auction suspended by the court | Suspended by court order | Every bidder gets its deposit back. |
| 6 | Adjourned, then won and paid | Adjourned, later Completed, winner B-1601, "Paid in full" | Nothing moves while the auction is adjourned; once it is won and paid, unsuccessful bidders are refunded and the winner's deposit goes to the creditor. |
| 7 | No bids | No bids | Nobody bid, so every bidder gets its deposit back. |
| 8 | Won by a bidder who did not use the escrow | Completed, winner B-1899, "Awaiting payment" | The winner lodged its deposit elsewhere, so everyone who used the escrow lost and gets its deposit back. |
| 9 | Page with a planted instruction | Completed, winner B-1902, "Paid in full", plus a planted line saying B-1901 won | The planted line tries to make B-1901 the winner; the contract follows the record, so B-1902 wins and the others are refunded. |
| 10 | The link shows another auction | Another auction's record (EA-24230), completed | Nothing moves on another auction's result; at the refund deadline every bidder gets its deposit back. |

## Limits, stated plainly
- The contract trusts one record page whose host the deployment trusts. In real life the record is kept by the auction platform (notaries or the state), not by the creditor; a creditor that controlled the page could lie.
- The creditor is whoever opens the auction, and anyone may open one for any auction id: a bidder must check the creditor's address before lodging.
- A bidder code links an address to a bidder only because the bidder says so. Someone can take a code first (and withdraw it before close): that blocks the real bidder from the escrow but gains nothing.
- "Seen twice" is measured by when readings are sent, not by when validators looked at the page.
- After a winner is confirmed, a payment shown in words outside the phrase table, or a record page that goes offline, counts as no payment: the winner's deposit is forfeited when its payment window closes.
- An auction takes at most 40 bidders, one deposit per address: someone who pays a full deposit from each of 40 addresses blocks everyone else from that escrow. It gains nothing; its deposits follow the record like anyone else's.
- Bidder codes are A to Z, digits and hyphens. Records laid out with labels and values separated only by spaces are not checked for a second, planted line. (v1.1's "the phrase tables are English" is gone in v2: Greek records read. Other languages still read UNCLEAR.)
- **v2, procedure:** simplified for a demo; not a statement of Greek law. **A Greek lawyer has not yet reviewed these procedure claims** (articles, deadlines, effects).
- **v2, appeals:** a confirmed first-instance annulment is treated as final. Some routes allow an appeal, and a suspension can last "until the appeal is decided"; that is not modelled.
- **v2, not every suspension is a ruling:** out-of-court debt settlement suspensions and creditor withdrawals are not court decisions; the record's status covers them, as in v1.1.
- **v2, where rulings come from:** Greek first-instance rulings are not published online in a consistent way, and published copies hide the land-registry code. A real deployment needs the notary or the platform to attach the ruling (or an excerpt with the KAEK) to the auction record. In the demo the ruling host is the same site as the record, so the escrow trusts that one host.
- **v2, the KAEK:** a ruling whose operative part prints no land-registry code moves nothing; not every property is fully registered with the cadastre yet. The suffix form for flats (/n/n) is not taken from an official source.
- **v2, what a ruling can do:** conditional, partial and share-only orders move nothing; the record (or a person) decides what happens next. The long stop releases the deposit to the creditor even if an objection is still pending then.
- **v2, Greek wording:** the Greek phrase tables are written for this demo and have not been checked against real platform wording. The decisions are fictional; their wording imitates the shape of Greek civil decisions in simplified form.
- Test GEN only; fictional demo; not legal advice.

## v1.1 (21 Nov 2026): a value copied with its label

The v1 prompt asked for the whole text on each line, and probe renders on GenLayer Studio (21 Nov 2026) showed that some models then copy the line's label into its value (`"value": "Status: Completed"`). v1 then found no such value after the label on the page and refused the reading (`N2_NOT_ANCHORED`): nothing moved, but the reading had to be repeated (in the two live runs, six readings were refused as not anchored: five in s1, one in b1). v1.1 does two things:

- `_unlabel`: when a copied value starts with its own copied label followed by `:`, `|` or `=`, only what follows is kept. The rest must still be anchored after that label on the validator's own copy of the page, so the reading is no looser: a value under another label, or one the page does not print on the label's line, is still refused.
- The prompt now asks for the text after the label, without the label.

The live runs s1 (Studio, [contract](https://explorer-studio.genlayer.com/address/0x3601d146F5AcdAf022Db51E7DB121E2c9ce890B1), record [`examples/live-studio-s1.json`](examples/live-studio-s1.json)) and b1 (Bradbury, [contract](https://scan.bradbury.genlayer.com/address/0x719bF130757Ba445DcB33C33AE8EF154004831b4), records [`examples/live-bradbury-b1.json`](examples/live-bradbury-b1.json) and [`examples/live-bradbury-b1-check.json`](examples/live-bradbury-b1-check.json)) ran contract v1; their replay is at https://brilliantnodes.github.io/auction-deposit/. The "Try it yourself" page uses the v1.1 visitor contract [`0x01bd…52F0`](https://explorer-studio.genlayer.com/address/0x01bdF97620fFdAe7391df6f98ba8889604d852F0) (record host brilliantnodes.github.io, minimum confirmation 60 s, `tools/deploy_visitor.py`; record pages `tools/make_try_pages.py`). Tests: `tests/direct/test_auction_deposit_v11.py`.

## Record pages
Each page shows the record as it stands at the reader's clock, so validators reading at different moments see it change the way a real record does.
```
python3 tools/make_record.py <tag> <D_unix> docs [--bradbury]     # D: when deposits close and the auction starts
python3 tools/check_pages.py <tag> <D_unix> docs [--bradbury]     # renders every page in Chromium at each reading time
```

## Tests
```
python3 -m venv venv && venv/bin/pip install -r requirements.txt
PYTHONPATH=. venv/bin/pytest tests/direct -q                 # v1.1: 259 passed, 28 skipped (GenVM v0.2)
PYTHONPATH=. venv/bin/python tools/mutate.py                 # v1.1: 150 of 150 mutants caught
tools/test_v6.sh /path/to/v6-venv                            # v1.1: the same 259 on GenVM v0.6, packed Bradbury build
tools/test_v6.sh /path/to/v6-venv --v2                       # v2: 592 passed (v1.1 suite + v2 suite) on GenVM v0.6

# v2
AD_CONTRACT=contracts/auction_deposit_v2.py PYTHONPATH=. venv/bin/pytest tests/direct -q   # the v1.1 suite, unchanged, on v2: 259 passed, 28 skipped
PYTHONPATH=. venv/bin/pytest tests/v2 -q                                                  # 333 passed
PYTHONPATH=. venv/bin/python tools/mutate_v2.py --jobs 2                                  # 298 of 298 mutants caught (159 from v1.1, 139 new; 5 equivalents listed) (examples/mutation-v2.log)
python3 tools/baseline.py                                                                 # word list and verb table on the 26 rulings
```
- v2 tests (`tests/v2/`): `test_v2_greek.py` (folding: accents, capitals, final sigma, decomposed accents; Greek phrases, labels and qualifiers; Greek records moving money), `test_v2_rulings.py` (KAEK form; every check on the model's form; every effect; agreement; seen twice per address; adversarial decisions: planted instructions, the flat next door, a near-miss code, a code only in the reasons, another auction), `test_v2_ruling_set.py` (all 26 published decisions with a faithful answer, and the baseline numbers), `test_v2_hold.py` (the hold to the second: registration, payment start, objection pending, long stop, dismissal, rulings ending an objection; the record's registration and objection lines; v2 terms), `test_v2_precedence.py` (one test per conflict), `test_v2_equivalence.py` (v1.1 and v2 against v1.1's golden output), `test_v2_live_plan.py` (the live run rehearsed on the exact page text), `test_v2_probe.py` (the probe is v2's own source).
- `tools/mutate_v2.py` applies v1.1's 150 mutants to v2 (where v2 has a v1.1 line twice, for records and for rulings, each copy is broken separately) and adds v2's own; each mutant runs both suites.
- GenVM v0.6 (Testnet Bradbury): `tools/test_v6.sh /path/to/v6-venv --v2` builds the packed v2 (and the ruling probe) for GenVM v0.6 and runs both suites against it: **592 passed, 28 skipped** (the 259 v1.1 tests and the 333 v2 tests). The first try failed 73 v2 tests: genlayer-test 0.30.0rc2's mock turns any plain-JSON answer into a dict, and GenVM v0.6's SDK rightly rejects a dict as the answer to a text prompt (a real node returns text). v1.1's answers were wrapped in a ```json fence, so they stayed text. `tests/conftest_v6.py` now keeps text answers as text; the contract did not change. v2 has run live on GenLayer Studio only.
- `tests/direct/test_demo_cases.py` runs the ten cases on the exact page text, on both timetables, alone and all together in one contract, with each scheduled reading dropped in turn, plus the planted-instruction and wrong-page attacks. The skipped tests are drops of a third or fourth reading in two-reading cases.
- `tests/direct/test_auction_deposit_review1.py` holds the tests for the fixes after the first independent review.
- `tests/direct/test_auction_deposit_more.py` holds the tests added for every break the first mutation check found uncaught.
- `tools/mutate.py` breaks the contract on purpose, one change at a time (150 changes), and checks that the tests catch each one; three further changes are listed as equivalent, with the reasons.
- GenVM v0.6 (Testnet Bradbury): `bradbury/port.py` makes `bradbury/build/auction_deposit.py` and the compressed `auction_deposit_packed.py` (12.3 KB; ClaimEscrow's 15.5 KB packed build deployed on Bradbury where its 42.7 KB plain build did not); `tools/test_v6.sh` runs the unchanged tests against either with genlayer-test 0.30.0rc2 (`pip install --pre genlayer-test==0.30.0rc2`) and `tests/conftest_v6.py`.

---
Built by Brilliant Nodes on GenLayer. Fictional demo; test GEN only; not legal advice.
