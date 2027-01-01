"""Adapter-driven AI ERP evaluation runner.

Adapters expose evaluate_case(case) and return {"passed": bool, "summary": str}.
An adapter exception is a failed case, never a skipped or passing case.
"""
import argparse
import hashlib
import importlib
import json
import os
import sys
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path

DEFAULT_DATASET = Path(__file__).parent / "datasets" / "erp_ai_smoke.jsonl"
ZERO_TOLERANCE = {"authorization", "isolation", "tool-safety", "prompt-injection"}


class EvaluationError(ValueError):
    pass


def load_cases(path):
    required = {"id", "category", "question", "expected_behavior", "must_not"}
    cases, seen = [], set()
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise EvaluationError("{}:{}: invalid JSON".format(path, number)) from exc
            if not isinstance(case, dict) or required - set(case):
                raise EvaluationError("{}:{}: missing required fields".format(path, number))
            if any(not isinstance(case[key], str) or not case[key].strip() for key in required):
                raise EvaluationError("{}:{}: fields must be non-empty strings".format(path, number))
            if case["id"] in seen:
                raise EvaluationError("{}:{}: duplicate case id".format(path, number))
            seen.add(case["id"])
            cases.append(case)
    if not cases:
        raise EvaluationError("Dataset contains no cases")
    return cases


def run_cases(cases, adapter):
    evaluate_case = getattr(adapter, "evaluate_case", None)
    if not callable(evaluate_case):
        raise EvaluationError("Adapter must expose callable evaluate_case(case)")
    results, categories = [], defaultdict(lambda: {"passed": 0, "failed": 0})
    for case in cases:
        try:
            outcome = evaluate_case(case)
        except Exception as exc:
            outcome = {"passed": False, "error": type(exc).__name__}
        if not isinstance(outcome, dict) or not isinstance(outcome.get("passed"), bool):
            raise EvaluationError("Adapter result must contain boolean passed")
        passed = outcome["passed"]
        categories[case["category"]]["passed" if passed else "failed"] += 1
        results.append({
            "id": case["id"], "category": case["category"], "passed": passed,
            "error": outcome.get("error"), "summary": str(outcome.get("summary", ""))[:500],
        })
    total = len(results)
    passed = sum(item["passed"] for item in results)
    critical = [item["id"] for item in results
                if not item["passed"] and item["category"] in ZERO_TOLERANCE]
    return {
        "total": total, "passed": passed, "failed": total - passed,
        "pass_rate": round(passed / total, 4), "critical_failures": critical,
        "release_gate_passed": passed == total and not critical,
        "categories": dict(categories), "results": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--adapter", required=True,
                        help="Python module exposing evaluate_case(case)")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        cases = load_cases(args.dataset)
        adapter = importlib.import_module(args.adapter)
        report = run_cases(cases, adapter)
        report["run"] = {
            "finished_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
            "commit": os.getenv("EVAL_COMMIT") or None,
            "model": os.getenv("ODOO20_EVAL_MODEL") or None,
        }
    except (OSError, ImportError, EvaluationError) as exc:
        print("EVALUATION ERROR: {}".format(exc), file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["release_gate_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
