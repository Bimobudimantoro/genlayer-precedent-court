# Changelog

Version history of Precedent Court. Each version lists what changed, the
deployed contract, and the live test evidence behind it. Nothing is
claimed here that was not read back from contract state.

## v2, 18 December 2026, exact repeats never fall out of memory

Contract code `v0.5.0` in `precedent_court.py`.

### Why

A Builder steward review found a real flaw in v1. The precedent ledger
is a bounded tail of the most recent rulings (3,500 characters), so
intervening rulings can push an earlier entry out of the tail. The
earlier case remains stored and readable by id, but `rule()` only fed
the ledger into adjudication, so an identical repeat filing could be
finalized as `NO_PRECEDENT` without considering the earlier ruling.

### What changed

- Before ruling, `rule()` scans every stored case for an exact repeat:
  identical claim, identical criteria, and identical evidence URL,
  already `RULED`. Matching earlier rulings are loaded into the
  adjudication input as binding exact-repeat precedent, outside and
  regardless of the ledger tail. The 10 most recent matches are loaded
  in full; all matching case ids are recorded.
- When an exact repeat exists, `NO_PRECEDENT` is forbidden in the
  adjudication prompt and in the equivalence principle. The court must
  `FOLLOW` the earlier ruling, or name why it `DISTINGUISH`es or
  `OVERRULE`s it, and the reason must mention the earlier case id.
- A deterministic guard enforces this even if validator output answers
  `NO_PRECEDENT` anyway: same verdict as the most recent exact repeat
  is recorded as `FOLLOW`, a different verdict on an identical filing
  as `OVERRULE`, and the correction is written into the stored reason,
  never hidden.
- New view `exact_repeats(case_id)` returns earlier ruled cases
  identical to a filing, read from stored cases, so anyone can verify
  the loading mechanism even after ledger eviction.
- `get_case(case_id)` now also returns `exact_repeat_of`, the ids of
  exact-repeat cases the ruling answered to.
- Everything else is unchanged: adversarial counterargument, the four
  precedent relations, verdicts, and the 3,500-character ledger tail.

### Deployment

- Network: GenLayer Studio (studionet, chain 61999)
- Contract: `0x22B14A028099345223EF4c28a92bD72eE494D348`
- Deploy tx: `0x7b94228a1f2e993e6fcf9db8e6e0f5c632e5513ad946514c82a3f48f66141cf7`
- Explorer: https://explorer-studio.genlayer.com/address/0x22B14A028099345223EF4c28a92bD72eE494D348

### Live test, the steward scenario end to end

State was read back with `get_case`, `exact_repeats`, and
`precedent_ledger` after every transaction.

1. Case 0, the original filing, with a unique marker at the start of
   its claim so its ledger entry could be tracked. Ruled `UPHELD`,
   relation `NO_PRECEDENT`, founding the ledger.
   Rule tx `0xa862d0181d39ea2ce26bd4e3802c0a90620aa85e95ddf80a27f75ca1a5328b9c`.
2. Cases 1 to 12, twelve intervening rulings on different claims.
   After case 12 the ledger reached its 3,500-character bound and the
   case 0 marker was no longer present in `precedent_ledger()`: the
   original entry had been evicted from the tail, exactly the steward
   scenario. `get_case(0)` still returned the full ruled case.
   Honest note: the first `rule` transactions for cases 1, 8, and 9
   decided without applying state (cases stayed `OPEN` on readback),
   so those three were re-run and then applied `RULED`, all `UPHELD`
   with relation `DISTINGUISH`.
3. Case 13, an exact repeat of case 0: identical claim, criteria, and
   evidence URL, filed while the case 0 entry was absent from the
   ledger. Before ruling, `exact_repeats(13)` returned case 0 with its
   `UPHELD` verdict, proving the earlier ruling is loaded from stored
   cases after eviction.
4. Case 13 ruled `UPHELD`, relation `FOLLOW`, not `NO_PRECEDENT`.
   Stored reason: "Following Case 0: the page lists FOLLOW,
   DISTINGUISH, OVERRULE and NO_PRECEDENT and shows rulings joining
   the ledger that binds future cases, so the criteria are met."
   Stored `exact_repeat_of` is `0`, and the ledger entry ends with
   `[exact repeat of case 0]`. The validators followed the loaded
   precedent themselves; the deterministic guard was not needed.
   File tx `0xc665230c04f554001c2f64bd992f4b5b6f0fe7fc0fe175c3433a68ec5e0d58d6`,
   rule tx `0xdd500aae2bc20e90171e13f82a43ad028d549c337a4600d513f68c02e9512d9b`.

## v1, 13 December 2026, first submission

Contract code `v0.4.0` in `precedent_court.py`, submitted to the
GenLayer Builder Portal (Projects) on 13 December 2026.

### What it introduced

- Stare decisis for the agentic economy: every ruling enters an
  on-chain precedent ledger, and every future ruling must declare
  `FOLLOW`, `DISTINGUISH`, `OVERRULE`, or `NO_PRECEDENT`.
- Adversarial honesty: validators must record the strongest
  counterargument found in the evidence before upholding any claim.
- Verdicts `UPHELD`, `REJECTED`, or `UNDECIDED`, stored with
  counterargument and reason, readable through `get_case(case_id)`
  and `precedent_ledger()`.
- Live app: https://bimobudimantoro.github.io/genlayer-precedent-court/

### Deployment

- Network: GenLayer Studio Next (chain 61997)
- Contract: `0x6c27b6598044993b98C8f8Cd80f5BE6Fd8F6eBdF`
- Deploy tx: `0x0afc1f76c00a203b701d40b44353b0db7ffa82971f76fba956d41b0c802bafd9`
- Explorer: https://explorer-studio-next.genlayer.com/address/0x6c27b6598044993b98C8f8Cd80f5BE6Fd8F6eBdF

### Live test

- Case 0 founded the ledger: ruled `UPHELD`, relation `NO_PRECEDENT`.
- Case 1, a closely related claim on the same evidence, had to answer
  to case 0. Its first rule transaction returned `UPHELD` but state
  readback showed the case still `OPEN`, so it was re-run; the re-run
  applied `RULED`, `UPHELD`, relation `DISTINGUISH`.
  Re-run tx `0xcf6627ea2295fac40786fd7f3be71de9d5e7296a0d017397c619526089c4f85e`.

### Known limitation found in review

The ledger keeps only the most recent rulings within 3,500
characters. An exact repeat filed after its earlier entry scrolled
off the tail could be ruled `NO_PRECEDENT` without considering the
earlier ruling, even though that ruling remained readable by id.
Fixed in v2 above.
