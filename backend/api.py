import json
from backend.config import ALLOWED_ORIGINS, MAX_UPLOAD_SIZE_MB
from backend.document_storage import (
    save_pdf,
    pdf_exists,
    delete_pdf
)
from backend import chat_repository as repo
from fastapi import Response, Query, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.api_schemas import (
    ConversationListResponse,
    ConversationDetailResponse,
    ConversationRenameRequest,
    ConversationRenameResponse
)

from backend.pdf_renderer import (
    get_pdf_info,
    render_pdf_page
)
from google.genai import errors

from backend.api_schemas import ChatRequest, ChatResponse
from fastapi import FastAPI, HTTPException

from backend.document_retrieval import DocumentRetriever
from backend.session_manager import SessionManager

from fastapi.middleware.cors import CORSMiddleware

from backend.api_schemas import (
    DocumentSelectionRequest,
    DocumentSelectionResponse,
    DocumentUploadResponse,
    DocumentDeleteResponse
)

import tempfile
import logging

from pathlib import Path
from threading import Lock

from fastapi import UploadFile, File
from backend.document_ingestion import ingest_pdf, get_collection
from backend.pdf_processor import PDFValidationError



from backend.api_schemas import (
    DocumentListResponse,
    SessionResponse,
    SessionDeleteResponse
)


app = FastAPI(
    title="StudyRAG API",
    description="Backend API for StudyRAG",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1"],
)


@app.middleware("http")
async def restrict_write_origins(request: Request, call_next):
    origin = request.headers.get("origin")
    if (
        request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and origin is not None
        and origin not in ALLOWED_ORIGINS
        and origin != str(request.base_url).rstrip("/")
    ):
        return JSONResponse(
            status_code=403,
            content={"detail": "Browser origin is not allowed."},
        )

    return await call_next(request)


retriever = DocumentRetriever()

session_manager = SessionManager()
logger = logging.getLogger(__name__)

MAX_FILE_SIZE = MAX_UPLOAD_SIZE_MB * 1024 * 1024

document_write_lock = Lock()


@app.get("/")
def root():

    return {
        "message": "Welcome to StudyRAG API"
    }


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "StudyRAG",
        "version": "1.0.0"
    }


@app.get(
    "/api/documents",
    response_model=DocumentListResponse
)
def get_documents():

    documents = retriever.list_documents()

    return {
        "total_documents": len(documents),
        "total_chunks": sum(
            document["chunk_count"]
            for document in documents
        ),
        "documents": documents
    }


@app.post(
    "/api/sessions",
    response_model=SessionResponse,
    status_code=201
)
def create_session():

    session_id = session_manager.create_session()

    return {
        "session_id": session_id
    }


@app.delete(
    "/api/sessions/{session_id}",
    response_model=SessionDeleteResponse
)
def delete_session(session_id: str):

    try:

        session_manager.delete_session(session_id)

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found."
        )

    return {
        "status": "deleted",
        "session_id": session_id
    }




@app.post(
    "/api/chat",
    response_model=ChatResponse
)
def chat(request: ChatRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:

        session = session_manager.get_session(
            request.session_id
        )

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found."
        )

    engine = session["engine"]

    # Step 2: Process the question

    try:

        with session["lock"]:

            if not session_manager.session_exists(
                request.session_id
            ):
                raise HTTPException(
                    status_code=404,
                    detail="Session not found."
                )

            
            document_id = engine.active_document_id
            if document_id is not None:
                with document_write_lock:
                    existing = get_collection().get(
                        where={"document_id": document_id}, limit=1, include=[]
                    )
                if not existing["ids"]:
                    raise HTTPException(
                        status_code=409,
                        detail="The original document is unavailable. Reupload it to continue this conversation.",
                    )

            previous_history = engine.get_history()

            try:

                result = engine.ask(question)

                repo.save_turn(
                    request.session_id,
                    question,
                    result
                )

            except Exception:

                engine.clear_history()

                for turn in previous_history:

                    engine.memory.add_turn(
                        turn["question"],
                        turn["answer"]
                    )

                raise


        return result

    # Step 3: Handle API failures

    except errors.APIError as error:

        if error.code == 429:

            raise HTTPException(
                status_code=429,
                detail=(
                    "AI service rate limit reached. "
                    "Please retry later."
                )
            )

        raise HTTPException(
            status_code=502,
            detail="The AI service returned an error."
        )

    except json.JSONDecodeError:

        raise HTTPException(
            status_code=502,
            detail="The AI returned an invalid response."
        )

    except ValueError:

        raise HTTPException(
            status_code=502,
            detail="AI response validation failed."
        )




@app.patch(
    "/api/sessions/{session_id}/document",
    response_model=DocumentSelectionResponse
)
def select_document(
    session_id: str,
    request: DocumentSelectionRequest
):

    try:

        session = session_manager.get_session(
            session_id
        )

    except KeyError:

        raise HTTPException(
            status_code=404,
            detail="Session not found."
        )

    with session["lock"]:

        if not session_manager.session_exists(
            session_id
        ):
            raise HTTPException(
                status_code=404,
                detail="Session not found."
            )

        
        try:

            engine = session["engine"]

            conversation = repo.get_conversation(
                session_id
            )

            if conversation is None:

                raise HTTPException(
                    status_code=404,
                    detail="Session not found."
                )

            if (
                conversation["document_id"]
                != request.document_id
                and repo.get_messages(session_id)
            ):

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Create a new conversation "
                        "to change its document scope."
                    )
                )

            previous_document = engine.active_document_id

            engine.select_document(
                request.document_id
            )

            try:

                updated = repo.update_document_scope(
                    session_id,
                    request.document_id
                )

                if not updated:
                    raise HTTPException(
                        status_code=404,
                        detail="Session not found."
                    )

            except Exception:

                engine.active_document_id = (
                    previous_document
                )

                raise

        except ValueError:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )


    return {
        "session_id": session_id,
        "document_id": request.document_id,
        "status": "updated"
    }



@app.post(
    "/api/documents/upload",
    response_model=DocumentUploadResponse
)
def upload_document(
    file: UploadFile = File(...)
):

    filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]

    try:

        if not filename.lower().endswith(".pdf"):

            raise HTTPException(
                status_code=400,
                detail="Only PDF files are supported."
            )

        contents = file.file.read(MAX_FILE_SIZE + 1)

        if not contents:

            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        if len(contents) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail=f"PDF exceeds the {MAX_UPLOAD_SIZE_MB} MiB limit."
            )

        if not contents.startswith(b"%PDF-"):

            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        with tempfile.TemporaryDirectory() as folder:

            file_path = Path(folder) / "upload.pdf"

            file_path.write_bytes(contents)

            with document_write_lock:

                result = ingest_pdf(
                    file_path, document_name=filename, save_original=save_pdf
                )

        return result

    except errors.APIError as error:

        if error.code == 429:

            raise HTTPException(
                status_code=429,
                detail="AI service rate limit reached."
            )

        raise HTTPException(
            status_code=502,
            detail="Embedding service failed."
        )

    except PDFValidationError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except HTTPException:

        raise

    except Exception:

        logger.error("Document ingestion failed.")

        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed."
        )

    finally:

        file.file.close()



@app.delete(
    "/api/documents/{document_id}",
    response_model=DocumentDeleteResponse
)
def delete_document(document_id: str):
    with document_write_lock:
        try:
            original_exists = pdf_exists(document_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid document ID.")


        collection = get_collection()

        existing = collection.get(
            where={"document_id": document_id},
            include=[]
        )

        chunk_ids = existing["ids"]

        if not chunk_ids and not original_exists:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        if chunk_ids:
            collection.delete(where={"document_id": document_id})
        
        delete_pdf(document_id)

    return {
        "status": "deleted",
        "document_id": document_id,
        "deleted_chunks": len(chunk_ids)
    }



@app.get("/api/documents/{document_id}/info")
def document_info(document_id: str):

    try:

        collection = get_collection()

        existing = collection.get(
            where={"document_id": document_id},
            include=[]
        )

        if not existing["ids"]:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        return get_pdf_info(document_id)

    except FileNotFoundError:

        raise HTTPException(
            status_code=404,
            detail=(
                "Original PDF unavailable. "
                "Upload the PDF again to restore it."
            )
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid document ID."
        )



@app.get(
    "/api/documents/{document_id}/pages/{page_number}",
    responses={
        200: {
            "content": {
                "image/png": {}
            }
        }
    },
    response_class=Response
)
def document_page(
    document_id: str,
    page_number: int,
    scale: float = Query(
        default=1.5,
        ge=0.5,
        le=2.5
    )
):

    try:

        collection = get_collection()

        existing = collection.get(
            where={"document_id": document_id},
            include=[]
        )

        if not existing["ids"]:

            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        image_bytes = render_pdf_page(
            document_id,
            page_number,
            scale
        )

        return Response(
            content=image_bytes,
            media_type="image/png",
            headers={
                "Cache-Control": "no-store"
            }
        )

    except FileNotFoundError:

        raise HTTPException(
            status_code=404,
            detail=(
                "Original PDF unavailable. "
                "Upload the PDF again to restore it."
            )
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )



@app.get(
    "/api/conversations",
    response_model=ConversationListResponse
)
def get_conversations():

    conversations = repo.list_conversations()

    return {
        "conversations": conversations
    }



@app.get(
    "/api/conversations/{conversation_id}",
    response_model=ConversationDetailResponse
)
def get_conversation_detail(conversation_id: str):

    conversation = repo.get_conversation(
        conversation_id
    )

    if conversation is None:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    messages = repo.get_messages(
        conversation_id
    )

    return {
        **conversation,
        "messages": messages
    }



@app.patch(
    "/api/conversations/{conversation_id}",
    response_model=ConversationRenameResponse
)
def rename_conversation(
    conversation_id: str,
    request: ConversationRenameRequest
):

    title = request.title.strip()

    if not title:

        raise HTTPException(
            status_code=400,
            detail="Title cannot be empty."
        )

    updated = repo.rename_conversation(
        conversation_id,
        title
    )

    if not updated:

        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return {
        "id": conversation_id,
        "title": title,
        "status": "updated"
    }
