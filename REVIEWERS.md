# AuctionDeposit: start here (for reviewers, 5 minutes)

**What it is, in plain words:** an escrow for bid deposits at a distressed-property auction. Every bidder's deposit waits in one contract and moves only on what GenLayer validators read on the auction's official record page: the status, the winning bidder and the balance. Losers are refunded; the winner's deposit goes to the creditor as part of the price once the balance shows paid, or as the penalty if the winner defaults; a cancelled, suspended or bid-less auction refunds everyone. Market: 67,443 auction notices for about 30,000 properties in Greece in 2025, but only 9,876 transfers (Landea data via [PowerGame.gr](https://www.powergame.gr/akinita/1301571/meiothikan-kata-21-oi-agores-akiniton-apo-pleistiriasmous-gia-poious-logous/)); about 1 in 7 auctions succeeds now (14%, Q1 2026, IOBE and Cepal; 1 in 5 is the IMF's four-year average), and nearly 300,000 auction listings are waiting, repeats included ([euro2day](https://www.euro2day.gr/en2/article/2358318/nearly-300000-properties-in-line-for-auction)).

## v2 (milestone, December 2026): the ruling moves the deposit

- **What changed:** Greek records read (accents and final sigma folded in code); a new call `read_ruling()` where validators agree a structured reading of a court decision and code checks the land-registry code (KAEK) exactly; the winner's deposit held through the objection period (registration of the award summary, then 60 days in law, minutes in the demo), extended while an objection is pending, with a long stop. Before/after table and code diff: https://brilliantnodes.github.io/auction-deposit/v2/ and [diff](https://brilliantnodes.github.io/auction-deposit/v2/diff.html); README, [What changed in v2](README.md#what-changed-in-v2).
- **v1.1 is untouched and hold 0 is v1.1:** `contracts/auction_deposit.py` is byte for byte the accepted file; the 259 v1.1 tests pass unchanged against `contracts/auction_deposit_v2.py`, and `tests/v2/test_v2_equivalence.py` matches v1.1's golden output step by step.
- **Why AI is needed:** on 26 fictional Greek decisions a word list gets 11 money effects right and a verb table 15; Studio's validators returned the exactly expected structured reading in 104 of 104 readings (gate: 90%) (README, [the day-1 gate](README.md#why-it-needs-ai-the-day-1-gate-and-a-word-list-comparison)).
- **Live:** run v2b on Studio, seven cases in seven contracts, 7 of 7 as planned, all balances zero at the end; tx hashes in [PROGRESS.md](PROGRESS.md).
- **Tests:** 333 v2 tests in `tests/v2` plus the 259 v1.1 tests unchanged against v2; `tools/mutate_v2.py`: 298 of 298 mutants caught (159 from v1.1 applied to v2, 139 new), five more listed as equivalent with the reasons. The same 592 tests (v1.1 + v2) also pass on GenVM v0.6 against the packed Bradbury build (`tools/test_v6.sh <venv> --v2`).
- **Where to look in the code:** `_fold` and the Greek tables (top); `_interpret_ruling`, `_check_ruling`, `_same_ruling`, `_ruling_effect` (the ruling); `_hold`, `_hold_end`, `_confirm_held`, `_confirm_ruling`, `_apply_ruling` (the money); the precedence order is written at the top of the file.
- **Try v2 yourself:** the "Try it yourself" page offers v2 stories (Greek record, a court decision, the hold) next to v1.1, on the v2 visitor contract `0xDA9A…2835`. Summary for the milestone: [MILESTONE.md](MILESTONE.md).
- **Not yet done:** a Greek lawyer has not reviewed the procedure claims; appeals are not modelled.

## 1. How consensus binds the money (v1.1, unchanged in v2)

- **The model copies; code decides.** Each validator fetches the record page itself; its model only copies the status, winner and balance lines, each with its label. Plain Python checks every copy against the validator's own copy of the page (a value must be printed after its own label: `_anchor`, called from `_interpret`; v1.1's `_unlabel` only strips a copied label before that check), maps status and balance through closed phrase tables (anything else is `UNCLEAR` and moves nothing) and never asks the model who should be paid. Phrase tables and labels: `get_rules()`.
- **Exact agreement on everything that moves money.** A majority of validators must accept the leader's result, and a validator accepts the leader's result only if the kind, status, winning bidder code and balance equal its own (`_same_outcome` in [`contracts/auction_deposit.py`](contracts/auction_deposit.py)). There is no tolerance, so two accepted readings can never pay differently. Any two `NO_READING` results agree (validators need not agree on why); a `NO_READING` binds nothing, and anyone may read again.
- **Nothing moves on one look.** A state counts only when seen twice, in readings sent at least `confirm_seconds` apart, after deposits close and before the deadline that applies. A planted line cannot move money, and neither can a page shown for a moment, unless two readings sent `confirm_seconds` apart both catch it (readings are timed by when they are sent; see Limits).
- **Every amount is integer code.** Each deposit is either refunded, paid to the creditor or still held; `totals()` reconciles the balance as `locked + credited`.
- **No stuck money.** `settle()` applies the deadlines without a model: no confirmed payment within the winner's payment window forfeits its deposit; no confirmed outcome by `refund_by` refunds everyone.
- **Payouts are credits.** Each address calls `withdraw()` for its own money.

## 2. Check it in five steps

1. **Try it yourself:** https://brilliantnodes.github.io/auction-deposit/app/ (free temporary Studio accounts for a creditor and two bidders; a paid, defaulted or cancelled outcome; about 20 to 35 minutes). It runs on the v1.1 visitor contract: [explorer](https://explorer-studio.genlayer.com/address/0x01bdF97620fFdAe7391df6f98ba8889604d852F0) or [import it into GenLayer Studio](https://studio.genlayer.com/?import-contract=0x01bdF97620fFdAe7391df6f98ba8889604d852F0).
2. Call `get_rules()` on that contract to see the frozen record host, the minimum confirmation time, the phrase tables and the agreement rule. (Its text lists "reason" among the compared fields; the code, `_same_outcome`, compares kind, status, winner and balance, and treats any two no-readings as equal. The on-chain text cannot change without a new deployment.)
3. Open the replay of the live runs: https://brilliantnodes.github.io/auction-deposit/ (ten fictional auctions, three bidders each; every case ended as planned).
4. Testnet Bradbury run b1: [contract](https://scan.bradbury.genlayer.com/address/0x719bF130757Ba445DcB33C33AE8EF154004831b4), 78 transactions, all finalized; the independent check [`examples/live-bradbury-b1-check.json`](examples/live-bradbury-b1-check.json) re-reads every transaction from the chain, and the contract's balance, locked and credited amounts are all zero at the end. Two readings in that run reached no agreement (one no majority, one majority disagree): nothing moved on them, and the spare readings in the plan settled both cases as expected.
5. GenLayer Studio run s1: [contract](https://explorer-studio.genlayer.com/address/0x3601d146F5AcdAf022Db51E7DB121E2c9ce890B1), the same ten cases, all as planned ([`examples/live-studio-s1.json`](examples/live-studio-s1.json)). Both runs used contract v1. In s1, five readings were refused as not anchored (the v1 prompt asked for the whole line and some models included the label; this is what v1.1 fixes). Because of that, the "Awaiting payment" state of cases 1 and 2 was read only once, and both settled directly when "Paid in full" or "Buyer in default" was seen twice, with the correct amounts; b1 shows the full path (winner confirmed on "Awaiting payment", then paid or defaulted).

## 3. Tests

- 259 tests pass on GenVM v0.2 (Studio) and the same 259 on GenVM v0.6 (Bradbury, packed build), 28 skipped on each (drops of a third or fourth reading in two-reading cases). Commands: README, [Tests](README.md#tests).
- `tools/mutate.py` breaks the contract on purpose 150 ways; the tests catch all 150.
- The ten cases include a record page with a planted line naming another winner, and a link that shows another auction's result.

## 4. Links

- Source: [`contracts/auction_deposit.py`](contracts/auction_deposit.py)
- Demo video file: [`docs/auctiondeposit-demo-v3.mp4`](docs/auctiondeposit-demo-v3.mp4) (91 s; the earlier cut `docs/auctiondeposit-demo.mp4` is kept)
- Limits, stated plainly: README, [Limits](README.md#limits-stated-plainly)

*Fictional platform, creditor, court, properties and bidders; test GEN only. Not legal advice. Built by Brilliant Nodes on GenLayer.*
