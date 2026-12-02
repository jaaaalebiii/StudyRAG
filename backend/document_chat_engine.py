
from backend.conversation_memory import ConversationMemory
from backend.query_rewriter import rewrite_query
from backend.document_retrieval import DocumentRetriever
from backend.source_manager import build_source_map

from backend.document_rag import (
    rerank_documents,
    check_document_sufficiency,
    generate_document_answer,
    format_document_answer
)


class DocumentChatEngine:

    def __init__(self, max_turns=5):

        self.memory = ConversationMemory(
            max_turns=max_turns
        )

        self.retriever = DocumentRetriever()

        self.active_document_id = None
        self.last_trace = {}

    def list_documents(self):

        return self.retriever.list_documents()

    def select_document(self, document_id=None):

        if document_id is not None:

            documents = self.list_documents()

            valid_ids = {
                document["document_id"]
                for document in documents
            }

            if document_id not in valid_ids:
                raise ValueError("Unknown document.")

        if document_id != self.active_document_id:

            self.memory.clear()

        self.active_document_id = document_id

    
    def abstain(
        self,
        question,
        standalone_query,
        reason
    ):

        answer = (
            "The selected study materials do not "
            "contain enough information to answer "
            "this question."
        )

        self.memory.add_turn(
            standalone_query,
            answer
        )

        return {
            "status": "abstained",
            "question": question,
            "standalone_query": standalone_query,
            "answer": answer,
            "reason": reason,
            "sections": []
        }


    
    def ask(self, question):

        self.last_trace = {}

        question = question.strip()

        if not question:
            raise ValueError("Question cannot be empty.")

        self.last_trace["question"] = question

        rewrite = rewrite_query(
            question,
            self.memory
        )

        standalone_query = rewrite["standalone_query"]

        self.last_trace["rewrite"] = rewrite

        candidates = self.retriever.search(
            standalone_query,
            top_k=10,
            document_id=self.active_document_id
        )

        self.last_trace["candidates"] = candidates

        if not candidates:

            return self.abstain(
                question,
                standalone_query,
                "No relevant chunks retrieved."
            )

        ranked_chunks = rerank_documents(
            standalone_query,
            candidates
        )

        self.last_trace["ranked_chunks"] = ranked_chunks

        source_map = build_source_map(
            ranked_chunks,
            top_k=5
        )

        self.last_trace["context_chunks"] = ranked_chunks[:5]

        self.last_trace["source_map"] = source_map

        sufficiency = check_document_sufficiency(
            standalone_query,
            source_map
        )

        self.last_trace["sufficiency"] = sufficiency

        if not sufficiency["sufficient"]:

            return self.abstain(
                question,
                standalone_query,
                sufficiency["reason"]
            )

        result = generate_document_answer(
            standalone_query,
            source_map
        )

        if result["status"] == "abstained":

            return self.abstain(
                question,
                standalone_query,
                "Generation-stage abstention."
            )

        answer = format_document_answer(result)

        self.memory.add_turn(
            standalone_query,
            answer
        )

        return {
            "status": "answered",
            "question": question,
            "standalone_query": standalone_query,
            "answer": answer,
            "sections": result["sections"]
        }

    def clear_history(self):

        self.memory.clear()

    def get_history(self):

        return self.memory.get_history()
