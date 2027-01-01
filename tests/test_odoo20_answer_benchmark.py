"""Measured quality of the output checks on 120 synthetic cases.

A language model wrote the cases from a description of the problem, without seeing the
implementation. Half of them (by evidence set) guided the rules, so this is a regression
benchmark now, not an unbiased estimate. Run with ``-s`` to print the rates.
"""
import json
from collections import Counter
from pathlib import Path

from addon_models import load

guardrails = load("response_guardrails")
grounding = load("claim_grounding")
CASES = Path(__file__).parent / "fixtures" / "answer_validation_cases.jsonl"


def outcome(case):
    try:
        answer = guardrails.validate_ai_response(
            case["answer"], case["knowledge"], case["erp"], case["question"],
            require_citation=case["knowledge_question"])
        answer = grounding.ground_response(answer, case["knowledge"], case["erp"], case["question"])
    except guardrails.AIResponseValidationError:
        return "replaced by evidence"
    return "trimmed" if grounding.REMOVED_NOTICE in answer else "unchanged"


def test_answer_validation_benchmark():
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines()]
    counts = Counter((case["label"], outcome(case)) for case in cases)
    for key in sorted(counts):
        print("%s / %s: %s" % (*key, counts[key]))
    assert Counter(case["label"] for case in cases) == {"supported": 50, "unsupported": 70}
    # No false answer may be shown as written.
    assert counts["unsupported", "unchanged"] == 0
    # Over-refusal is a known cost; it must not grow unnoticed.
    assert counts["supported", "unchanged"] + counts["supported", "trimmed"] >= 18
