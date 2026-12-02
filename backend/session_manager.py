
from datetime import datetime, timezone
from threading import Lock

from backend.document_chat_engine import DocumentChatEngine
from backend.chat_database import initialize_database

from backend import chat_repository as repo


class SessionManager:

    def __init__(self):

        initialize_database()

        self.sessions = {}
        self.lock = Lock()

    def create_session(self):

        engine = DocumentChatEngine(max_turns=5)

        with self.lock:

            session_id = repo.create_conversation()

            self.sessions[session_id] = {
                "engine": engine,
                "created_at": datetime.now(timezone.utc),
                "lock": Lock()
            }

        return session_id

    def get_session(self, session_id):

        with self.lock:

            conversation = repo.get_conversation(
                session_id
            )

            if conversation is None:
                raise KeyError("Session not found.")

            # Return an existing in-memory engine

            if session_id in self.sessions:

                return self.sessions[session_id]

            # Restore a conversation from SQLite

            engine = DocumentChatEngine(max_turns=5)

            document_id = conversation["document_id"]

            if document_id is not None:

                engine.active_document_id = document_id

            recent_turns = repo.get_recent_turns(
                session_id,
                max_turns=5
            )

            for turn in recent_turns:

                engine.memory.add_turn(
                    turn["question"],
                    turn["answer"]
                )

            session = {
                "engine": engine,
                "created_at": datetime.fromisoformat(
                    conversation["created_at"]
                ),
                "lock": Lock()
            }

            self.sessions[session_id] = session

            return session

    def delete_session(self, session_id):

        session = self.get_session(session_id)
        with session["lock"], self.lock:
            if not repo.delete_conversation(session_id):
                raise KeyError("Session not found.")

            self.sessions.pop(session_id, None)

    def session_exists(self, session_id):

        with self.lock:

            return (
                repo.get_conversation(session_id)
                is not None
            )

    def count_sessions(self):

        with self.lock:

            return len(repo.list_conversations())
