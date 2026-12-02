
import unittest

from backend.pdf_processor import split_text


class TestTextChunking(unittest.TestCase):

    def test_empty_text(self):

        self.assertEqual(
            split_text(""),
            []
        )

    def test_short_text(self):

        self.assertEqual(
            split_text("Hello world"),
            ["Hello world"]
        )

    def test_exact_chunk_size(self):

        self.assertEqual(
            split_text("abcdefghij", 10, 2),
            ["abcdefghij"]
        )

    def test_overlap(self):

        chunks = split_text(
            "abcdefghijklmnop",
            chunk_size=10,
            overlap=2
        )

        self.assertEqual(
            chunks,
            ["abcdefghij", "ijklmnop"]
        )

    def test_no_overlap(self):

        chunks = split_text(
            "abcdefghijkl",
            chunk_size=4,
            overlap=0
        )

        self.assertEqual(
            chunks,
            ["abcd", "efgh", "ijkl"]
        )

    def test_maximum_chunk_size(self):

        chunks = split_text(
            "a" * 2000,
            chunk_size=800,
            overlap=150
        )

        self.assertTrue(
            all(len(chunk) <= 800 for chunk in chunks)
        )

    def test_invalid_overlap(self):

        with self.assertRaises(ValueError):
            split_text("Example", 10, 10)

    def test_negative_overlap(self):

        with self.assertRaises(ValueError):
            split_text("Example", 10, -1)

    def test_invalid_chunk_size(self):

        with self.assertRaises(ValueError):
            split_text("Example", 0, 0)


if __name__ == "__main__":
    unittest.main()
