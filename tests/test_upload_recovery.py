import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pymupdf
from backend import document_ingestion
from backend.pdf_processor import process_pdf


class PdfValidationTests(unittest.TestCase):

    def test_unreadable_pdfs_are_validation_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "upload.pdf"
            for data in (b"", b"%PDF-1.7\ninvalid content"):
                with self.subTest(data=data):
                    path.write_bytes(data)
                    with self.assertRaises(ValueError):
                        process_pdf(path)

            with pymupdf.open() as document:
                document.new_page()
                document.save(path)
            with self.assertRaisesRegex(ValueError, "No readable text"):
                process_pdf(path)

            path.unlink()
            with pymupdf.open() as document:
                document.new_page().insert_text((72, 72), "StudyRAG")
                document.save(
                    path, encryption=pymupdf.PDF_ENCRYPT_AES_256,
                    owner_pw="test-owner", user_pw="test-user",
                )
            with self.assertRaisesRegex(ValueError, "Password-protected"):
                process_pdf(path)


class UploadRecoveryTests(unittest.TestCase):

    def setUp(self):
        self.collection = Mock()
        self.collection.get.return_value = {"ids": ["old"]}
        chunks = [
            {"id": chunk_id, "text": chunk_id, "metadata": {}}
            for chunk_id in ("old", "new1", "new2")
        ]
        processed = {
            "document": {"document_id": "document", "document_name": "upload.pdf"},
            "chunks": chunks,
        }
        for target, value in (
            ("get_collection", Mock(return_value=self.collection)),
            ("process_pdf", Mock(return_value=processed)),
            ("sleep", Mock()),
            ("BATCH_SIZE", 1),
        ):
            patcher = patch.object(document_ingestion, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_failed_later_embedding_batch_writes_nothing(self):
        with patch.object(
            document_ingestion, "get_batch_embeddings",
            side_effect=[[[1.0]], RuntimeError("test embedding failure")],
        ):
            with self.assertRaisesRegex(RuntimeError, "test embedding failure"):
                document_ingestion.ingest_pdf("upload.pdf")
        self.collection.upsert.assert_not_called()
        self.collection.delete.assert_not_called()

    def test_vector_write_failure_rolls_back_only_attempted_new_ids(self):
        self.collection.upsert.side_effect = [None, RuntimeError("test write failure")]
        with patch.object(document_ingestion, "get_batch_embeddings", return_value=[[1.0]]):
            with self.assertRaisesRegex(RuntimeError, "test write failure"):
                document_ingestion.ingest_pdf("upload.pdf")
        self.assertEqual(
            [call.kwargs["ids"] for call in self.collection.delete.call_args_list],
            [["new1"], ["new2"]],
        )

    def test_storage_failure_rolls_back_only_new_ids_and_upload_can_retry(self):
        save_original = Mock(side_effect=[OSError("test storage failure"), None])
        with patch.object(document_ingestion, "get_batch_embeddings", return_value=[[1.0]]):
            with self.assertRaisesRegex(OSError, "test storage failure"):
                document_ingestion.ingest_pdf("upload.pdf", save_original=save_original)
            result = document_ingestion.ingest_pdf(
                "upload.pdf", document_name="notes.pdf", save_original=save_original
            )

        self.assertEqual(
            [call.kwargs["ids"] for call in self.collection.delete.call_args_list],
            [["new1"], ["new2"]],
        )
        self.assertEqual(result["new_chunks"], 2)
        self.assertEqual(result["document_name"], "notes.pdf")
        self.assertEqual(save_original.call_count, 2)
