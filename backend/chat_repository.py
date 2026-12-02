
import json

from uuid import uuid4
from datetime import datetime, timezone

from backend.chat_database import get_connection


def current_timestamp():

    return datetime.now(timezone.utc).isoformat()


def create_conversation(
    document_id=None,
    title="New conversation"
):

    conversation_id = str(uuid4())

    timestamp = current_timestamp()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO conversations (
                id,
                title,
                document_id,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            conversation_id,
            title,
            document_id,
            timestamp,
            timestamp
        ))

    return conversation_id


def get_conversation(conversation_id):

    with get_connection() as connection:

        row = connection.execute("""
            SELECT *
            FROM conversations
            WHERE id = ?
        """, (
            conversation_id,
        )).fetchone()

    return dict(row) if row else None


def list_conversations():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                c.*,
                COUNT(m.id) AS message_count

            FROM conversations c

            LEFT JOIN messages m
                ON c.id = m.conversation_id

            GROUP BY c.id

            ORDER BY c.updated_at DESC, c.id
        """).fetchall()

    return [
        dict(row)
        for row in rows
    ]


def save_turn(conversation_id, question, result):

    timestamp = current_timestamp()

    result_json = json.dumps(
        result,
        ensure_ascii=False
    )

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        conversation = connection.execute("""
            SELECT title
            FROM conversations
            WHERE id = ?
        """, (
            conversation_id,
        )).fetchone()

        if conversation is None:
            raise KeyError("Conversation not found.")

        existing_messages = connection.execute("""
            SELECT COUNT(*) AS count
            FROM messages
            WHERE conversation_id = ?
        """, (
            conversation_id,
        )).fetchone()["count"]

        # Save the user's question

        connection.execute("""
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                result_json,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            conversation_id,
            "user",
            question,
            None,
            timestamp
        ))

        # Save the assistant's structured answer

        connection.execute("""
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                result_json,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            conversation_id,
            "assistant",
            result["answer"],
            result_json,
            timestamp
        ))

        title = conversation["title"]

        # Automatically title the first conversation turn

        if (
            existing_messages == 0
            and title == "New conversation"
        ):

            title = " ".join(question.split())

            if len(title) > 60:
                title = title[:57] + "..."

        connection.execute("""
            UPDATE conversations
            SET title = ?, updated_at = ?
            WHERE id = ?
        """, (
            title,
            timestamp,
            conversation_id
        ))


def get_messages(conversation_id):

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT *
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (
            conversation_id,
        )).fetchall()

    messages = []

    for row in rows:

        message = dict(row)

        raw_result = message.pop("result_json")

        message["result"] = (
            json.loads(raw_result)
            if raw_result is not None
            else None
        )

        messages.append(message)

    return messages


def get_recent_turns(conversation_id, max_turns=5):

    if type(max_turns) is not int or max_turns <= 0:
        raise ValueError("Invalid memory limit.")

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT result_json

            FROM messages

            WHERE conversation_id = ?
                AND role = 'assistant'
                AND result_json IS NOT NULL

            ORDER BY id DESC

            LIMIT ?
        """, (
            conversation_id,
            max_turns
        )).fetchall()

    turns = []

    for row in reversed(rows):

        result = json.loads(
            row["result_json"]
        )

        turns.append({
            "question": result["standalone_query"],
            "answer": result["answer"]
        })

    return turns


def rename_conversation(conversation_id, title):

    title = title.strip()

    if not title or len(title) > 100:
        raise ValueError("Invalid conversation title.")

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE conversations
            SET title = ?
            WHERE id = ?
        """, (
            title,
            conversation_id
        ))

        return cursor.rowcount > 0


def delete_conversation(conversation_id):

    with get_connection() as connection:

        cursor = connection.execute("""
            DELETE FROM conversations
            WHERE id = ?
        """, (
            conversation_id,
        ))

        return cursor.rowcount > 0




def update_document_scope(
    conversation_id,
    document_id
):

    with get_connection() as connection:

        cursor = connection.execute("""
            UPDATE conversations
            SET document_id = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            document_id,
            current_timestamp(),
            conversation_id
        ))

        return cursor.rowcount > 0
