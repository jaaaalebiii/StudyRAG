
import pymupdf as fitz

from pathlib import Path

from backend.document_utils import (
    get_document_metadata,
    create_chunk_id
)


class PDFValidationError(ValueError):
    pass


def extract_pdf_pages(file_path):

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"File not found: {path}"
        )

    if path.suffix.lower() != ".pdf":
        raise PDFValidationError("Only PDF files are supported.")

    pages = []

    # Stream input also avoids a PyMuPDF file handle surviving a failed
    # open and keeping the temporary upload locked on Windows.
    contents = path.read_bytes()
    try:
        document = fitz.open(stream=contents, filetype="pdf")
    except (fitz.FileDataError, fitz.EmptyFileError) as error:
        raise PDFValidationError("Invalid PDF file.") from error

    with document:

        if document.needs_pass:
            raise PDFValidationError(
                "Password-protected PDFs are not supported."
            )

        for page_number, page in enumerate(
            document, start=1
        ):

            text = page.get_text().strip()

            if not text:
                continue

            pages.append({
                "page": page_number,
                "text": text
            })

    return pages


def split_text(text, chunk_size=800, overlap=150):

    if type(chunk_size) is not int or chunk_size <= 0:
        raise ValueError("Invalid chunk size.")

    if type(overlap) is not int:
        raise ValueError("Overlap must be an integer.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be smaller than chunk size."
        )

    text = text.strip()

    if not text:
        return []

    chunks = []

    start = 0

    while start < len(text):

        end = min(
            start + chunk_size,
            len(text)
        )

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def process_pdf(
    file_path,
    chunk_size=800,
    overlap=150
):

    metadata = get_document_metadata(file_path)

    pages = extract_pdf_pages(file_path)

    if not pages:
        raise PDFValidationError(
            "No readable text found in the PDF."
        )

    chunks = []

    for page in pages:

        page_chunks = split_text(
            page["text"],
            chunk_size=chunk_size,
            overlap=overlap
        )

        for index, text in enumerate(page_chunks):

            chunk_id = create_chunk_id(
                metadata["document_id"],
                page["page"],
                index
            )

            chunks.append({
                "id": chunk_id,
                "text": text,
                "metadata": {
                    "document_id": metadata["document_id"],
                    "document_name": metadata["document_name"],
                    "page": page["page"],
                    "chunk_index": index
                }
            })

    if not chunks:
        raise PDFValidationError("No chunks were created.")

    return {
        "document": metadata,
        "readable_pages": len(pages),
        "total_chunks": len(chunks),
        "chunks": chunks
    }


if __name__ == "__main__":

    file_path = input(
        "Enter PDF path: "
    ).strip('" ')

    result = process_pdf(file_path)

    print("\nPDF PROCESSING REPORT")
    print("=" * 60)

    print(
        "Document:",
        result["document"]["document_name"]
    )

    print(
        "Document ID:",
        result["document"]["document_id"]
    )

    print("Readable pages:", result["readable_pages"])
    print("Total chunks:", result["total_chunks"])

    print("\nSAMPLE CHUNKS")
    print("=" * 60)

    for chunk in result["chunks"][:3]:

        print("\nChunk ID:", chunk["id"])
        print("Metadata:", chunk["metadata"])
        print("Characters:", len(chunk["text"]))
        print("Text:", chunk["text"][:300])
