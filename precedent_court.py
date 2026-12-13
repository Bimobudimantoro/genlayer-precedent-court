# v0.4.0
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

    Flow:
    1. file_case(claim, criteria, evidence_url) opens a case. The claim
       and the judging criteria are fixed before any ruling.
    2. rule(case_id) fetches the evidence, reads the precedent ledger,
       attacks the claim with its strongest counterargument, checks
       consistency with prior rulings, and stores verdict
       (UPHELD, REJECTED, or UNDECIDED), precedent relation,
       counterargument, and reason. The ruling joins the ledger.
    3. get_case(case_id) and precedent_ledger() expose the shared law
       that future cases, escrows, and agents can rely on.
    """

    cases: gl.storage.TreeMap[u256, Case]
    count: u256
    ledger: str

    def __init__(self):
        self.count = u256(0)
        self.ledger = "No precedent yet. The first ruling will found the ledger."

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

        def evaluate() -> str:
            page = gl.nondet.web.render(evidence_url, mode="text")[:4000]
            prompt = f"""You are a precedent-bound court for agent disputes. You must rule consistently with prior rulings unless you honestly distinguish or overrule them, and you must attack the claim before upholding it.

CLAIM:
{claim}

JUDGING CRITERIA:
{criteria}

PRECEDENT LEDGER (prior rulings of this court):
{ledger}

EVIDENCE PAGE CONTENT:
{page}

Decide using only the evidence, the criteria, and the precedent ledger:
1. Find the strongest counterargument against the claim inside the evidence. If none exists, say so plainly.
2. Decide the verdict: UPHELD if the claim meets the criteria and survives the counterargument, REJECTED if it fails the criteria or the counterargument defeats it, UNDECIDED if the evidence does not settle it.
3. Declare the precedent relation: FOLLOW if a prior ruling controls this case, DISTINGUISH if prior rulings exist but the facts here differ in a way that matters, OVERRULE if a prior ruling was wrong and must be replaced, NO_PRECEDENT if no prior ruling is close enough to bind.

Reply ONLY with valid JSON, no markdown, in this exact shape:
{{"verdict": "UPHELD", "precedent_relation": "NO_PRECEDENT", "counterargument": "strongest refutation found, max 200 characters", "reason": "one sentence naming the decisive evidence and precedent relation, max 200 characters"}}
"""
            return gl.nondet.exec_prompt(prompt)

        raw = gl.eq_principle.prompt_comparative(
            evaluate,
            "Both outputs must give the same verdict category "
            "(UPHELD, REJECTED, or UNDECIDED), the same precedent relation "
            "(FOLLOW, DISTINGUISH, OVERRULE, or NO_PRECEDENT), and agree on "
            "the decisive evidence. Wording may differ.",
        )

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

        case.status = "RULED"
        case.verdict = verdict
        case.precedent_relation = relation
        case.counterargument = counterargument
        case.reason = reason
        self.cases[case_id] = case

        entry = (
            "Case " + str(int(case_id)) + ": claim [" + claim[:160] + "] "
            "verdict " + verdict + ", relation " + relation + ", "
            "reason: " + reason[:160]
        )
        if self.ledger.startswith("No precedent yet"):
            self.ledger = entry
        else:
            # Keep the most recent rulings; older law scrolls off the
            # ledger tail but every case remains readable by id.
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
            }
        )

    @gl.public.view
    def precedent_ledger(self) -> str:
        return self.ledger

    @gl.public.view
    def total_cases(self) -> u256:
        return self.count
