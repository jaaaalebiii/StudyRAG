
import type {
  DocumentListResponse,
  SessionResponse,
  ChatResponse,
} from "./types";

import type {
  ConversationListResponse,
  ConversationDetail,
} from "./types";

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(
    `${API_BASE_URL}${path}`,
    options
  );

  if (!response.ok) {
    const error = await response.json().catch(() => null);

    throw new Error(
      typeof error?.detail === "string"
        ? error.detail
        : `Request failed: ${response.status}`
    );
  }

  return response.json();
}

export function getDocuments() {
  return request<DocumentListResponse>(
    "/api/documents"
  );
}

export function createSession() {
  return request<SessionResponse>(
    "/api/sessions",
    {
      method: "POST",
    }
  );
}

export function sendMessage(
  sessionId: string,
  question: string
) {
  return request<ChatResponse>(
    "/api/chat",
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        session_id: sessionId,
        question,
      }),
    }
  );
}

export function deleteSession(
  sessionId: string
) {
  return request<{
    status: string;
    session_id: string;
  }>(
    `/api/sessions/${encodeURIComponent(sessionId)}`,
    {
      method: "DELETE",
    }
  );
}



export function uploadDocument(file: File) {
  const formData = new FormData();

  formData.append("file", file);

  return request<{
    status: "indexed" | "already_indexed";
    document_id: string;
    document_name: string;
    total_chunks: number;
    new_chunks: number;
  }>("/api/documents/upload", {
    method: "POST",
    body: formData,
  });
}


export function deleteDocument(documentId: string) {
  return request<{
    status: string;
    document_id: string;
    deleted_chunks: number;
  }>(
    `/api/documents/${encodeURIComponent(documentId)}`,
    {
      method: "DELETE",
    }
  );
}


export function selectDocument(
  sessionId: string,
  documentId: string | null
) {
  return request<{
    session_id: string;
    document_id: string | null;
    status: string;
  }>(
    `/api/sessions/${encodeURIComponent(sessionId)}/document`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        document_id: documentId,
      }),
    }
  );
}




export function getDocumentInfo(documentId: string) {
  return request<{
    document_id: string;
    total_pages: number;
  }>(
    `/api/documents/${encodeURIComponent(documentId)}/info`
  );
}


export function getPageUrl(
  documentId: string,
  page: number,
  scale = 1.5
) {
  return (
    `${API_BASE_URL}/api/documents/` +
    `${encodeURIComponent(documentId)}` +
    `/pages/${page}?scale=${scale}`
  );
}



export function getConversations() {
  return request<ConversationListResponse>(
    "/api/conversations"
  );
}


export function getConversation(
  conversationId: string
) {
  return request<ConversationDetail>(
    `/api/conversations/${encodeURIComponent(conversationId)}`
  );
}


export function renameConversation(
  conversationId: string,
  title: string
) {
  return request<{
    id: string;
    title: string;
    status: string;
  }>(
    `/api/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ title }),
    }
  );
}
