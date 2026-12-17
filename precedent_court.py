# v0.5.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }

import json
from dataclasses import dataclass

import genlayer as gl
from genlayer.types import *


@gl.storage.allow
@dataclass
class Case:
    filer: str
    claim: str
    criteria: str
    evidence_url: str
    status: str
    verdict: str
    precedent_relation: str
    counterargument: str
    reason: str
    exact_repeat_of: str


class PrecedentCourt(gl.contract.Contract):
    """
    A court that remembers: stare decisis for the agentic economy.

    Every adjudication system GenLayer enables has a hidden flaw. A judge
    with no memory rules on the same dispute twice and can answer both
    ways. Agents cannot price risk, escrow cannot be trusted, and every
    verdict is a coin flip dressed as consensus. Human law solved this
    centuries ago with precedent: today's ruling binds tomorrow's court
    unless the new case is honestly distinguished.

    PrecedentCourt is that missing layer. Each ruling is written into an
    on-chain precedent ledger. Before ruling on a new case, validators
    must read the ledger, find the closest prior ruling, and declare how
    the new verdict relates to it:

    - FOLLOW: the precedent controls this case, same outcome.
    - DISTINGUISH: the facts differ in a way that matters, different
      outcome is justified, and the difference must be named.
    - OVERRULE: the precedent was wrong and is replaced, with reasons.
    - NO_PRECEDENT: no prior ruling is close enough to bind.

    Validators must also argue against themselves. Every ruling records
    the strongest counterargument found in the evidence, so a verdict
    only stands after surviving its own best refutation. A claim that
    cannot survive adversarial reading is not upheld.

    Exact repeats never fall out of memory. The precedent ledger is a
    bounded tail of the most recent rulings, so an old entry can scroll
    off it while the case itself remains stored and readable by id.
    Before ruling, the contract therefore also scans every stored case
    for an exact repeat filing: identical claim, identical criteria, and
    identical evidence URL, already RULED. Any such earlier ruling is
    loaded into the adjudication input as binding exact-repeat
    precedent, even after its ledger entry has been evicted from the
    tail. When an exact repeat exists, NO_PRECEDENT is not an available
    relation: the court must FOLLOW the earlier ruling, or name why it
    DISTINGUISHES or OVERRULES it. A deterministic guard enforces this
    even if validator output tries to answer NO_PRECEDENT anyway.

    Flow:
    1. file_case(claim, criteria, evidence_url) opens a case. The claim
       and the judging criteria are fixed before any ruling.
    2. rule(case_id) loads exact-repeat rulings from stored cases,
       fetches the evidence, reads the precedent ledger, attacks the
       claim with its strongest counterargument, checks consistency
       with prior rulings, and stores verdict (UPHELD, REJECTED, or
       UNDECIDED), precedent relation, counterargument, reason, and the
       ids of any exact-repeat cases it answered to. The ruling joins
       the ledger.
    3. get_case(case_id), exact_repeats(case_id), and
       precedent_ledger() expose the shared law that future cases,
       escrows, and agents can rely on.
    """

    cases: gl.storage.TreeMap[u256, Case]
    count: u256
    ledger: str

    def __init__(self):
        self.count = u256(0)
        self.ledger = "No precedent yet. The first ruling will found the ledger."

    def _exact_repeat_ids(self, case_id: u256, claim: str, criteria: str, evidence_url: str):
        """Ids of earlier RULED cases with identical claim, criteria, URL.

        Scans stored cases directly, so a ruling counts here even after
        its entry has been evicted from the bounded ledger tail.
        """
        found = []
        total = int(self.count)
        for i in range(total):
            if u256(i) == case_id:
                continue
            prior = self.cases[u256(i)]
            if (
                prior.status == "RULED"
                and prior.claim == claim
                and prior.criteria == criteria
                and prior.evidence_url == evidence_url
            ):
                found.append(i)
        return found

    @gl.public.write
    def file_case(self, claim: str, criteria: str, evidence_url: str) -> u256:
        if not evidence_url.startswith("https://"):
            raise Exception("evidence_url must start with https://")
        case_id = self.count
        self.cases[case_id] = Case(
            str(gl.message.sender_address),
            claim[:300],
            criteria[:1000],
            evidence_url,
            "OPEN",
            "",
            "",
            "",
            "",
            "",
        )
        self.count = case_id + u256(1)
        return case_id

    @gl.public.write
    def rule(self, case_id: u256) -> str:
        case = self.cases[case_id]
        if case.status != "OPEN":
            raise Exception("case is not open")
        claim = case.claim
        criteria = case.criteria
        evidence_url = case.evidence_url
        ledger = self.ledger

        # Exact-repeat precedent, loaded from stored cases. This is the
        # steward fix: the ledger tail is bounded at 3,500 characters,
        # so an identical earlier filing can be evicted from the ledger
        # while remaining stored and readable by id. Loading it here,
        # outside the ledger, means the repeat can never be finalized
        # as NO_PRECEDENT without considering the earlier ruling.
        repeat_ids = self._exact_repeat_ids(case_id, claim, criteria, evidence_url)
        # Most recent rulings first, bounded so the prompt stays finite;
        # the full id list is still recorded on the case.
        loaded_ids = repeat_ids[-10:]
        if loaded_ids:
            blocks = []
            for rid in loaded_ids:
                prior = self.cases[u256(rid)]
                blocks.append(
                    "Earlier ruling, case " + str(rid)
                    + ": verdict " + prior.verdict
                    + ", relation " + prior.precedent_relation
                    + ", counterargument: " + prior.counterargument[:200]
                    + ", reason: " + prior.reason[:200]
                )
            exact_repeat_section = (
                "This filing is an EXACT REPEAT of "
                + str(len(repeat_ids))
                + " earlier ruled case(s) with identical claim, criteria, "
                "and evidence URL (case ids: "
                + ", ".join(str(r) for r in repeat_ids)
                + "). These rulings were loaded from stored cases and bind "
                "this court even if their entries no longer appear in the "
                "precedent ledger below.\n"
                + "\n".join(blocks)
            )
            latest_repeat_verdict = self.cases[u256(repeat_ids[-1])].verdict
        else:
            exact_repeat_section = (
                "None. No earlier ruled case has this identical claim, "
                "criteria, and evidence URL."
            )
            latest_repeat_verdict = ""

        def evaluate() -> str:
            page = gl.nondet.web.render(evidence_url, mode="text")[:4000]
            prompt = f"""You are a precedent-bound court for agent disputes. You must rule consistently with prior rulings unless you honestly distinguish or overrule them, and you must attack the claim before upholding it.

CLAIM:
{claim}

JUDGING CRITERIA:
{criteria}

EXACT REPEAT PRECEDENT (earlier rulings on this identical filing, loaded from stored cases):
{exact_repeat_section}

PRECEDENT LEDGER (most recent prior rulings of this court; older entries may have scrolled off this bounded tail):
{ledger}

EVIDENCE PAGE CONTENT:
{page}

Decide using only the evidence, the criteria, the exact repeat precedent, and the precedent ledger:
1. Find the strongest counterargument against the claim inside the evidence. If none exists, say so plainly.
2. Decide the verdict: UPHELD if the claim meets the criteria and survives the counterargument, REJECTED if it fails the criteria or the counterargument defeats it, UNDECIDED if the evidence does not settle it.
3. Declare the precedent relation: FOLLOW if a prior ruling controls this case, DISTINGUISH if prior rulings exist but the facts here differ in a way that matters, OVERRULE if a prior ruling was wrong and must be replaced, NO_PRECEDENT if no prior ruling is close enough to bind.
4. If the EXACT REPEAT PRECEDENT section lists an earlier ruling, NO_PRECEDENT is forbidden: an identical claim, criteria, and evidence URL were already ruled on. Answer FOLLOW if your verdict matches the most recent exact-repeat ruling. Answer OVERRULE only if the evidence page content has materially changed or the earlier ruling was wrong, and name that change. Answer DISTINGUISH only if you can name a material difference, which an exact repeat normally does not have. Your reason must mention the earlier case id you are answering to.

Reply ONLY with valid JSON, no markdown, in this exact shape:
{{"verdict": "UPHELD", "precedent_relation": "NO_PRECEDENT", "counterargument": "strongest refutation found, max 200 characters", "reason": "one sentence naming the decisive evidence and precedent relation, max 200 characters"}}
"""
            return gl.nondet.exec_prompt(prompt)

        principle = (
            "Both outputs must give the same verdict category "
            "(UPHELD, REJECTED, or UNDECIDED), the same precedent relation "
            "(FOLLOW, DISTINGUISH, OVERRULE, or NO_PRECEDENT), and agree on "
            "the decisive evidence. Wording may differ."
        )
        if repeat_ids:
            principle += (
                " An exact repeat of this filing was already ruled on, so "
                "neither output may give NO_PRECEDENT."
            )
        raw = gl.eq_principle.prompt_comparative(evaluate, principle)

        verdict = "UNDECIDED"
        relation = "NO_PRECEDENT"
        counterargument = "Validator output could not be parsed."
        reason = "Validator output could not be parsed as a ruling."
        start = raw.find("{")
        end = raw.rfind("}")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(raw[start : end + 1])
                candidate = str(parsed.get("verdict", "")).strip().upper()
                if candidate in ("UPHELD", "REJECTED", "UNDECIDED"):
                    verdict = candidate
                rel = str(parsed.get("precedent_relation", "")).strip().upper()
                if rel in ("FOLLOW", "DISTINGUISH", "OVERRULE", "NO_PRECEDENT"):
                    relation = rel
                counterargument = str(parsed.get("counterargument", counterargument))[:300]
                reason = str(parsed.get("reason", reason))[:300]
            except Exception:
                pass

        # Deterministic guard: with an exact repeat loaded from stored
        # cases, NO_PRECEDENT is an invalid relation no matter what the
        # validator output said. Same verdict as the most recent exact
        # repeat is FOLLOW; a different verdict on an identical filing
        # replaces the earlier law, which is OVERRULE. The correction is
        # recorded in the reason, never hidden.
        if repeat_ids and relation == "NO_PRECEDENT":
            relation = "FOLLOW" if verdict == latest_repeat_verdict else "OVERRULE"
            note = (
                "Exact repeat of case "
                + ", ".join(str(r) for r in repeat_ids)
                + " loaded from stored cases; NO_PRECEDENT corrected to "
                + relation + ". "
            )
            reason = (note + reason)[:300]

        case.status = "RULED"
        case.verdict = verdict
        case.precedent_relation = relation
        case.counterargument = counterargument
        case.reason = reason
        case.exact_repeat_of = ",".join(str(r) for r in repeat_ids)
        self.cases[case_id] = case

        entry = (
            "Case " + str(int(case_id)) + ": claim [" + claim[:160] + "] "
            "verdict " + verdict + ", relation " + relation + ", "
            "reason: " + reason[:160]
        )
        if repeat_ids:
            entry += " [exact repeat of case " + case.exact_repeat_of + "]"
        if self.ledger.startswith("No precedent yet"):
            self.ledger = entry
        else:
            # Keep the most recent rulings; older law scrolls off the
            # ledger tail but every case remains readable by id, and
            # exact repeats are reloaded from stored cases in rule().
            self.ledger = (self.ledger + "\n" + entry)[-3500:]
        return verdict

    @gl.public.view
    def get_case(self, case_id: u256) -> str:
        case = self.cases[case_id]
        return json.dumps(
            {
                "filer": case.filer,
                "claim": case.claim,
                "criteria": case.criteria,
                "evidence_url": case.evidence_url,
                "status": case.status,
                "verdict": case.verdict,
                "precedent_relation": case.precedent_relation,
                "counterargument": case.counterargument,
                "reason": case.reason,
                "exact_repeat_of": case.exact_repeat_of,
            }
        )

    @gl.public.view
    def exact_repeats(self, case_id: u256) -> str:
        """Earlier RULED cases identical to this one, from stored cases.

        Works even after those rulings' ledger entries have been
        evicted from the 3,500-character ledger tail.
        """
        case = self.cases[case_id]
        ids = self._exact_repeat_ids(
            case_id, case.claim, case.criteria, case.evidence_url
        )
        result = []
        for rid in ids:
            prior = self.cases[u256(rid)]
            result.append(
                {
                    "case_id": rid,
                    "verdict": prior.verdict,
                    "precedent_relation": prior.precedent_relation,
                    "reason": prior.reason,
                }
            )
        return json.dumps(result)

    @gl.public.view
    def precedent_ledger(self) -> str:
        return self.ledger

    @gl.public.view
    def total_cases(self) -> u256:
        return self.count
