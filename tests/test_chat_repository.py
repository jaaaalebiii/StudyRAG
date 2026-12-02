
import unittest
import tempfile

from pathlib import Path

from backend import chat_database as db
from backend import chat_repository as repo


class TestChatRepository(unittest.TestCase):

    def setUp(self):

        self.temp_folder = tempfile.TemporaryDirectory()

        self.original_path = db.DATABASE_PATH

        db.DATABASE_PATH = (
            Path(self.temp_folder.name)
            / "test_studyrag.db"
        )

        db.initialize_database()

    def tearDown(self):

        db.DATABASE_PATH = self.original_path

        self.temp_folder.cleanup()

    def make_result(self, question):

        return {
            "status": "answered",
            "question": question,
            "standalone_query": question,
            "answer": "Example answer.",
            "sections": []
        }

    def test_create_conversation(self):

        conversation_id = repo.create_conversation()

        conversation = repo.get_conversation(
            conversation_id
        )

        self.assertEqual(
            conversation["title"],
            "New conversation"
        )

    def test_unique_ids(self):

        first = repo.create_conversation()

        second = repo.create_conversation()

        self.assertNotEqual(first, second)

    def test_document_scope(self):

        conversation_id = repo.create_conversation(
            document_id="example_document"
        )

        conversation = repo.get_conversation(
            conversation_id
        )

        self.assertEqual(
            conversation["document_id"],
            "example_document"
        )

    def test_list_conversations(self):

        repo.create_conversation()

        repo.create_conversation()

        self.assertEqual(
            len(repo.list_conversations()),
            2
        )

    def test_save_turn(self):

        conversation_id = repo.create_conversation()

        question = "Explain packet switching."

        repo.save_turn(
            conversation_id,
            question,
            self.make_result(question)
        )

        messages = repo.get_messages(
            conversation_id
        )

        self.assertEqual(len(messages), 2)

        self.assertEqual(
            messages[0]["role"],
            "user"
        )

        self.assertEqual(
            messages[1]["role"],
            "assistant"
        )

        self.assertEqual(
            messages[1]["result"]["answer"],
            "Example answer."
        )

    def test_automatic_title(self):

        conversation_id = repo.create_conversation()

        question = "Explain quicksort."

        repo.save_turn(
            conversation_id,
            question,
            self.make_result(question)
        )

        conversation = repo.get_conversation(
            conversation_id
        )

        self.assertEqual(
            conversation["title"],
            question
        )

    def test_recent_memory(self):

        conversation_id = repo.create_conversation()

        for index in range(7):

            question = f"Question {index}"

            repo.save_turn(
                conversation_id,
                question,
                self.make_result(question)
            )

        turns = repo.get_recent_turns(
            conversation_id,
            max_turns=5
        )

        self.assertEqual(len(turns), 5)

        self.assertEqual(
            turns[0]["question"],
            "Question 2"
        )

        self.assertEqual(
            turns[-1]["question"],
            "Question 6"
        )

    def test_rename(self):

        conversation_id = repo.create_conversation()

        self.assertTrue(
            repo.rename_conversation(
                conversation_id,
                "Computer Networks Revision"
            )
        )

        self.assertEqual(
            repo.get_conversation(
                conversation_id
            )["title"],
            "Computer Networks Revision"
        )

    def test_cascade_delete(self):

        conversation_id = repo.create_conversation()

        repo.save_turn(
            conversation_id,
            "Test question",
            self.make_result("Test question")
        )

        self.assertTrue(
            repo.delete_conversation(
                conversation_id
            )
        )

        self.assertIsNone(
            repo.get_conversation(
                conversation_id
            )
        )

        self.assertEqual(
            repo.get_messages(conversation_id),
            []
        )

    def test_unknown_conversation(self):

        self.assertIsNone(
            repo.get_conversation("invalid_id")
        )

        self.assertFalse(
            repo.delete_conversation("invalid_id")
        )

    def test_transaction_rollback(self):

        conversation_id = repo.create_conversation()

        with self.assertRaises(KeyError):

            repo.save_turn(
                conversation_id,
                "Test question",
                {}
            )

        self.assertEqual(
            repo.get_messages(conversation_id),
            []
        )


if __name__ == "__main__":
    unittest.main()
