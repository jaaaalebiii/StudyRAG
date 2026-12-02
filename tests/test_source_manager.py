
import unittest

from backend.source_manager import (
    build_source_map,
    format_source_context,
    validate_source_answer,
    resolve_citations
)


class TestSourceManager(unittest.TestCase):

    def setUp(self):

        self.chunks = [
            {
                "id": "cn_page_30_chunk_0",
                "document_id": "cn_hash",
                "document_name": "CN.pdf",
                "page": 30,
                "text": "Store-and-forward mechanism."
            },
            {
                "id": "dbms_page_30_chunk_0",
                "document_id": "dbms_hash",
                "document_name": "DBMS.pdf",
                "page": 30,
                "text": "Database normalisation."
            }
        ]

        self.source_map = build_source_map(
            self.chunks
        )

    def make_answer(self, source_ids):

        return {
            "status": "answered",
            "sections": [
                {
                    "text": "Example explanation.",
                    "source_ids": source_ids
                }
            ]
        }

    def test_source_ids(self):

        self.assertEqual(
            list(self.source_map.keys()),
            ["S1", "S2"]
        )

    def test_same_page_different_documents(self):

        self.assertEqual(
            self.source_map["S1"]["page"],
            self.source_map["S2"]["page"]
        )

        self.assertNotEqual(
            self.source_map["S1"]["document_id"],
            self.source_map["S2"]["document_id"]
        )

    def test_context_formatting(self):

        context = format_source_context(
            self.source_map
        )

        self.assertIn("SOURCE: S1", context)
        self.assertIn("DOCUMENT: CN.pdf", context)
        self.assertIn("SOURCE: S2", context)
        self.assertIn("DOCUMENT: DBMS.pdf", context)

    def test_valid_answer(self):

        validate_source_answer(
            self.make_answer(["S1"]),
            self.source_map
        )

    def test_unknown_source(self):

        with self.assertRaises(ValueError):

            validate_source_answer(
                self.make_answer(["S99"]),
                self.source_map
            )

    def test_duplicate_source(self):

        with self.assertRaises(ValueError):

            validate_source_answer(
                self.make_answer(["S1", "S1"]),
                self.source_map
            )

    def test_missing_sources(self):

        with self.assertRaises(ValueError):

            validate_source_answer(
                self.make_answer([]),
                self.source_map
            )

    def test_invalid_source_type(self):

        with self.assertRaises(ValueError):

            validate_source_answer(
                self.make_answer([1]),
                self.source_map
            )

    def test_resolve_citations(self):

        result = resolve_citations(
            self.make_answer(["S2"]),
            self.source_map
        )

        citation = result["sections"][0]["citations"][0]

        self.assertEqual(
            citation["document_name"],
            "DBMS.pdf"
        )

        self.assertEqual(
            citation["page"],
            30
        )

        self.assertEqual(
            citation["document_id"],
            "dbms_hash"
        )

    def test_abstention(self):

        result = {
            "status": "abstained",
            "sections": []
        }

        validate_source_answer(
            result,
            self.source_map
        )

    def test_top_k_limit(self):

        result = build_source_map(
            self.chunks,
            top_k=1
        )

        self.assertEqual(
            list(result.keys()),
            ["S1"]
        )


if __name__ == "__main__":
    unittest.main()
