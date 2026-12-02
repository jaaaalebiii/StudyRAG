
class ConversationMemory:

    def __init__(self, max_turns=5):

        if type(max_turns) is not int or max_turns <= 0:
            raise ValueError(
                "max_turns must be a positive integer."
            )

        self.max_turns = max_turns
        self.history = []

    def add_turn(self, question, answer):

        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty.")

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Answer cannot be empty.")

        self.history.append({
            "question": question.strip(),
            "answer": answer.strip()
        })

        self.history = self.history[-self.max_turns:]

    def get_history(self):

        return [
            turn.copy()
            for turn in self.history
        ]

    def get_formatted_history(self):

        formatted_turns = []

        for turn in self.history:

            formatted_turns.append(
                f"User: {turn['question']}\n"
                f"Assistant: {turn['answer']}"
            )

        return "\n\n".join(formatted_turns)

    def is_empty(self):

        return len(self.history) == 0

    def clear(self):

        self.history.clear()
