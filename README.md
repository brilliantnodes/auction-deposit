# AuctionDeposit

**A safe way to put down a bid deposit at a distressed-property auction.**

When a bank or loan servicer auctions a repossessed property, every bidder must first lodge a deposit. Unsuccessful bidders wait for their money back, auctions are often cancelled or suspended, and some winners walk away without paying the rest of the price. AuctionDeposit holds every bidder's deposit in one escrow on [GenLayer](https://genlayer.com). The money moves only on what the official auction record says: unsuccessful bidders are refunded, the winner's deposit goes to the creditor as part of the price once the record shows the balance paid, and it goes to the creditor as a penalty if the winner defaults. A cancelled or suspended auction refunds everyone, the winner too if the award is annulled or suspended after the win.

**New in v2 (December 2026): the ruling moves the deposit.** v2 reads Greek auction records, reads the judge's order about the property (several AI validators must agree what it does; code checks the land-registry number and which auction it is about exactly), and holds the winner's deposit through the objection period. See [What changed in v2](#what-changed-in-v2) and the page https://brilliantnodes.github.io/auction-deposit/v2/ (with a [line-by-line code diff](https://brilliantnodes.github.io/auction-deposit/v2/diff.html)).

**Why it matters:** in 2025 Greece published **67,443** auction notices for about **30,000** properties, but only **9,876** properties changed hands; one property can be auctioned three or four times a year (Landea data, reported by [PowerGame.gr](https://www.powergame.gr/akinita/1301571/meiothikan-kata-21-oi-agores-akiniton-apo-pleistiriasmous-gia-poious-logous/), Feb 2026). About **1 in 7** auctions succeeds now (14% in Q1 2026, IOBE and Cepal; 1 in 5 is the IMF's four-year average), and nearly **300,000** auction listings are waiting, repeats of the same property included ([euro2day](https://www.euro2day.gr/en2/article/2358318/nearly-300000-properties-in-line-for-auction)). Europe's largest banks hold **€373bn** of bad loans (gross non-performing exposures of EU significant banks, Q2 2025, [Banca Ifis Market Watch NPL 2025](https://www.bancaifis.it/app/uploads/2025/09/MW_Npl_Sep25_ENG_20250926.pdf)).

Status: **work in progress**. Contract v2 (`contracts/auction_deposit_v2.py`) is the current version, revised after an independent audit on 7 Dec 2026 (every finding fixed; see [After the audit](#after-the-audit-of-7-dec-2026)); the accepted v1.1 (`contracts/auction_deposit.py`) is unchanged and still runs the "Try it yourself" page's v1.1 stories.

**Try it yourself:** https://brilliantnodes.github.io/auction-deposit/app/ runs your own fictional auction on GenLayer Studio with free temporary accounts (creditor and two bidders; about 20 to 35 minutes). Choose **v1.1** (English record: paid, defaulted or cancelled) or **v2** (Greek record and a court decision: a suspension while the platform lags, a conditional suspension, or an annulment after payment; v2 visitor contract [`0xB945…0d5E`](https://explorer-studio.genlayer.com/address/0xB94593E12D90A08669A0aeae59A2144F966A0d5E), deployed after the audit, `tools/deploy_visitor_v2.py`; record pages and decisions published to 31 Jan 2027; headless click-throughs on Studio: `examples/try/e2e-v2d-*/` on the current contract, `examples/try/e2e-v2-*/` on the earlier one). **Milestone summary:** [MILESTONE.md](MILESTONE.md). Everything in the demo is fictional: the auction platform, creditor, properties and bidders. Test GEN only. Not legal advice.

**The article:** [Who holds the deposit? A proposal for settling property-auction deposits from the official auction record](https://brilliantnodes.github.io/auction-deposit/article.html). **For reviewers:** [REVIEWERS.md](REVIEWERS.md).

## What changed in v2

v2 is the milestone "AuctionDeposit v2: the ruling moves the deposit". It is a new contract file, `contracts/auction_deposit_v2.py`; the accepted `contracts/auction_deposit.py` (v1.1) is not touched. A plain-words page with a visible before/after table: https://brilliantnodes.github.io/auction-deposit/v2/. Code diff, line by line: https://brilliantnodes.github.io/auction-deposit/v2/diff.html; what changed in the tests: https://brilliantnodes.github.io/auction-deposit/v2/tests.html; code only (contracts, tests, tools, no generated pages) [on GitHub](https://github.com/brilliantnodes/auction-deposit/compare/717ab88...v2-code).

| | v1.1 (accepted) | v2 |
|---|---|---|
| Record language | English phrases only: a Greek record reads UNCLEAR and everyone waits for the refund deadline | English and Greek. Code drops Greek accents (also polytonic ones) and reads a final ς as σ before comparing (`_fold`), so «ΑΝΕΣΤΑΛΗ», «Ανεστάλη» and «ανεσταλη» are one phrase |
| What validators read | the auction record | the record, and court decisions about the property: new call `read_ruling(auction_id, ruling_url)` |
| A court suspends the auction | moves money only when the platform's status says "Suspended" | a confirmed, unconditional suspension of this auction refunds everyone even while the platform still says "Scheduled". It must name this property's land-registry code and identify this auction (its code, or its date). A conditional one, a 50% share only, another property, another auction of the same property, one naming no auction, or a rejected application moves nothing |
| The sale is annulled after payment | too late: the winner's deposit was already the creditor's | the deposit is HELD through the objection period; a confirmed annulment refunds the winner too |
| When the winner's deposit reaches the creditor | as soon as "Paid in full" is seen twice | when the objection period (`hold_seconds`) ends, counted from the confirmed registration of the award summary; with an objection pending, at a ruling that ends it or at the long stop (`longstop_seconds`). With no land-registry code and `hold_seconds = 0`, exactly v1.1 (with a code and hold 0, a confirmed ruling can still refund everyone before the payment) |
| Conflicts between record, rulings and deadlines | not defined | a written precedence order, one test per rule |

**No land-registry code and hold 0 is v1.1, shown three ways** (for every record v1.1 can read: a Greek record, which v1.1 reads as unclear, now reads). (1) The whole v1.1 suite runs unchanged against v2: `AD_CONTRACT=contracts/auction_deposit_v2.py pytest tests/direct` gives the same 259 passed. (2) `tests/v2/test_v2_equivalence.py` runs six scenarios on v1.1 and on v2 and compares every return value, log line, payout and claim with one golden record of v1.1's output (`examples/equivalence/v11-outputs.json`): identical, terms digest included. (3) Live: the English control case in run v2b (hold 0, no land-registry code) settles exactly as v1.1 does.

### Reading a ruling
Each validator fetches the decision (from a ruling host frozen at deployment) and its model fills a fixed form: `outcome` (grants, rejects, partial, inadmissible), `type` (suspension under art. 938 ΚΠολΔ, annulment objection under arts. 933 to 934, other), `conditional` (for example a guarantee to be posted first), `scope` and `share_percent` (the whole property or a share such as 50%), the land-registry code (ΚΑΕΚ), the auction code and the auction date the decision names, and one sentence copied from the operative part. Plain code then checks that the sentence and the KAEK stand in the operative part (after the last «ΓΙΑ ΤΟΥΣ ΛΟΓΟΥΣ ΑΥΤΟΥΣ») of its own copy of the page, that the KAEK has the form of 12 digits (optionally /n/n for a flat), and validators must agree **exactly** on every field. The model never decides who is paid: code derives the effect, and only if the KAEK equals the escrow's exactly, the decision identifies **this auction** (it names this auction's code; or, if it names no code, an auction date that equals the day deposits close, in Greek time: code reads the date itself from the copied text, «18 Δεκεμβρίου 2026», 18/12/2026 and so on, and checks it stands on the page), the order covers this auction's share, and it is unconditional. A decision about another auction of the same property (another code, an earlier or later date) or one that names no auction moves nothing. Like a record state, a ruling counts once seen twice, `confirm_seconds` apart.

### Why it needs AI: a fair comparison and a held-out test
**In short:** on 25 new decisions written after the audit, GenLayer's validators got the money effect right in **70 of 75 readings**: all 70 readings they agreed on were right, and 5 transactions on a busy Studio ended with no agreement (nothing moves on those). The best rule list, tuned on the first 26 decisions, got **15 of 25**. On the first 26 decisions that tuned list is perfect, so the first set alone proved little; the held-out set is the real test.

**The first set and the day-1 gate (6 Dec).** We wrote 26 fictional Greek decisions about one flat (`docs/rulings/`, watermarked «ΦΑΝΤΑΣΤΙΚΗ ΑΠΟΦΑΣΗ / FICTIONAL»; expected readings in `examples/rulings/rulings.json`), fixed before any run. Gate, set before the run: at least 90% of readings exactly the expected structured reading (accuracy against the known answer; a reading with no agreement counts as a miss). Runs g1 and g2: 104 of 104 exact. The probe contract (`tools/probes/ruling_probe.py`) is v2's own source with a one-method contract on top, so it measures exactly what `read_ruling()` agrees on.

**What the audit found, and what we changed.** (1) The rules were weaker than the AI's setup: they only checked that the property code appeared somewhere on the page, while the contract checks the AI's reading in code. Given the same checks, the verb table gets 19 of 26, and with seven phrases added after seeing the traps it gets 26 of 26. (2) The AI's instructions used the trick decisions' own words as examples («εν μέρει», «εξ αδιαιρέτου», «ως απαράδεκτη», «ως εκπρόθεσμη», a guarantee, revoking a suspension). They are gone: the instructions now define each field in general English terms and contain no Greek cue words. Run g3 on the first set with the new instructions: 52 of 52 money effects right, 50 of 52 exact (both misses read r21, an annulment for a 50% share only, as "partial" rather than "granted for a share"; the money effect is the same). (3) 25 new held-out decisions (`docs/rulings/heldout/`, `tools/make_heldout.py`) with fresh wording: sentence-case verbs, other verbs («Κηρύσσει άκυρο», «Διατάσσει την αναστολή», «Αίρει την αναστολή»), conditions written «με την προϋπόθεση», «αφού προηγουμένως καταβάλει», «τελεί υπό την αίρεση», shares as «ιδανικό μερίδιο (1/2)», partial grants «κατά ένα μέρος», a dismissal «ως αόριστη», a time-limited suspension, and auctions identified by their date, including an old 2025 suspension of the same flat. Their expected readings were committed (9f4b25d) before the runs.

| Method (no AI unless stated) | First 26 decisions | 25 held-out decisions |
|---|---|---|
| Word list, as first published | 11 | 10 |
| Verb table, as first published | 15 | 11 |
| Word list + the contract's code checks | 15 | 14 |
| Verb table + the contract's code checks | 19 | 15 |
| Verb table + checks + 7 phrases written after seeing the first set | **26** | **15** |
| GenLayer validators on Studio (readings, money effect right) | g1+g2 (first instructions): 104 of 104; g3: 52 of 52 | h1: 45 of 50 (5 no agreement); h2: 25 of 25; **total 70 of 75** |

Exactly right on every field, held-out: 70 of 75 readings (h1 45 of 50, 90.0%; h2 25 of 25). What the rules miss on the held-out set: sentence-case or other verbs (h01, h15, h17, h21, h22, h25), conditions in new words (h02, h11), a half share written as «ιδανικό μερίδιο (1/2)» (h04, h18), and, for the word lists, rejections and dismissals that still contain «αναστολή». The validators also resisted a planted instruction in Greek (h14) and in English (h21). Which models voted: `examples/probes/validator-votes-g3-h1-h2.json` (Studio picks a committee of five for each transaction from 20 validators running 15 model configurations: GPT, Claude, Gemini, Grok, Mistral, Qwen, DeepSeek, Kimi, GLM, MiniMax, Gemma and gpt-oss; a typical reading shows 3 agreeing votes and 2 idle; snapshot `examples/probes/studio-validators.json`). Records: `examples/probes/ruling-probe-{g1,g2,g3,h1,h2}.json`; baselines: `python3 tools/baseline.py` (`examples/rulings/baseline.json`); every probe transaction in [PROGRESS.md](PROGRESS.md).

Fine print: the held-out set was written by the same team as the contract and the rules, so it is not independent; a rule-writer could again add phrases for its wording (that is the point: each new phrasing needs a new rule). Run h1 ran while Studio was busy; its 5 misses are transactions that timed out or were cancelled, not wrong readings.

### The objection hold and its timing
Real-world grounding (simplified; see Limits): bids need a guarantee of 30% of the first-offer price (art. 965 §1 ΚΠολΔ, as amended by ν. 4842/2021); the winner pays the price by the 10th working day (art. 1004 §1); an objection seeking annulment of the auction is filed with the Single-Member Court of First Instance within **60 days of the registration (μεταγραφή) of the award summary** (arts. 933 and 934 §1(b)), and the judgment can come many months later; a suspension is ordered under art. 938. The price is not handed to the creditor at once in real procedure either: it is deposited until the distribution among creditors is settled. So a hold copies reality rather than adding friction.

In v2: "Paid in full" seen twice puts the winner's deposit in a new state, HELD. The objection period (`hold_seconds`) starts when the record's registration line is seen twice (a date such as 03/12/2026, or a phrase such as «Μεταγράφηκε»; the period starts at that confirmation, not on the printed date, which only shows that the summary is registered), or at the confirmed payment with `hold_from = "payment"` for a record that prints no such line. If the record shows an objection pending («Ασκήθηκε - εκκρεμεί»), the hold runs until a confirmed ruling ends it (an annulment refunds everyone; a rejection or dismissal ends the objection, and a record that still shows it pending afterwards does not re-open it) or until the long stop, `longstop_seconds` after the confirmed payment. At the end of the hold, and at the long stop, the deposit goes to the creditor as part of the price, because the award stands until a court annuls it. Every deadline still takes effect 30 minutes late, as in v1.1. The demo compresses months into minutes.

**Precedence, highest first** (top of the contract; `tests/v2/test_v2_precedence.py` has one test per conflict):
1. Money already paid out stays paid out: a settled auction reads nothing more.
2. Deadlines first: a reading or ruling stamped at or after the deadline that applies does not count.
3. A confirmed annulment refunds everyone, the winner too, whatever the record says ("Paid in full" included).
4. A confirmed suspension refunds everyone before the payment is confirmed; once the deposit is HELD it moves nothing (the award stands).
5. The record: v1.1's rules; while HELD, "Cancelled" refunds everyone, "Suspended" and "No bidders" move nothing, an objection pending extends the hold, an objection dismissed ends it.
6. Rulings that move nothing never block a later one: at most 8 rulings wait for their second reading, and one that would move nothing gives way to a new one. Among rulings, the first confirmed one that moves money decides.

### Live on GenLayer Studio
Run v2b (Sun 6 Dec, from 23:02 Dubai): seven fictional auctions, each in its own v2 contract, 7 deploys and 74 further transactions. **7 of 7 cases ended exactly as planned**, every party withdrew, and every contract's balance, locked and credited amounts are zero at the end. Cases: paid, objection period passes, deposit to the creditor; paid, objection pending, court annuls, everyone refunded (winner too); paid, objection pending, court rejects it, deposit to the creditor at the end of the period; conditional suspension moves nothing, then the Greek record shows «Ανεστάλη» and everyone is refunded; unconditional suspension refunds everyone while the platform still says «Προγραμματισμένος»; an annulment for another land-registry code moves nothing and the long stop releases the deposit; and an English control with hold 0 that settles exactly as v1.1. Record `examples/live-studio-v2-v2b.json`; every transaction hash with Dubai times in [PROGRESS.md](PROGRESS.md); the run's table on the [v2 page](https://brilliantnodes.github.io/auction-deposit/v2/).

**Run v2c (Mon 7 Dec, from 10:18 Dubai), on the contract after the audit:** the same seven cases plus "old-ruling", the audit's own example (a winner is confirmed, a 2025 suspension of the same flat that names no auction code is read twice and moves nothing, then the winner pays). 8 deploys and 85 further transactions. **8 of 8 cases ended exactly as planned**, every party withdrew, and every contract ends with balance, locked and credited amounts at zero. The long-stop case's final settle and withdrawals were sent by hand with the same code and the case's own accounts, after the container paused the runner while it waited (noted in the record). Record `examples/live-studio-v2-v2c.json`. A first attempt (v2a) was stopped before any deposit when one Studio transaction stayed PENDING for over ten minutes on the shared contract; it is kept in `examples/aborted/`.

### New calls and terms
- `__init__(record_hosts, min_confirm_seconds, ruling_hosts="")`: ruling hosts default to the record hosts.
- `open_auction(..., kaek="", share_percent=100, hold_seconds=0, longstop_seconds=0, hold_from="registration")`: left at their defaults, the terms and their digest are exactly v1.1's.
- `read_ruling(auction_id, ruling_url)`: its reading has `outcome`, `type`, `conditional`, `scope`, `share`, `kaek`, `auction` and `date` (the auction date as YYYY-MM-DD, read only when the decision names no auction code); `get_auction()` adds `hold` and `rulings_waiting` (with each waiting ruling's effect) for a v2 auction; `get_rules()["v2"]` shows the Greek tables, the ruling labels, the effects, the identification rule and the precedence.

### After the audit of 7 Dec 2026
An independent audit of the milestone (verdict "ready after fixes") listed 2 high, 6 medium and 10 low findings. Each is fixed or answered:

| Finding | What we changed |
|---|---|
| **High 1.** A ruling naming no auction code moved money in every auction of that flat, past or future | A ruling moves money only if it names this auction's code, or, with no code, an auction date equal to the day deposits close (Greek time). The auditor's case (a 2025 suspension of the same flat, no code) now moves nothing: a test, and live case "old-ruling" in run v2c |
| **High 2.** Weak baseline; the AI prompt contained the trap words | Fair and tuned baselines published; prompt rewritten with no Greek cue words; 25 new held-out decisions, results above as they came out |
| **Medium 1.** A stale record re-opened an objection a ruling had ended | Once a confirmed ruling ends an objection, a record still showing it pending is logged and ignored |
| **Medium 2.** Eight harmless rulings could block a real one (precedence rule 6) | A waiting ruling that moves nothing gives way to a new one; the list still holds at most 8 that would move money |
| **Medium 3.** The GitHub compare link showed no tests (2,989 files) | A tests page (https://brilliantnodes.github.io/auction-deposit/v2/tests.html) with the diffs, and a code-only compare between the accepted v1.1 commit (717ab88) and the review branch `v2-code` (contracts, tests, tools and docs text; no generated pages) |
| **Medium 4.** Try it v2 stopped working on 16 Dec | New v2 visitor contract; record pages and decisions published to 31 Jan 2027 (v1.1 pages too). The first new contract (`0xE719…b2BA`) stalled on Studio after an internal GenVM error; the page uses a second one with the same source, `0xB945…0d5E` |
| **Medium 5.** Phone layout: chart bars 0 px, v2 column off-screen | Stacked layout under 600 px for the chart and every table, checked at 390 px |
| **Medium 6.** 5 of the auditor's 13 extra mutants survived | Tests added for each; all 5 are in the mutation check, with mutants for every fix |
| Low 1. Greek folding missed polytonic letters | Polytonic letters and every combining mark folded; the comment says exactly what is folded (and that look-alike Latin letters read as unclear) |
| Low 2. "127 new tests" vs "333" | One count everywhere: test cases that pass, with test functions in brackets |
| Low 3. "hold 0 is exactly v1.1" needed "and no KAEK" | Wording fixed in the README, the page and the contract |
| Low 4. The aborted Try it auction still held 1 GEN | `settle()` called: locked is 0. The refund sits credited to a temporary browser account whose key was not kept, so 1 test GEN stays unclaimed on the old contract (`examples/try/aborted-auction-1-settled.json`) |
| Low 5. The article still said a Greek record reads as unclear | Fixed |
| Low 6. A printed registration date does not start the period | Documented: the period starts when the registration line is confirmed |
| Low 7. "losers" | "unsuccessful bidders" everywhere |
| Low 8. Fictional KAEKs used a real-looking prefix | New material uses the prefix 00 (we found no such area code in use); pages of past runs keep their old codes as records |
| Low 9. Confusing end reason; the "conditional" story never run on Studio; which models vote | Reasons now say how the objection ended. The "conditional" story clicked through on Studio and settled as designed (`examples/try/e2e-v2d-conditional/`; its last record reading was sent from a script account after the page's reading budget ran out, see the note there). Voting models listed |
| Low 10. Long diff lines clipped | Lines wrap |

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
| 1 | Won, balance paid in full | Completed, winner B-1102, balance "Awaiting payment", later "Paid in full" | The two unsuccessful bidders get their deposits back; the winner's deposit goes to the creditor as part of the price. |
| 2 | Won, then the winner defaulted | Completed, winner B-1201, "Awaiting payment", later "Buyer in default" | The unsuccessful bidders get their deposits back; the winner did not pay the rest, so its deposit goes to the creditor as the penalty. |
| 3 | Won, balance never shown paid | Completed, winner B-1303, "Awaiting payment" | The unsuccessful bidders get their deposits back; no payment shows within the winner's payment window, so its deposit is forfeited to the creditor. |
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
- **v2, the KAEK:** a ruling whose operative part prints no land-registry code moves nothing; not every property is fully registered with the cadastre yet. The suffix form for flats (/n/n) is not taken from an official source. The demo's codes start with 00, a prefix we have not found in use (pages of runs before 7 Dec 2026 keep their earlier codes).
- **v2, which auction:** a ruling must name this auction's code or, with no code, its date (the day deposits close, Greek time). One naming neither moves nothing. A date the decision gives only in its reasons was read less steadily on Studio (one demo decision was read with and without its date, so it took seven readings to be seen twice the same way); that delays a ruling but moves no money wrongly. The demo decisions now name the date in the operative part too. An auction adjourned to a new date keeps its first date in the terms, so a decision naming only the new date moves nothing (the record still decides). In the Try it demo one decision per story and day covers every visitor auction of that day, because each is the same fictional property.
- **v2, what a ruling can do:** conditional, partial and share-only orders move nothing; the record (or a person) decides what happens next. The long stop releases the deposit to the creditor even if an objection is still pending then.
- **v2, Greek wording:** the Greek phrase tables are written for this demo and have not been checked against real platform wording. Greek accents (monotonic and polytonic) and combining marks are folded; look-alike letters from another script (a Latin A inside a Greek word) are not, so such a word reads as unclear.
- **v2, the AI test:** the held-out decisions were written by the same team as the contract and the rules; an independent set would be a stronger test. The decisions are fictional; their wording imitates the shape of Greek civil decisions in simplified form.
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
tools/test_v6.sh /path/to/v6-venv --v2                       # v2: 731 passed, 28 skipped (v1.1 suite + v2 suite) on GenVM v0.6

# v2
AD_CONTRACT=contracts/auction_deposit_v2.py PYTHONPATH=. venv/bin/pytest tests/direct -q   # the v1.1 suite, unchanged, on v2: 259 passed, 28 skipped
PYTHONPATH=. venv/bin/pytest tests/v2 -q                                                  # 472 passed (162 test functions)
PYTHONPATH=. venv/bin/python tools/mutate_v2.py --jobs 2                                  # 329 of 329 mutants caught (159 from v1.1, 170 new; 5 equivalents listed) (examples/mutation-v2.log)
python3 tools/baseline.py                                                                 # the rule baselines (as published, fair, tuned) on the 26 rulings and the 25 held-out ones
```
- v2 tests (`tests/v2/`): `test_v2_greek.py` (folding: accents, capitals, final sigma, decomposed accents; Greek phrases, labels and qualifiers; Greek records moving money), `test_v2_rulings.py` (KAEK form; every check on the model's form; every effect; agreement; seen twice per address; adversarial decisions: planted instructions, the flat next door, a near-miss code, a code only in the reasons, another auction), `test_v2_ruling_set.py` (all 26 published decisions and the 25 held-out ones with a faithful answer, the baseline numbers, and that the held-out set and the AI instructions share no cue words), `test_v2_hold.py` (the hold to the second: registration, payment start, objection pending, long stop, dismissal, rulings ending an objection; the record's registration and objection lines; v2 terms), `test_v2_precedence.py` (one test per conflict), `test_v2_equivalence.py` (v1.1 and v2 against v1.1's golden output), `test_v2_live_plan.py` (the live run rehearsed on the exact page text), `test_v2_probe.py` (the probe is v2's own source), `test_v2_audit2.py` (every fix after the audit of 7 Dec 2026: which auction a ruling is about, dates and Greek time, a ruled objection stays ended, idle rulings give way, folding, and a test for each of the auditor's five surviving mutants), `test_v2_try2.py` (the Try it v2 stories rehearsed on the exact page text).
- `tools/mutate_v2.py` applies v1.1's 150 mutants to v2 (where v2 has a v1.1 line twice, for records and for rulings, each copy is broken separately) and adds v2's own; each mutant runs both suites.
- GenVM v0.6 (Testnet Bradbury): `tools/test_v6.sh /path/to/v6-venv --v2` builds the packed v2 (and the ruling probe) for GenVM v0.6 and runs both suites against it: **731 passed, 28 skipped** (the 259 v1.1 tests and the 472 v2 test cases). The first try failed 73 v2 tests: genlayer-test 0.30.0rc2's mock turns any plain-JSON answer into a dict, and GenVM v0.6's SDK rightly rejects a dict as the answer to a text prompt (a real node returns text). v1.1's answers were wrapped in a ```json fence, so they stayed text. `tests/conftest_v6.py` now keeps text answers as text; the contract did not change. v2 has run live on GenLayer Studio only.
- `tests/direct/test_demo_cases.py` runs the ten cases on the exact page text, on both timetables, alone and all together in one contract, with each scheduled reading dropped in turn, plus the planted-instruction and wrong-page attacks. The skipped tests are drops of a third or fourth reading in two-reading cases.
- `tests/direct/test_auction_deposit_review1.py` holds the tests for the fixes after the first independent review.
- `tests/direct/test_auction_deposit_more.py` holds the tests added for every break the first mutation check found uncaught.
- `tools/mutate.py` breaks the contract on purpose, one change at a time (150 changes), and checks that the tests catch each one; three further changes are listed as equivalent, with the reasons.
- GenVM v0.6 (Testnet Bradbury): `bradbury/port.py` makes `bradbury/build/auction_deposit.py` and the compressed `auction_deposit_packed.py` (12.3 KB; ClaimEscrow's 15.5 KB packed build deployed on Bradbury where its 42.7 KB plain build did not); `tools/test_v6.sh` runs the unchanged tests against either with genlayer-test 0.30.0rc2 (`pip install --pre genlayer-test==0.30.0rc2`) and `tests/conftest_v6.py`.

---
Built by Brilliant Nodes on GenLayer. Fictional demo; test GEN only; not legal advice.
