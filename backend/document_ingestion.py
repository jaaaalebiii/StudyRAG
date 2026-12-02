
import logging
from time import sleep

import chromadb

from backend.ai_provider import gemini
from backend.config import CHROMA_DB_PATH, EMBEDDING_MODEL
from backend.pdf_processor import process_pdf


COLLECTION_NAME = "studyrag_documents_v1"

BATCH_SIZE = 10
logger = logging.getLogger(__name__)


def get_collection():
    chroma = chromadb.PersistentClient(
        path=str(CHROMA_DB_PATH)
    )

    return chroma.get_or_create_collection(
        name=COLLECTION_NAME
    )


def get_batch_embeddings(texts):

    if not texts:
        return []

    response = gemini.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts
    )

    embeddings = [
        embedding.values
        for embedding in response.embeddings
    ]

    if len(embeddings) != len(texts):
        raise ValueError(
            "Embedding count does not match text count."
        )

    if any(not embedding for embedding in embeddings):
        raise ValueError("Empty embedding received.")

    return embeddings


def ingest_pdf(file_path, *, document_name=None, save_original=None):

    processed = process_pdf(file_path)
    metadata = processed["document"]
    if document_name is not None:
        metadata["document_name"] = document_name

    collection = get_collection()

    document_id = metadata["document_id"]

    existing = collection.get(
        where={"document_id": document_id},
        include=[]
    )

    existing_ids = set(existing["ids"])

    chunks = processed["chunks"]
    for chunk in chunks:
        chunk["metadata"]["document_name"] = metadata["document_name"]

    # Identify chunks not already stored

    pending_chunks = [
        chunk
        for chunk in chunks
        if chunk["id"] not in existing_ids
    ]

    if not pending_chunks:
        if save_original is not None:
            save_original(file_path)

        return {
            "status": "already_indexed",
            "document_name": metadata["document_name"],
            "document_id": document_id,
            "total_chunks": len(chunks),
            "new_chunks": 0
        }

    # Finish all remote embedding calls before writing any new chunks.
    batches = []
    for start in range(0, len(pending_chunks), BATCH_SIZE):
        batch = pending_chunks[start:start + BATCH_SIZE]
        texts = [chunk["text"] for chunk in batch]
        batches.append((batch, texts, get_batch_embeddings(texts)))
        if start + BATCH_SIZE < len(pending_chunks):
            sleep(5)

    attempted_ids = []
    try:
        for batch, texts, embeddings in batches:
            ids = [chunk["id"] for chunk in batch]
            attempted_ids.extend(ids)
            collection.upsert(
                ids=ids,
                documents=texts,
                metadatas=[chunk["metadata"] for chunk in batch],
                embeddings=embeddings,
            )

        if save_original is not None:
            save_original(file_path)
    except Exception:
        # Preserve earlier chunks, including chunks left by older releases.
        for start in range(0, len(attempted_ids), BATCH_SIZE):
            try:
                collection.delete(ids=attempted_ids[start:start + BATCH_SIZE])
            except Exception:
                logger.error("Could not roll back a batch of new document chunks.")
        raise

    return {
        "status": "indexed",
        "document_name": metadata["document_name"],
        "document_id": document_id,
        "total_chunks": len(chunks),
        "new_chunks": len(pending_chunks)
    }


if __name__ == "__main__":

    file_path = input(
        "Enter PDF path: "
    ).strip('" ')

    result = ingest_pdf(file_path)

    print("\n" + "=" * 60)
    print("INGESTION REPORT")
    print("=" * 60)

    for key, value in result.items():
        print(f"{key}: {value}")

    collection = get_collection()

    print(
        "\nTotal chunks in collection:",
        collection.count()
    )
