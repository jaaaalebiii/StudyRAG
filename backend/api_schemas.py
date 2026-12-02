
from pydantic import BaseModel
from typing import Literal
from pydantic import Field

from backend.config import MAX_QUESTION_LENGTH


class DocumentResponse(BaseModel):

    document_id: str
    document_name: str
    chunk_count: int
    readable_pages: int


class DocumentListResponse(BaseModel):

    total_documents: int
    total_chunks: int
    documents: list[DocumentResponse]


class SessionResponse(BaseModel):

    session_id: str


class SessionDeleteResponse(BaseModel):

    status: str
    session_id: str
    
    
    
class ChatRequest(BaseModel):

    session_id: str = Field(min_length=1)

    question: str = Field(
        min_length=1,
        max_length=MAX_QUESTION_LENGTH
    )


class CitationResponse(BaseModel):

    source_id: str
    chunk_id: str
    document_id: str
    document_name: str
    page: int
    text: str


class SectionResponse(BaseModel):

    text: str
    citations: list[CitationResponse]


class ChatResponse(BaseModel):

    status: Literal["answered", "abstained"]

    question: str
    standalone_query: str
    answer: str

    reason: str | None = None

    sections: list[SectionResponse]



class DocumentSelectionRequest(BaseModel):

    document_id: str | None = None


class DocumentSelectionResponse(BaseModel):

    session_id: str
    document_id: str | None
    status: str


class DocumentUploadResponse(BaseModel):

    status: str
    document_id: str
    document_name: str
    total_chunks: int
    new_chunks: int


class DocumentDeleteResponse(BaseModel):

    status: str
    document_id: str
    deleted_chunks: int



class ConversationSummary(BaseModel):

    id: str
    title: str
    document_id: str | None

    created_at: str
    updated_at: str

    message_count: int


class ConversationListResponse(BaseModel):

    conversations: list[ConversationSummary]


class SavedMessage(BaseModel):

    id: int
    conversation_id: str

    role: Literal["user", "assistant"]

    content: str
    result: ChatResponse | None = None

    created_at: str


class ConversationDetailResponse(BaseModel):

    id: str
    title: str
    document_id: str | None

    created_at: str
    updated_at: str

    messages: list[SavedMessage]


class ConversationRenameRequest(BaseModel):

    title: str = Field(
        min_length=1,
        max_length=100
    )


class ConversationRenameResponse(BaseModel):

    id: str
    title: str
    status: str
