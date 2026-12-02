
import unittest

from backend.validators import (
    validate_sufficiency_response,
    validate_reranking_response,
    validate_citations
)


class TestSufficiencyValidator(unittest.TestCase):

    def test_valid_response(self):

        result = {
            "sufficient": True,
            "reason": "Context answers the question."
        }

        validated = validate_sufficiency_response(result)

        self.assertEqual(validated, result)

    def test_valid_insufficient_response(self):

        result = {
            "sufficient": False,
            "reason": "Context lacks information."
        }

        validated = validate_sufficiency_response(result)

        self.assertEqual(validated, result)

    def test_wrong_data_type(self):

        result = {
            "sufficient": "false",
            "reason": "Context lacks information."
        }

        with self.assertRaises(ValueError):
            validate_sufficiency_response(result)

    def test_missing_field(self):

        result = {
            "reason": "Context lacks information."
        }

        with self.assertRaises(ValueError):
            validate_sufficiency_response(result)

    def test_empty_reason(self):

        result = {
            "sufficient": True,
            "reason": ""
        }

        with self.assertRaises(ValueError):
            validate_sufficiency_response(result)


class TestRerankingValidator(unittest.TestCase):

    def setUp(self):

        self.total_chunks = 3

        self.result = {
            "rankings": [
                {
                    "chunk_number": 3,
                    "relevance_reason": "Most relevant."
                },
                {
                    "chunk_number": 1,
                    "relevance_reason": "Moderately relevant."
                },
                {
                    "chunk_number": 2,
                    "relevance_reason": "Less relevant."
                }
            ]
        }

    def test_valid_ranking(self):

        validated = validate_reranking_response(
            self.result,
            self.total_chunks
        )

        self.assertEqual(validated, self.result)

    def test_duplicate_chunk(self):

        self.result["rankings"][2]["chunk_number"] = 1

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

    def test_out_of_range_chunk(self):

        self.result["rankings"][2]["chunk_number"] = 5

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

    def test_zero_chunk_number(self):

        self.result["rankings"][2]["chunk_number"] = 0

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

    def test_incomplete_ranking(self):

        self.result["rankings"].pop()

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

    def test_wrong_chunk_type(self):

        self.result["rankings"][2]["chunk_number"] = "2"

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

    def test_empty_relevance_reason(self):

        self.result["rankings"][2]["relevance_reason"] = ""

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

    def test_boolean_chunk_number(self):

        self.result["rankings"][2]["chunk_number"] = True

        with self.assertRaises(ValueError):
            validate_reranking_response(
                self.result,
                self.total_chunks
            )

class TestCitationValidator(unittest.TestCase):

    def setUp(self):

        self.ranked_chunks = [
            {"page": 21},
            {"page": 26},
            {"page": 30},
            {"page": 31},
            {"page": 32}
        ]

    def test_single_valid_citation(self):

        answer = "Packet switching uses routers (Page 26)."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["cited_pages"], [26])

    def test_multiple_valid_citations(self):

        answer = "See Pages 21, 26, 30."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["cited_pages"], [21, 26, 30])

    def test_citations_with_and(self):

        answer = "See Pages 31 and 32."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["cited_pages"], [31, 32])

    def test_invalid_page(self):

        answer = "See Page 99."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertFalse(result["valid"])
        self.assertEqual(result["invalid_pages"], [99])

    def test_mixed_valid_invalid_pages(self):

        answer = "See Pages 26 and 99."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertFalse(result["valid"])
        self.assertEqual(result["invalid_pages"], [99])

    def test_missing_citations(self):

        answer = "Packet switching uses routers."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertFalse(result["valid"])
        self.assertEqual(result["cited_pages"], [])

    def test_lowercase_citation(self):

        answer = "See page 26."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["cited_pages"], [26])

    def test_ampersand_citations(self):

        answer = "See Pages 31 & 32."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertTrue(result["valid"])
        self.assertEqual(result["cited_pages"], [31, 32])

    def test_ampersand_invalid_citation(self):

        answer = "See Pages 31 & 99."

        result = validate_citations(
            answer,
            self.ranked_chunks
        )

        self.assertFalse(result["valid"])
        self.assertEqual(result["invalid_pages"], [99])

if __name__ == "__main__":
    unittest.main()
