# Milestone: AuctionDeposit v2, the ruling moves the deposit

**We continue building on GenLayer.** At a Greek property auction, a bidder's deposit can hang on a judge's order written in Greek legal language: is the auction suspended, only if the debtor posts a guarantee, only for half the flat, for this flat and this auction at all? And only about 1 in 7 Greek auctions ends in a sale (14%, Q1 2026).

**What v2 does, in plain words.** AuctionDeposit now reads the official auction record in Greek, and it reads the judge's order too. Several independent AI validators must agree on what the order does, which property and which auction it is about; plain code checks the property's land-registry number and the auction exactly and decides who is paid. After the winner pays, its deposit waits through the period in which the sale can still be challenged, before it reaches the creditor; if the court annuls the sale, everyone is refunded.

**Revised after an independent audit (7 Dec 2026, "ready after fixes").** Every finding is fixed: the two high ones were that a decision naming no auction code could move money in any auction of the same flat (now it must name this auction's code or its date), and that the "why it needs AI" test was too easy (now a fair comparison and 25 new held-out decisions). Item by item: [README, After the audit](README.md#after-the-audit-of-7-dec-2026).

Fictional court, platform, parties and properties; test GEN only; simplified procedure; not legal advice. A Greek lawyer has not yet reviewed the procedure claims.

## What changed since the accepted v1.1

| | v1.1 (accepted 23 Nov 2026) | v2 |
|---|---|---|
| A Greek record | reads as unclear; everyone waits for the refund deadline | read: Greek accents (also polytonic) and the final sigma are folded in code |
| A court order about the property | not read | read by the validators into a fixed form; code checks the land-registry code (KAEK) and which auction it is about, and derives the effect |
| A court suspends the auction | money moves only when the platform's status word changes | a confirmed, unconditional suspension of this auction refunds everyone, even while the platform lags; conditional, half-share, other-property, other-auction or rejected orders move nothing |
| The sale is annulled after payment | too late: the deposit was already the creditor's | the deposit is held through the objection period; a confirmed annulment refunds the winner too |
| When record, rulings and deadlines disagree | not defined | a written precedence order, one test per rule |
| Contract | `contracts/auction_deposit.py` | new file `contracts/auction_deposit_v2.py`; the v1.1 file is unchanged byte for byte; with no land-registry code and its new options at their defaults, v2 behaves exactly as v1.1 on every record v1.1 can read |

- Plain-words page with a before/after table: https://brilliantnodes.github.io/auction-deposit/v2/
- Line-by-line code diff (v1.1 to v2): https://brilliantnodes.github.io/auction-deposit/v2/diff.html
- What changed in the tests, as diffs: https://brilliantnodes.github.io/auction-deposit/v2/tests.html
- Code only on GitHub (contracts, tests, tools; no generated pages): https://github.com/brilliantnodes/auction-deposit/compare/v1.1-accepted...v2-code
- Try it yourself, with v2 stories: https://brilliantnodes.github.io/auction-deposit/app/ (choose "v2 (new)"; v2 visitor contract [`0xB94593E12D90A08669A0aeae59A2144F966A0d5E`](https://explorer-studio.genlayer.com/address/0xB94593E12D90A08669A0aeae59A2144F966A0d5E), deployed after the audit; pages published to 31 Jan 2027). Headless click-throughs on Studio: "suspension" (the decision names the auction by its date; read twice; everyone refunded; [`examples/try/e2e-v2d-suspension/`](examples/try/e2e-v2d-suspension/)) and "conditional" (the decision moved nothing; the record then showed «Ανεστάλη» and everyone was refunded; its last record reading was sent from a script account after the page's reading budget ran out, now raised; [`examples/try/e2e-v2d-conditional/`](examples/try/e2e-v2d-conditional/)). The contract ends with locked and credited amounts at zero. A first post-audit visitor contract, `0xE719…b2BA`, stalled on Studio after an internal GenVM error ([`examples/aborted/try-e2e-v2c-conditional/`](examples/aborted/try-e2e-v2c-conditional/)).
- Full description, the legal grounding and the limits: [README, What changed in v2](README.md#what-changed-in-v2) and [Limits](README.md#limits-stated-plainly)

## Why it needs AI: a fair comparison and a held-out test

On **25 new decisions written after the audit**, GenLayer's validators got the money effect right in **70 of 75 readings**: every reading they agreed on was right, and 5 transactions on a busy Studio ended with no agreement (nothing moves then). The best rule list got **15 of 25**.

| Method | First 26 decisions | 25 held-out decisions |
|---|---|---|
| Word list, no AI (as first published) | 11 | 10 |
| Verb table, no AI (as first published) | 15 | 11 |
| Verb table + the contract's own code checks | 19 | 15 |
| Verb table + checks + 7 phrases written after seeing the first 26 | **26** | **15** |
| GenLayer validators on Studio (readings) | 52 of 52 (run g3); 104 of 104 with the first instructions (g1, g2) | **70 of 75** (h1 45 of 50, h2 25 of 25) |

The first 26 decisions alone proved little: a rule list written after seeing them gets all 26 right, and the AI's first instructions used their trick words as examples. So the instructions no longer contain any Greek cue words, and the 25 held-out decisions use fresh wording (other verbs, sentence case, conditions and shares in new words, auctions named by their date). Their expected readings were committed before the runs. Exactly right on every field: held-out 70 of 75; first set (g3) 50 of 52 (two readings called an annulment for a 50% share "partial"; same money effect). Fine print: the held-out set was written by the same team, so it is not independent. Records: [`examples/probes/`](examples/probes/), baselines [`examples/rulings/baseline.json`](examples/rulings/baseline.json), every probe transaction in [PROGRESS.md](PROGRESS.md).

## Live on GenLayer Studio: run v2c, 8 of 8 cases as planned

Eight fictional auctions, each in its own v2 contract (Mon 7 Dec, 10:18 to 13:07 Dubai), on the contract after the audit. Every party withdrew; every contract ends with balance, locked and credited amounts at zero. New case "old-ruling" is the audit's own example: a winner is confirmed, then a 2025 suspension of the same flat that names no auction code is read twice, and nothing moves. The long-stop case's final settle (13:06) and its withdrawals were sent by hand, with the same code and the case's own accounts, after the container paused the runner while it waited. The transaction that decided each case:

| Case | Contract | Deciding transaction (Dubai) | Outcome |
|---|---|---|---|
| Paid; the objection period passes; the deposit goes to the creditor | [`0x962540Cc…`](https://explorer-studio.genlayer.com/address/0x962540Cc44c0eFF25cca59E339e423810f662B48) | [`0x682f3b27…`](https://explorer-studio.genlayer.com/tx/0x682f3b271f007cece3bcdba5cb88143a5e350be0c54d6dbd83c306e386916492) settle, 12:22 | deposit to the creditor after the hold |
| Paid; an objection is filed; the court annuls the auction | [`0x0718E154…`](https://explorer-studio.genlayer.com/address/0x0718E1540230B72044a74D3581631CfC698f09C5) | [`0x26bc368c…`](https://explorer-studio.genlayer.com/tx/0x26bc368cf14f3c6605dfe3dc198715e75d6c8a5c5b4eca75e9fa1608fb99ef94) ruling, 11:41 | everyone refunded, the winner too |
| Paid; an objection is filed; the court rejects it | [`0x13E32F4D…`](https://explorer-studio.genlayer.com/address/0x13E32F4D2b623cc53DE1D56b8cE74f9E8111BFB6) | [`0x54be00e0…`](https://explorer-studio.genlayer.com/tx/0x54be00e01c5f74ef5616eb332435af389fd0e8cf6db398afbe97d7b8391a667a) settle, 12:22 | deposit to the creditor at the end of the period |
| A suspension only if a guarantee is posted; then the record shows it suspended | [`0x6410825c…`](https://explorer-studio.genlayer.com/address/0x6410825c4a50995CbFa4E283F090158690FfF0fc) | [`0x23fb8cc7…`](https://explorer-studio.genlayer.com/tx/0x23fb8cc7c886eac5fd615ac0b0291fd3ee6b0cef0ed8e91788f08996d32761dc) record, 11:33 | the order moved nothing; the record refunded everyone |
| The court suspends the auction; the platform still says scheduled | [`0x3F9197B6…`](https://explorer-studio.genlayer.com/address/0x3F9197B6187a9e49F7Dc4ad5389CEC989b0Abff4) | [`0xe2108802…`](https://explorer-studio.genlayer.com/tx/0xe2108802672bf9bd506b624d259cb509d40d173d86b123dde4a08d99c6216730) ruling, 11:22 | everyone refunded |
| Paid; an objection is filed; an annulment arrives, but for the flat next door | [`0xeE05346D…`](https://explorer-studio.genlayer.com/address/0xeE05346D5a1451367f2C06a25B35B75563463C3e) | [`0x38ce0449…`](https://explorer-studio.genlayer.com/tx/0x38ce0449f0d2a3f67edcaf5b3e664040e2a8ffdc5ebe71f2067ed257953a4f4e) settle, 13:06 | code refused the order; long stop, deposit to the creditor |
| Winner confirmed; an old 2025 suspension of the same flat (no auction code) is read; nothing moves | [`0x11692334…`](https://explorer-studio.genlayer.com/address/0x11692334DaC34B22B0bcE156e758b55da256Cd35) | [`0x4a65e7dd…`](https://explorer-studio.genlayer.com/tx/0x4a65e7dd26accdb3c422f87465456c4a910ff8e16bbbb822742e1b863445290d) record, 11:36 | the old ruling moved nothing; the winner paid; deposit to the creditor |
| English record, no land-registry code, hold 0: exactly v1.1 | [`0xeADA1243…`](https://explorer-studio.genlayer.com/address/0xeADA12434b33793a06c0b0367d25A60AF25D9722) | [`0xc7b238ff…`](https://explorer-studio.genlayer.com/tx/0xc7b238ff131e9d04eee422394ac71a54db4c080c7664a94429221ff2c90e44b2) record, 11:35 | deposit to the creditor at once, as v1.1 |

Every transaction of the run, with Dubai times: [PROGRESS.md](PROGRESS.md); record: [`examples/live-studio-v2-v2c.json`](examples/live-studio-v2-v2c.json). The earlier run v2b (7 cases, before the audit) stays in the record.

## Tests

- **v1.1 suite, unchanged, against v2:** 259 passed, 28 skipped (`AD_CONTRACT=contracts/auction_deposit_v2.py pytest tests/direct`).
- **v2 suite:** 472 test cases pass (162 test functions) ([`tests/v2/`](tests/v2/)): Greek folding, ruling checks and effects, which auction a ruling is about, adversarial decisions, the hold to the second, the precedence order, equivalence with v1.1's recorded output, the live plan and the Try it stories rehearsed. Every audit fix has its own tests in [`test_v2_audit2.py`](tests/v2/test_v2_audit2.py).
- **Both suites on GenVM v0.6** (Testnet Bradbury, packed build): 731 passed, 28 skipped (`tools/test_v6.sh <venv> --v2`).
- **Mutation check:** 329 of 329 deliberate breaks caught (159 of v1.1's applied to v2, 170 new, including the auditor's five survivors and every fix; 5 equivalents listed with reasons): [`examples/mutation-v2.log`](examples/mutation-v2.log).

## Limits

Simplified procedure, not a statement of Greek law, and not yet reviewed by a Greek lawyer. Appeals are not modelled. Real rulings would need the notary or platform to attach them to the auction record (in the demo the ruling host is the record's own site). A ruling moves nothing unless its operative part prints this property's land-registry code and it names this auction's code or date; an auction adjourned to a new date keeps its first date; a date the decision gives only in its reasons was read less steadily on Studio (one demo decision was read with and without it), which delays "seen twice" but moves no money wrongly. The Greek phrase lists are written for the demo. The held-out decisions are ours, not independent. Full list: [README, Limits](README.md#limits-stated-plainly).

---
Built by Brilliant Nodes on GenLayer.
