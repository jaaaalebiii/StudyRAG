
import pymupdf

from backend.document_storage import get_pdf_path


def get_pdf_info(document_id):

    path = get_pdf_path(document_id)

    if not path.is_file():
        raise FileNotFoundError(
            "Original PDF is unavailable."
        )

    with pymupdf.open(str(path)) as document:

        return {
            "document_id": document_id,
            "total_pages": len(document)
        }


def render_pdf_page(
    document_id,
    page_number,
    scale=1.5
):

    if type(page_number) is not int:
        raise ValueError("Invalid page number.")

    if page_number < 1:
        raise ValueError("Invalid page number.")

    if not 0.5 <= scale <= 2.5:
        raise ValueError("Invalid rendering scale.")

    path = get_pdf_path(document_id)

    if not path.is_file():
        raise FileNotFoundError(
            "Original PDF is unavailable."
        )

    with pymupdf.open(str(path)) as document:

        if page_number > len(document):

            raise ValueError(
                "Page number exceeds document length."
            )

        page = document[page_number - 1]

        matrix = pymupdf.Matrix(scale, scale)

        pixmap = page.get_pixmap(
            matrix=matrix,
            alpha=False
        )

        return pixmap.tobytes("png")
