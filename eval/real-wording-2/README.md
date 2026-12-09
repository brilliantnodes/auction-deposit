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
   They are committed unchanged before any reading.
3. Run the set once on v2.1, score it against both readings by the first set's
   rules (`tools/real_wording/compare.py`), and publish the result, misses
   included.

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
