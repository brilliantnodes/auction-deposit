# Milestone: AuctionDeposit v2, the ruling moves the deposit

**We continue building on GenLayer.** At a Greek property auction, a bidder's deposit can hang on a judge's order written in Greek legal language: is the auction suspended, only if the debtor posts a guarantee, only for half the flat, for this flat at all? And only about 1 in 7 Greek auctions ends in a sale (14%, Q1 2026).

**What v2 does, in plain words.** AuctionDeposit now reads the official auction record in Greek, and it reads the judge's order too. Several independent AI validators must agree on what the order does and which property it covers; plain code checks the property's land-registry number exactly and decides who is paid. After the winner pays, its deposit waits through the period in which the sale can still be challenged, before it reaches the creditor; if the court annuls the sale, everyone is refunded.

Fictional court, platform, parties and properties; test GEN only; simplified procedure; not legal advice. A Greek lawyer has not yet reviewed the procedure claims.

## What changed since the accepted v1.1

| | v1.1 (accepted 23 Nov 2026) | v2 |
|---|---|---|
| A Greek record | reads as unclear; everyone waits for the refund deadline | read: accents and the final sigma are folded in code |
| A court order about the property | not read | read by the validators into a fixed form; code checks the land-registry code (KAEK) and derives the effect |
| A court suspends the auction | money moves only when the platform's status word changes | a confirmed, unconditional suspension for this property refunds everyone, even while the platform lags; conditional, half-share, other-property or rejected orders move nothing |
| The sale is annulled after payment | too late: the deposit was already the creditor's | the deposit is held through the objection period; a confirmed annulment refunds the winner too |
| When record, rulings and deadlines disagree | not defined | a written precedence order, one test per rule |
| Contract | `contracts/auction_deposit.py` | new file `contracts/auction_deposit_v2.py`; the v1.1 file is unchanged byte for byte; with its new options left at their defaults, v2 behaves exactly as v1.1 |

- Plain-words page with a before/after table: https://brilliantnodes.github.io/auction-deposit/v2/
- Line-by-line code diff (v1.1 to v2): https://brilliantnodes.github.io/auction-deposit/v2/diff.html
- All changes on GitHub: https://github.com/brilliantnodes/auction-deposit/compare/717ab88...main
- Try it yourself, now with v2 stories: https://brilliantnodes.github.io/auction-deposit/app/ (choose "v2 (new)"; v2 visitor contract [`0xDA9A315AAb9e4C39629f378624d42Ae68a6C2835`](https://explorer-studio.genlayer.com/address/0xDA9A315AAb9e4C39629f378624d42Ae68a6C2835)). Two headless click-throughs on Studio settled as designed: "annulled" (record read twice, deposit held, decision read twice, everyone refunded; [`examples/try/e2e-v2-annulled/`](examples/try/e2e-v2-annulled/)) and "suspension" (decision read twice, everyone refunded; [`examples/try/e2e-v2-suspension/`](examples/try/e2e-v2-suspension/)).
- Full description, the legal grounding and the limits: [README, What changed in v2](README.md#what-changed-in-v2) and [Limits](README.md#limits-stated-plainly)

## Why it needs AI: the day-1 gate

We wrote 26 fictional Greek court decisions about one flat ([`docs/rulings/`](docs/rulings/), watermarked FICTIONAL) and fixed in advance what each one does to the deposit. The gate, set before the run: at least 90% of the validators' agreed readings must be exactly the expected reading on every field.

| Method | Money effect right |
|---|---|
| Word list, no AI | 11 of 26 |
| Verb table, no AI (the planned fallback) | 15 of 26 |
| GenLayer validators on Studio | **104 of 104 readings exactly right** (26 decisions, four rounds) |

The rules miss the cases that matter: the same "suspends" with and without a guarantee condition, an order for a 50% share only, a rejected application that still contains the word "suspension", an order for another property whose code appears in the reasons. Records: [`examples/probes/ruling-probe-g1.json`](examples/probes/ruling-probe-g1.json), [`ruling-probe-g2.json`](examples/probes/ruling-probe-g2.json) (g2 on the final contract); comparison: [`examples/rulings/baseline.json`](examples/rulings/baseline.json); every probe transaction in [PROGRESS.md](PROGRESS.md).

## Live on GenLayer Studio: run v2b, 7 of 7 cases as planned

Seven fictional auctions, each in its own v2 contract (Sun 6 Dec 23:02 to Mon 7 Dec 01:23 Dubai). Every party withdrew; every contract ends with balance, locked and credited amounts at zero. The transaction that decided each case:

| Case | Contract | Deciding transaction (Dubai) | Outcome |
|---|---|---|---|
| Paid; the objection period passes | [`0x69A66e94…`](https://explorer-studio.genlayer.com/address/0x69A66e9421D119a44b93DA425b95fdb5c252ddeb) | [`0x2b9e4eae…`](https://explorer-studio.genlayer.com/tx/0x2b9e4eaed3aee985150782517c5db9ffc1da0fcc60e2aeafccec43f65456aa10) settle, 00:30 | deposit to the creditor after the hold |
| Paid; objection filed; the court annuls | [`0xBef1b420…`](https://explorer-studio.genlayer.com/address/0xBef1b4209E94778ca13a804a5b5445fb65489e58) | [`0xc3a860be…`](https://explorer-studio.genlayer.com/tx/0xc3a860be52c1a8900d1773ada5ded00df00591ad4b5dc66b8dfd57954d4cbef3) ruling, 23:51 | everyone refunded, the winner too |
| Paid; objection filed; the court rejects it | [`0xf06eA6e8…`](https://explorer-studio.genlayer.com/address/0xf06eA6e84122A3AA9505bdf43b1df0D42a379882) | [`0x6b59ceaf…`](https://explorer-studio.genlayer.com/tx/0x6b59ceaf87530870c45593cf7149cae835156204dcdfda81497a38a2bd96be8d) settle, 00:30 | deposit to the creditor at the end of the period |
| Suspension only if a guarantee is posted; then the record suspends | [`0x6767d4F4…`](https://explorer-studio.genlayer.com/address/0x6767d4F443805cF8207b915B2dCda137e9a3d0AC) | [`0x11cc0eff…`](https://explorer-studio.genlayer.com/tx/0x11cc0eff245d0b08aee5c3687817e60d656adc3f47f9cc6a97c9771b408fd966) record, 23:40 | the order moved nothing; the record refunded everyone |
| The court suspends; the platform still says scheduled | [`0x258409c0…`](https://explorer-studio.genlayer.com/address/0x258409c09C60980188F3402875E2a824c9c797Fe) | [`0x6264ef20…`](https://explorer-studio.genlayer.com/tx/0x6264ef207eb05e6a9e8ef2aef8c257c3f216e957499420f0edf7546145e0d47b) ruling, 23:31 | everyone refunded |
| An annulment, but for another property | [`0xcC98772d…`](https://explorer-studio.genlayer.com/address/0xcC98772d542891F88A0B80c0cD9b19562999a757) | [`0x62c4ecf3…`](https://explorer-studio.genlayer.com/tx/0x62c4ecf3b96171253ef8580358e269a893dc505580625de6695b85217c41fea1) settle, 01:23 | code refused the order; long stop, deposit to the creditor |
| English record, hold 0 (exactly v1.1) | [`0x394327Ad…`](https://explorer-studio.genlayer.com/address/0x394327Ad2240402F9be879cD3296b08d82e68eFa) | [`0xafa2dec5…`](https://explorer-studio.genlayer.com/tx/0xafa2dec55642fd1ca4d1108f0051bdd3f113cf8dad7d8204457e73fbc1e150df) record, 23:38 | deposit to the creditor at once, as v1.1 |

Every transaction of the run, with Dubai times: [PROGRESS.md](PROGRESS.md); record: [`examples/live-studio-v2-v2b.json`](examples/live-studio-v2-v2b.json).

## Tests

- **v1.1 suite, unchanged, against v2:** 259 passed (`AD_CONTRACT=contracts/auction_deposit_v2.py pytest tests/direct`).
- **v2 suite:** 333 passed ([`tests/v2/`](tests/v2/)): Greek folding, ruling checks and effects, adversarial decisions, the hold to the second, the precedence order, equivalence with v1.1's recorded output, the live plan rehearsed.
- **Both suites on GenVM v0.6** (Testnet Bradbury, packed build): 592 passed (`tools/test_v6.sh <venv> --v2`).
- **Mutation check:** 298 of 298 deliberate breaks caught (159 of v1.1's applied to v2, 139 new; five equivalents listed with reasons): [`examples/mutation-v2.log`](examples/mutation-v2.log).

## Limits

Simplified procedure, not a statement of Greek law, and not yet reviewed by a Greek lawyer. Appeals are not modelled. Real rulings would need the notary or platform to attach them to the auction record (in the demo the ruling host is the record's own site). A ruling whose operative part prints no land-registry code moves nothing. The Greek phrase lists are written for the demo. Full list: [README, Limits](README.md#limits-stated-plainly).

---
Built by Brilliant Nodes on GenLayer.
