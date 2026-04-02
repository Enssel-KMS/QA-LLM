from typing import List

from qa_llm.core.schemas.domain.testcases import TestCase


class TestCaseValidator:
    def __init__(self):
        self.min_steps = 2

    def validate(self, testcase: TestCase) -> dict:
        issues: List[dict] = []

        expected_result = testcase.expected_result or []
        expected_result_testable = bool(expected_result) and all(
            bool(str(item).strip()) for item in expected_result
        )
        if not expected_result_testable:
            issues.append(
                {
                    "field": "expected_result",
                    "message": "Expected result must be a non-empty list of testable strings.",
                    "severity": "HIGH",
                }
            )

        steps_executable = bool(testcase.test_steps) and len(testcase.test_steps) >= self.min_steps
        if steps_executable:
            steps_executable = all(bool(str(step).strip()) for step in testcase.test_steps)
        if not steps_executable:
            issues.append(
                {
                    "field": "test_steps",
                    "message": f"Test steps are not executable (min {self.min_steps} non-empty steps required).",
                    "severity": "HIGH",
                }
            )

        input_valid = True
        if testcase.input_data is not None and not isinstance(testcase.input_data, dict):
            input_valid = False
            issues.append(
                {
                    "field": "input_data",
                    "message": "Input data must be a JSON object when provided.",
                    "severity": "MEDIUM",
                }
            )

        status_valid = True
        if testcase.expected_status is not None:
            status_valid = isinstance(testcase.expected_status, int) and 100 <= testcase.expected_status <= 599
        if not status_valid:
            issues.append(
                {
                    "field": "expected_status",
                    "message": "Expected status must be an integer between 100 and 599.",
                    "severity": "MEDIUM",
                }
            )

        checks = [expected_result_testable, steps_executable, input_valid, status_valid]
        score = round((sum(1 for check in checks if check) / len(checks)) * 5, 2)
        decision = "PASS" if all(checks) else "FAIL"
        errors = [issue["message"] for issue in issues]

        return {
            "valid": decision == "PASS",
            "errors": errors,
            "expected_result_testable": expected_result_testable,
            "steps_executable": steps_executable,
            "input_valid": input_valid,
            "status_valid": status_valid,
            "score": score,
            "decision": decision,
            "issues": issues,
        }
