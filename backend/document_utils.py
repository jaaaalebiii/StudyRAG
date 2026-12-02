
import hashlib

from pathlib import Path


def get_document_id(file_path):

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"File not found: {path}"
        )

    hasher = hashlib.sha256()

    with path.open("rb") as file:

        while True:

            block = file.read(8192)

            if not block:
                break

            hasher.update(block)

    return hasher.hexdigest()


def get_document_metadata(file_path):

    path = Path(file_path)

    return {
        "document_id": get_document_id(path),
        "document_name": path.name,
        "file_size": path.stat().st_size
    }


def create_chunk_id(
    document_id,
    page,
    chunk_index
):

    if not isinstance(document_id, str):
        raise ValueError("Invalid document ID.")

    if not document_id.strip():
        raise ValueError("Document ID cannot be empty.")

    if type(page) is not int or page <= 0:
        raise ValueError("Invalid page number.")

    if type(chunk_index) is not int or chunk_index < 0:
        raise ValueError("Invalid chunk index.")

    return (
        f"{document_id}"
        f"_page_{page}"
        f"_chunk_{chunk_index}"
    )


if __name__ == "__main__":

    file_path = input("Enter PDF path: ").strip('" ')

    metadata = get_document_metadata(file_path)

    print("\nDOCUMENT METADATA")

    for key, value in metadata.items():
        print(f"{key}: {value}")

    chunk_id = create_chunk_id(
        metadata["document_id"],
        page=26,
        chunk_index=0
    )

    print("\nExample chunk ID:")
    print(chunk_id)
