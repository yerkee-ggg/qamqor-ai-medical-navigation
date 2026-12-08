import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services.ai_service import AIService


class FakeResponses:
    def __init__(self):
        self.calls = []
        self.responses = [
            SimpleNamespace(
                id="response-tool",
                output=[SimpleNamespace(
                    type="function_call",
                    name="compare_clinics_saw",
                    arguments=json.dumps({"clinics": [
                        {"name": "A", "distance": 2, "price": 12000, "rating": 4.5, "access": 1},
                        {"name": "B", "distance": 4, "price": 9000, "rating": 4.8, "access": 1},
                    ]}),
                    call_id="call-1",
                )],
                output_text="",
            ),
            SimpleNamespace(id="response-final", output=[], output_text="A клиникасы жоғары балл алды."),
        ]

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


class AIAgentTests(unittest.TestCase):
    def test_responses_tool_call_is_executed_and_returned(self):
        service = AIService()
        fake = FakeResponses()
        service.client = SimpleNamespace(responses=fake)

        answer = service.ask("Клиникаларды салыстыр")

        self.assertEqual(answer, "A клиникасы жоғары балл алды.")
        self.assertEqual(len(fake.calls), 2)
        tool_result = fake.calls[1]["input"][0]
        self.assertEqual(tool_result["type"], "function_call_output")
        self.assertEqual(tool_result["call_id"], "call-1")
        self.assertIn("0.918", tool_result["output"])

    def test_saw_tool_rejects_non_binary_accessibility(self):
        service = AIService()
        result = service._run_tool("compare_clinics_saw", {"clinics": [
            {"name": "A", "distance": 2, "price": 100, "rating": 4, "access": 0.5}
        ]})
        self.assertIn("error", result)

    def test_search_tool_reports_missing_database(self):
        service = AIService()
        with patch("app.services.ai_service.DB.is_ready", return_value=False):
            result = service._run_tool("search_clinics", {"search_text": "емхана"})
        self.assertIn("error", result)


if __name__ == "__main__":
    unittest.main()
