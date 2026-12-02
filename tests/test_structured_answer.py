
import unittest

from backend.validators import validate_structured_answer


class TestStructuredAnswer(unittest.TestCase):

    def setUp(self):

        self.chunks = [
            {"page": 26, "text": "Packet switching"},
            {"page": 30, "text": "Store and forward"},
            {"page": 32, "text": "Packet loss"}
        ]

    def test_valid_answer(self):

        result = {
            "sections": [
                {
                    "text": "Packet switching explanation",
                    "pages": [26, 30]
                }
            ]
        }

        validate_structured_answer(
            result, self.chunks
        )

    def test_empty_sections(self):

        with self.assertRaises(ValueError):

            validate_structured_answer(
                {"sections": []},
                self.chunks
            )

    def test_missing_citations(self):

        result = {
            "sections": [
                {"text": "Packet switching"}
            ]
        }

        with self.assertRaises(ValueError):

            validate_structured_answer(
                result, self.chunks
            )

    def test_invalid_page(self):

        result = {
            "sections": [
                {
                    "text": "Packet switching",
                    "pages": [99]
                }
            ]
        }

        with self.assertRaises(ValueError):

            validate_structured_answer(
                result, self.chunks
            )

    def test_string_page(self):

        result = {
            "sections": [
                {
                    "text": "Packet switching",
                    "pages": ["26"]
                }
            ]
        }

        with self.assertRaises(ValueError):

            validate_structured_answer(
                result, self.chunks
            )

    def test_boolean_page(self):

        result = {
            "sections": [
                {
                    "text": "Packet switching",
                    "pages": [True]
                }
            ]
        }

        with self.assertRaises(ValueError):

            validate_structured_answer(
                result, self.chunks
            )

    def test_empty_text(self):

        result = {
            "sections": [
                {
                    "text": "   ",
                    "pages": [26]
                }
            ]
        }

        with self.assertRaises(ValueError):

            validate_structured_answer(
                result, self.chunks
            )

    def test_duplicate_citations(self):

        result = {
            "sections": [
                {
                    "text": "Packet switching",
                    "pages": [26, 26]
                }
            ]
        }

        with self.assertRaises(ValueError):

            validate_structured_answer(
                result, self.chunks
            )


if __name__ == "__main__":
    unittest.main()
