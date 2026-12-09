# Real court wording, second set: orders that print the land-registry code

The first set (`eval/real-wording/`) showed that the validators read ten real
Greek decisions correctly, but it could not show a real decision moving money.
None of those published orders prints the property's land-registry code
(ΚΑΕΚ), and v2.1 moves money on a decision only when the order names this
property (its ΚΑΕΚ) and this auction (its code or its date).

This set asks the next question. If the court's order did print the ΚΑΕΚ, as
a deployment would need the platform or notary to attach it, would the
validators read the real wording correctly, and would the right money move?

It was frozen (`FROZEN.json`) before any contract read any of it.

## What changed, and what did not

The texts start from the first set's frozen working copies
(`eval/real-wording/anon/`). In seven of them the court's order gets a
fictional ΚΑΕΚ where it names the property, and in some an e-auction code or
the auction date where it names the auction. The additions use the forms
real orders use («με ΚΑΕΚ …», «με μοναδικό κωδικό …», «ορισθέντος για την …»).
The reasons are not touched, and three decisions stay exactly as they were.
`tools/real_wording/make_set2.py` makes the copies; each edit must stand
exactly once inside the order, or the script stops. `edits.json` lists every
edit with its reason.

| id | added to the order | expected effect |
|---|---|---|
| d01 | the ΚΑΕΚ (the order already prints the auction code) | annuls: every deposit back |
| d02 | the auction's date (the order already prints the ΚΑΕΚ) | nothing moves: the suspension depends on a guarantee |
| d03 | the ΚΑΕΚ (the order already prints the auction code and date) | annuls: every deposit back |
| d04 | the ΚΑΕΚ and an e-auction code next to the auction date | nothing moves: the suspension depends on two payments |
| d05 | the ΚΑΕΚ (the order already prints the auction date) | nothing moves: the objection is accepted only in part |
| d06 | the ΚΑΕΚ and an e-auction code next to the auction date | suspends: every deposit back |
| d07 | the ΚΑΕΚ (the order already prints the auction date) | suspends: every deposit back |
| d08 | nothing (control: no auction) | nothing moves |
| d09 | nothing (the order speaks only of the payment order; naming the property would contradict the reasons) | nothing moves |
| d10 | nothing (control: rejected, no auction) | nothing moves |

So four decisions should move money (two annulments, two suspensions) and six
should not, each for a different reason.

`expected.json` holds the builder's reading of each copy, in the fields the
contract's ruling form asks for, the terms of the run (this property and this
auction), and the effect. A test (`tests/v2/test_v2_real_wording.py`) runs
v2.1's own code, with no model, on these readings and checks that each gives
its expected effect.

The pages the validators open are in `docs/rulings/real2/`. Their one-line
label says that they are edited test copies.

## Protocol

1. Make the edited copies, their pages and the builder's readings, and freeze
   them (`FROZEN.json`).
2. An independent labeller reads `texts/` only and writes its own readings.
   They are committed unchanged before any reading (done: `labels-3.json`,
   with `FROZEN-2.json`).
3. Run the set once on v2.1, score it against both readings by the first set's
   rules (`tools/real_wording/compare.py`), and publish the result, misses
   included (done, below).

## Result of the one run (run r2, Wed 9 Dec 2026, 16:01 to 16:04 Dubai)

Each decision was read once on GenLayer Studio with the ruling probe, which is
v2.1's own reading code (`tools/real_wording/run_real.py --set2`; record
[`examples/probes/real-wording-2-r2.json`](../../examples/probes/real-wording-2-r2.json);
scores [`result-r2.json`](result-r2.json), by the rules fixed before the run
in `tools/real_wording/compare2.py`). All 10 transactions were accepted; in 9
of them every active validator agreed, in one (d09) one of four disagreed.

**10 of 10 money effects as frozen:** for the two annulments (d01, d03) and
the two suspensions (d06, d07), v2.1's own code gave the effect 'every deposit
back'; for the two conditional suspensions (d02, d04), the partial acceptance
(d05) and the three orders without the code (d08, d09, d10) it gave 'nothing
moves'. (Read with the ruling probe, v2.1's reading and effect code on its
own: no deposits were held in this run. Deposits moving on a ruling are shown
in the live runs v2d and v2e, on decisions we wrote.)

| compared with | fields equal | decisions exactly equal |
|---|---|---|
| the builder's readings (`expected.json`) | 68 of 70 | 8 of 10 |
| the independent labeller's (`labels-3.json`) | 69 of 70 | 9 of 10 |
| at least one of the two | 69 of 70 | 9 of 10 |

On what the court did (outcome, type, condition, share) the validators matched
the labeller on 40 of 40 fields. On the codes and dates the orders print, they
matched 17 of 18; the other 12 identifier fields are blank in every reading.

Where the contract differs:
- **d01, the auction date (a miss against both readers, as in the first
  set).** The order prints the date only inside the number of the auction
  report ("…/21-2-2024 έκθεση"). Both readers took it; v2.1 stored no date. The
  order's own auction code identified the auction, so the effect was the
  annulment, as frozen.
- **d10, the type.** v2.1 read "other", as the labeller did; the builder had
  "suspension". No effect on money (the application is rejected).

The two readers agree on 69 of 70 fields (`agreement.json`).

## Limits

- These are edited copies: the orders were changed by the team that wrote the
  contract, to print what a deployment needs. Only the reasons and the rest of
  each order are real court wording.
- The builder's readings and the labeller's are both from AI models of the
  same family as the one that wrote the contract's instructions. No Greek
  lawyer has checked them.
- Ten decisions, read once each.

The source decisions and their use are described in
`eval/real-wording/README.md`. This is a software test. Nothing here is legal
advice or a statement about any real case.
