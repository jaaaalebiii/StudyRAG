
import unittest

from backend.conversation_memory import ConversationMemory


class TestConversationMemory(unittest.TestCase):

    def setUp(self):

        self.memory = ConversationMemory(max_turns=3)

    def test_initially_empty(self):

        self.assertTrue(self.memory.is_empty())
        self.assertEqual(self.memory.get_history(), [])

    def test_add_turn(self):

        self.memory.add_turn(
            "What is packet switching?",
            "Messages are divided into packets."
        )

        history = self.memory.get_history()

        self.assertEqual(len(history), 1)

        self.assertEqual(
            history[0]["question"],
            "What is packet switching?"
        )

    def test_sliding_window(self):

        for i in range(5):

            self.memory.add_turn(
                f"Question {i}",
                f"Answer {i}"
            )

        history = self.memory.get_history()

        self.assertEqual(len(history), 3)

        self.assertEqual(
            history[0]["question"],
            "Question 2"
        )

        self.assertEqual(
            history[-1]["question"],
            "Question 4"
        )

    def test_formatted_history(self):

        self.memory.add_turn(
            "Hello",
            "Hi"
        )

        self.assertEqual(
            self.memory.get_formatted_history(),
            "User: Hello\nAssistant: Hi"
        )

    def test_clear_memory(self):

        self.memory.add_turn(
            "Question",
            "Answer"
        )

        self.memory.clear()

        self.assertTrue(self.memory.is_empty())

    def test_invalid_question(self):

        with self.assertRaises(ValueError):

            self.memory.add_turn(
                "   ",
                "Valid answer"
            )

    def test_invalid_answer(self):

        with self.assertRaises(ValueError):

            self.memory.add_turn(
                "Valid question",
                ""
            )

    def test_invalid_capacity(self):

        with self.assertRaises(ValueError):
            ConversationMemory(max_turns=0)

    def test_defensive_copy(self):

        self.memory.add_turn(
            "Original question",
            "Original answer"
        )

        history = self.memory.get_history()

        history[0]["question"] = "Modified question"

        self.assertEqual(
            self.memory.get_history()[0]["question"],
            "Original question"
        )


if __name__ == "__main__":
    unittest.main()
