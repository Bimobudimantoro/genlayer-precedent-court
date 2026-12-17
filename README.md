# Precedent Court

**A court that remembers. Stare decisis for the agentic economy.**

Every AI adjudication system has a hidden flaw: a judge with no memory can rule on the same dispute twice and answer both ways. Agents cannot price risk, escrow cannot be trusted, and every verdict is a coin flip dressed as consensus.

Human law solved this centuries ago with **precedent**. Today's ruling binds tomorrow's court, unless the new case is honestly distinguished. Precedent Court is that missing layer for GenLayer: an Intelligent Contract whose rulings accumulate into an on-chain precedent ledger that every future ruling must confront.

![Precedent Court architecture](architecture.svg)

Live app: https://bimobudimantoro.github.io/genlayer-precedent-court/

Current version: **v2** (18 December 2026), exact repeats never fall out of memory. Full history in [CHANGELOG.md](CHANGELOG.md).

## The two rules of the court

| Rule | What validators must do |
| --- | --- |
| **Survive your own refutation** | Before upholding any claim, validators must find the strongest counterargument inside the evidence and record it on-chain. A claim that cannot survive adversarial reading is not upheld. |
| **Answer to precedent** | Validators read the precedent ledger, find the closest prior ruling, and declare how the new verdict relates to it. Silent inconsistency is impossible: deviation must be named and justified. |

## Precedent relations

| Relation | Meaning |
| --- | --- |
| `FOLLOW` | A prior ruling controls this case. Same outcome. |
| `DISTINGUISH` | Prior rulings exist, but the facts here differ in a way that matters. The difference must be named. |
| `OVERRULE` | A prior ruling was wrong and is replaced, with reasons recorded. |
| `NO_PRECEDENT` | No prior ruling is close enough to bind. This ruling founds new law. |

Verdicts are `UPHELD`, `REJECTED`, or `UNDECIDED`, each stored with its counterargument and reason.

```mermaid
flowchart TD
    A[file_case<br/>claim + criteria + evidence URL] --> B[rule]
    B --> C[Validators fetch evidence<br/>gl.nondet.web.render]
    B --> D[Validators read<br/>precedent ledger]
    C --> E[Strongest counterargument<br/>against the claim]
    D --> F{Closest prior ruling?}
    E --> G[Verdict: UPHELD / REJECTED / UNDECIDED]
    F -->|controls| H[FOLLOW]
    F -->|facts differ| I[DISTINGUISH]
    F -->|was wrong| J[OVERRULE]
    F -->|none close| K[NO_PRECEDENT]
    G --> L[Ruling joins the ledger<br/>binds future cases]
    H --> L
    I --> L
    J --> L
    K --> L
```

## Methods

```text
file_case(claim, criteria, evidence_url)   open a case, rules fixed first
rule(case_id)                              adversarial, precedent-bound ruling
get_case(case_id)                          verdict, relation, counterargument, reason, exact_repeat_of
exact_repeats(case_id)                     earlier ruled cases identical to this filing
precedent_ledger()                         the accumulated law of this court
total_cases()                              number of cases filed
```

## Exact repeats never fall out of memory (v2)

The precedent ledger is a bounded tail of the most recent rulings (3,500 characters), so an old entry can scroll off it while the case itself remains stored and readable by id. A steward review of v1 pointed out the consequence: an identical repeat filing could be finalized as `NO_PRECEDENT` without considering the earlier ruling.

v2 closes that hole. Before ruling, the contract scans every stored case for an exact repeat, identical claim, criteria, and evidence URL, already ruled, and loads those earlier rulings into the adjudication input as binding precedent, regardless of the ledger tail. When an exact repeat exists, `NO_PRECEDENT` is forbidden in the prompt and the equivalence principle, and a deterministic guard corrects it to `FOLLOW` or `OVERRULE` if validator output tries it anyway, recording the correction in the stored reason.

Live test on the v2 contract (`0x22B14A028099345223EF4c28a92bD72eE494D348`, GenLayer Studio): case 0 founded the ledger, twelve intervening rulings pushed its entry out of the 3,500-character tail (verified by marker absence in `precedent_ledger()` while `get_case(0)` still returned the ruling), then case 13 refiled case 0 identically. `exact_repeats(13)` returned case 0 before ruling, and case 13 ruled `UPHELD` with relation `FOLLOW`, reason "Following Case 0: ...", and `exact_repeat_of` recorded as `0`. Full evidence, transactions, and the honest rerun notes are in [CHANGELOG.md](CHANGELOG.md).

## Why this is new

GenLayer gives contracts judgment. Precedent Court gives judgment **continuity**:

- **Predictability.** Agents and escrows can read the ledger and forecast how a dispute will be ruled before filing it, the way lawyers read case law.
- **Consistency pressure.** A validator set that wants to flip an outcome must publicly distinguish or overrule, which is exactly the friction that makes law stable.
- **Adversarial honesty.** Recording the strongest counterargument on-chain makes weak evidence visible instead of letting it hide behind a confident verdict.
- **Evolving law.** OVERRULE lets the court correct itself transparently when better evidence or criteria arrive, instead of freezing its first mistake forever.

## Honest scope

- The ledger keeps the most recent rulings within a 3,500-character tail; every case remains individually readable by id, and exact repeats are reloaded from stored cases before ruling, so eviction from the tail never erases binding precedent for an identical filing. Near-duplicate filings that are not identical still rely on the ledger tail and validator judgment.
- Evidence must be a public HTTPS page validators can render.
- This contract records verdicts and precedent. Wiring a verdict to escrow release or reputation is the natural next step, and the ledger is the interface those systems would read.
