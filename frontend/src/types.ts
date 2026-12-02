
export interface StudyDocument {
  document_id: string;
  document_name: string;
  chunk_count: number;
  readable_pages: number;
}

export interface DocumentListResponse {
  total_documents: number;
  total_chunks: number;
  documents: StudyDocument[];
}



export interface SessionResponse {
  session_id: string;
}

export interface Citation {
  source_id: string;
  chunk_id: string;
  document_id: string;
  document_name: string;
  page: number;
  text: string;
}

export interface AnswerSection {
  text: string;
  citations: Citation[];
}

export interface ChatResponse {
  status: "answered" | "abstained";
  question: string;
  standalone_query: string;
  answer: string;
  reason: string | null;
  sections: AnswerSection[];
}

export type ChatMessage =
  | {
      id: string;
      role: "user";
      content: string;
    }
  | {
      id: string;
      role: "assistant";
      result: ChatResponse;
    };


    export interface SourceViewerState {
  documentId: string;
  documentName: string;
  page: number;
}


export interface ConversationSummary {
  id: string;
  title: string;
  document_id: string | null;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ConversationListResponse {
  conversations: ConversationSummary[];
}

export interface SavedMessage {
  id: number;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  result: ChatResponse | null;
  created_at: string;
}

export interface ConversationDetail {
  id: string;
  title: string;
  document_id: string | null;
  created_at: string;
  updated_at: string;
  messages: SavedMessage[];
}
