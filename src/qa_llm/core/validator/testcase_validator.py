import json
import os

from typing import List, Optional
from qa_llm.core.llm.singleton import llm_client
from qa_llm.core.schemas.domain.testcases import TestCase
from qa_llm.core.schemas.domain.scenarios import Scenario


class TestCaseValidator:
    def __init__(self):
        self.min_steps = 2
    
        self.alignment_threshold = 0.5

        self.alignment_prompt = self._load_prompt(
            "testcase_alignment_validation_prompt.txt"
        )
    
    def _load_prompt(self, filename: str) -> str:
        prompt_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "prompts",
            filename,
        )

        prompt_path = os.path.abspath(prompt_path)

        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()

    def validate(self, testcase: TestCase, scenario: Optional[Scenario] = None,) -> dict:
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

        alignment_valid = True
        alignment_issues: List[dict] = []

        if scenario is not None:
            alignment_valid, alignment_issues = (
                self._check_scenario_alignment(
                    testcase=testcase,
                    scenario=scenario,
                )
            )

            issues.extend(alignment_issues)

        checks = [
            expected_result_testable,
            steps_executable,
            input_valid,
            status_valid,
            alignment_valid,
        ]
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
            "alignment_valid": alignment_valid,
            "alignment_issues": alignment_issues,
            "score": score,
            "decision": decision,
            "issues": issues,
        }

    def _check_scenario_alignment(
        self,
        testcase: TestCase,
        scenario: Scenario,
    ) -> tuple[bool, List[dict]]:

        scenario_text = (
            f"{scenario.title or ''}\n"
            f"{scenario.description or ''}"
        )

        steps_text = "\n".join(
            f"{i + 1}. {step}"
            for i, step in enumerate(testcase.test_steps or [])
        )

        expected_text = "\n".join(
            f"- {item}"
            for item in (testcase.expected_result or [])
        )

        prompt = self.alignment_prompt.format(
            scenario_text=scenario_text,
            steps_text=steps_text,
            expected_text=expected_text,
        )

        try:


            response = llm_client.generate(
                prompt,
                timeout=60,
                num_predict=256,
            )


            text = (
                response
                .replace("```json", "")
                .replace("```", "")
                .strip()
            )

            decoder = json.JSONDecoder()
            data = None
            idx = 0
            while idx < len(text):
                try:
                    obj, end = decoder.raw_decode(text[idx:])
                    if isinstance(obj, dict):
                        data = obj
                        break
                    idx += end
                except json.JSONDecodeError:
                    idx += 1

            if data is None:
                return False, [
                    {
                        "field": "alignment",
                        "severity": "HIGH",
                        "message": "Alignment validation skipped: LLM response could not be parsed as JSON.",
                    }
                ]

            score_ss = max(0.0, min(1.0, float(
                data.get("scenario_steps", 1.0)
            )))

            score_se = max(0.0, min(1.0, float(
                data.get("scenario_expected", 1.0)
            )))

            score_xe = max(0.0, min(1.0, float(
                data.get("steps_expected", 1.0)
            )))

            llm_feedback = str(
                data.get("feedback", "")
            ).strip()

            issues: List[dict] = []

            # =================================================
            # scenario ↔ steps
            # =================================================
            if score_ss < self.alignment_threshold:
                issues.append(
                    {
                        "field": "alignment",
                        "severity": "HIGH",
                        "message": (
                            "Scenario ↔ Test Steps "
                            f"alignment failed (score={score_ss})"
                        ),
                        "llm_feedback": llm_feedback,
                        "mismatch": {
                            "context": "scenario_steps",
                            "score": score_ss,
                        },
                    }
                )

            # =================================================
            # scenario ↔ expected
            # =================================================
            if score_se < self.alignment_threshold:
                issues.append(
                    {
                        "field": "alignment",
                        "severity": "HIGH",
                        "message": (
                            "Scenario ↔ Expected Result "
                            f"alignment failed (score={score_se})"
                        ),
                        "llm_feedback": llm_feedback,
                        "mismatch": {
                            "context": "scenario_expected",
                            "score": score_se,
                        },
                    }
                )

            # =================================================
            # steps ↔ expected
            # =================================================
            if score_xe < self.alignment_threshold:
                issues.append(
                    {
                        "field": "alignment",
                        "severity": "HIGH",
                        "message": (
                            "Test Steps ↔ Expected Result "
                            f"alignment failed (score={score_xe})"
                        ),
                        "llm_feedback": llm_feedback,
                        "mismatch": {
                            "context": "steps_expected",
                            "score": score_xe,
                        },
                    }
                )

            return len(issues) == 0, issues

        except Exception as e:
            print(f"[WARN] Alignment validation failed: {e}")
            return False, [
                {
                    "field": "alignment",
                    "severity": "HIGH",
                    "message": f"Alignment validation skipped: LLM call failed ({type(e).__name__}).",
                }
            ]
