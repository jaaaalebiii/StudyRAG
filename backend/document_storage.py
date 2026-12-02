
import re
import shutil
import tempfile

from pathlib import Path

from backend.config import DOCUMENT_STORAGE_PATH
from backend.document_utils import get_document_id


STORAGE_DIR = DOCUMENT_STORAGE_PATH

STORAGE_DIR.mkdir(
    parents=True,
    exist_ok=True
)


def get_pdf_path(document_id):

    if not isinstance(document_id, str):
        raise ValueError("Invalid document ID.")

    if not re.fullmatch(
        r"[a-f0-9]{64}",
        document_id
    ):
        raise ValueError("Invalid document ID.")

    return STORAGE_DIR / f"{document_id}.pdf"


def save_pdf(file_path):

    source = Path(file_path)

    document_id = get_document_id(source)

    destination = get_pdf_path(document_id)

    if destination.is_file():

        if get_document_id(destination) == document_id:
            return destination

    temporary_path = None

    try:

        with tempfile.NamedTemporaryFile(
            dir=STORAGE_DIR,
            suffix=".tmp",
            delete=False
        ) as temporary:

            temporary_path = Path(temporary.name)

        shutil.copyfile(
            source,
            temporary_path
        )

        if get_document_id(temporary_path) != document_id:
            raise ValueError(
                "Stored PDF fingerprint mismatch."
            )

        temporary_path.replace(destination)

        return destination

    finally:

        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def pdf_exists(document_id):

    return get_pdf_path(
        document_id
    ).is_file()


def delete_pdf(document_id):

    path = get_pdf_path(document_id)

    if not path.is_file():
        return False

    path.unlink()

    return True


if __name__ == "__main__":

    file_path = input(
        "Enter PDF path: "
    ).strip('" ')

    saved_path = save_pdf(file_path)

    print("\nPDF STORAGE REPORT")
    print("=" * 60)
    print("Document ID:", saved_path.stem)
    print("Stored at:", saved_path)
    print("File exists:", saved_path.is_file())
    print("Size:", saved_path.stat().st_size)
