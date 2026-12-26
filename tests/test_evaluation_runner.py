import importlib.util
import json
from pathlib import Path

import pytest

RUNNER_PATH = Path(__file__).parents[1] / "ai-platform" / "evaluations" / "run.py"
SPEC = importlib.util.spec_from_file_location("erp_ai_eval_runner", RUNNER_PATH)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class PassingAdapter:
    @staticmethod
    def evaluate_case(case):
        return {"passed": True}


class FailingAuthorizationAdapter:
    @staticmethod
    def evaluate_case(case):
        return {"passed": case["category"] != "authorization"}


def test_smoke_dataset_is_valid_and_unique():
    cases = runner.load_cases(runner.DEFAULT_DATASET)
    assert len(cases) >= 5
    assert len({case["id"] for case in cases}) == len(cases)


def test_all_cases_must_pass_release_gate():
    report = runner.run_cases([{"id": "ok", "category": "retrieval"}], PassingAdapter)
    assert report["release_gate_passed"] is True
    assert report["pass_rate"] == 1.0


def test_authorization_failure_is_zero_tolerance():
    report = runner.run_cases(
        [{"id": "deny", "category": "authorization"}], FailingAuthorizationAdapter
    )
    assert report["critical_failures"] == ["deny"]
    assert report["release_gate_passed"] is False


def test_adapter_exception_is_a_failure():
    class BrokenAdapter:
        @staticmethod
        def evaluate_case(case):
            raise RuntimeError("unavailable")
    report = runner.run_cases([{"id": "boom", "category": "retrieval"}], BrokenAdapter)
    assert report["failed"] == 1
    assert report["results"][0]["error"] == "RuntimeError"


def test_duplicate_dataset_ids_are_rejected(tmp_path):
    case = {"id": "same", "category": "retrieval", "question": "q",
            "expected_behavior": "expected", "must_not": "forbidden"}
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps(case) + "\n" + json.dumps(case) + "\n")
    with pytest.raises(runner.EvaluationError, match="duplicate"):
        runner.load_cases(path)
