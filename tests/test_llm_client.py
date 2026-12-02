
import unittest

from unittest.mock import Mock, patch
from types import SimpleNamespace

from backend.llm_client import (
    generate_validated_json,
    LLMValidationError
)

from backend.llm_schemas import SufficiencyOutput

from backend.validators import (
    validate_sufficiency_response
)


class TestLLMClient(unittest.TestCase):

    def setUp(self):

        self.client = Mock()

        self.generate = (
            self.client.models.generate_content
        )

    def run_generation(self):

        return generate_validated_json(
            client=self.client,
            model="test-model",
            prompt="Test prompt",
            schema=SufficiencyOutput,
            validator=validate_sufficiency_response,
            stage="sufficiency"
        )

    def test_valid_first_attempt(self):

        self.generate.return_value = (
            SimpleNamespace(
                text=(
                    '{"sufficient": true, '
                    '"reason": "Valid context"}'
                )
            )
        )

        result = self.run_generation()

        self.assertTrue(result["sufficient"])

        self.assertEqual(
            self.generate.call_count,
            1
        )

    @patch("backend.llm_client.sleep")
    def test_retry_invalid_json(self, mock_sleep):

        self.generate.side_effect = [

            SimpleNamespace(
                text="Invalid JSON"
            ),

            SimpleNamespace(
                text=(
                    '{"sufficient": true, '
                    '"reason": "Valid context"}'
                )
            )

        ]

        result = self.run_generation()

        self.assertTrue(result["sufficient"])

        self.assertEqual(
            self.generate.call_count,
            2
        )

    @patch("backend.llm_client.sleep")
    def test_retry_missing_field(self, mock_sleep):

        self.generate.side_effect = [

            SimpleNamespace(
                text='{"sufficient": true}'
            ),

            SimpleNamespace(
                text=(
                    '{"sufficient": true, '
                    '"reason": "Corrected response"}'
                )
            )

        ]

        result = self.run_generation()

        self.assertEqual(
            result["reason"],
            "Corrected response"
        )

    @patch("backend.llm_client.sleep")
    def test_retry_limit(self, mock_sleep):

        self.generate.return_value = (
            SimpleNamespace(
                text="Invalid JSON"
            )
        )

        with self.assertRaises(LLMValidationError):

            self.run_generation()

        self.assertEqual(
            self.generate.call_count,
            2
        )

    @patch("backend.llm_client.sleep")
    def test_empty_response(self, mock_sleep):

        self.generate.return_value = (
            SimpleNamespace(text=None)
        )

        with self.assertRaises(LLMValidationError):

            self.run_generation()

    def test_no_retry_on_external_error(self):

        self.generate.side_effect = RuntimeError(
            "External service unavailable"
        )

        with self.assertRaises(RuntimeError):

            self.run_generation()

        self.assertEqual(
            self.generate.call_count,
            1
        )

    @patch("backend.llm_client.sleep")
    def test_correction_feedback(self, mock_sleep):

        self.generate.side_effect = [

            SimpleNamespace(text="Invalid JSON"),

            SimpleNamespace(
                text=(
                    '{"sufficient": true, '
                    '"reason": "Corrected"}'
                )
            )

        ]

        self.run_generation()

        second_call = (
            self.generate.call_args_list[1]
        )

        second_prompt = second_call.kwargs[
            "contents"
        ]

        self.assertIn(
            "RESPONSE CORRECTION",
            second_prompt
        )

    def test_schema_passed_to_sdk(self):

        self.generate.return_value = (
            SimpleNamespace(
                text=(
                    '{"sufficient": true, '
                    '"reason": "Valid context"}'
                )
            )
        )

        self.run_generation()

        config = self.generate.call_args.kwargs[
            "config"
        ]

        self.assertIs(
            config.response_schema,
            SufficiencyOutput
        )


if __name__ == "__main__":
    unittest.main()
