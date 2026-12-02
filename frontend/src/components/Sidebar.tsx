
import {
  GraduationCap,
  Plus,
  FileText,
  LibraryBig,
  Database,
  Trash2,
  X,
} from "lucide-react";

import ConversationHistory from "./ConversationHistory";

import type {
  ConversationSummary,
} from "../types";

import FileUpload from "./FileUpload";

import type {
  DocumentListResponse,
} from "../types";

interface Props {
  library: DocumentListResponse | null;
  loading: boolean;
  uploading: boolean;
  open: boolean;
  onClose: () => void;
  selectedDocument: string | null;
  onNewChat: () => void;
  onUpload: (file: File) => void;
  onDelete: (documentId: string) => void;
  onSelectDocument: (documentId: string | null) => void;
  conversations: ConversationSummary[];
activeSessionId: string | null;
onOpenConversation: (id: string) => void;
onRenameConversation: (id: string, title: string) => void;
onDeleteConversation: (id: string) => void;
}

export default function Sidebar({
  library,
  loading,
  uploading,
  open,
  onClose,
  selectedDocument,
  onNewChat,
  onUpload,
  onDelete,
  onSelectDocument,
  conversations,
activeSessionId,
onOpenConversation,
onRenameConversation,
onDeleteConversation,
}: Props) {
  const busy = loading || uploading;

  return (<aside id="workspace-sidebar" aria-label="Documents and conversations"
                  className={`${open ? "block" : "hidden"}
                  h-full min-h-0 w-full shrink-0 overflow-y-auto
                  overscroll-contain border-r border-line
                  bg-sidebar p-5 md:block md:w-72`}>

      {/* Branding */}

      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-accent p-2.5 text-background">
          <GraduationCap size={24} />
        </div>

        <div>
          <h1 className="text-xl font-semibold">
            StudyRAG
          </h1>

          <p className="text-xs text-muted">
            Personal study workspace
          </p>
        </div>
        <button type="button" aria-label="Back to chat" onClick={onClose}
                className="ml-auto rounded-lg p-2 hover:bg-raised md:hidden">
          <X size={20} />
        </button>
      </div>

      {/* New chat */}

      <button
        onClick={onNewChat}
        disabled={busy}
        className="mt-8 flex items-center
                   justify-center gap-2 rounded-xl
                   bg-accent px-4 py-3 font-medium text-background
                   transition enabled:hover:bg-highlight
                   disabled:bg-raised disabled:text-muted
                   disabled:opacity-100"
      >
        <Plus size={19} />
        New chat
      </button>

<ConversationHistory
  conversations={conversations}
  activeSessionId={activeSessionId}
  disabled={busy}
  onOpen={onOpenConversation}
  onRename={onRenameConversation}
  onDelete={onDeleteConversation}
/>


      {/* Upload */}

      <div className="mt-5">
        <FileUpload
          uploading={uploading}
          disabled={busy}
          onUpload={onUpload}
        />
      </div>

      {/* Document library */}
      <h2 className="mt-4 flex items-center gap-2 text-xs font-semibold
                     tracking-wider text-muted">
        <LibraryBig size={15} />
        DOCUMENT LIBRARY
      </h2>

      <div className="mt-4 space-y-2">

        {library?.documents.length === 0 && (
          <p className="text-sm text-muted">
            Upload a PDF to get started.
          </p>
        )}

        {library?.documents.map((document) => (
          <div
            key={document.document_id}
            className={`group flex items-center gap-3
                        rounded-xl border p-3 transition ${
              selectedDocument === document.document_id
                ? "border-accent/50 bg-raised"
                : "border-line bg-background"
            }`}
          >
            <FileText
              size={20}
              className="shrink-0 text-accent"
            />

            <div className="min-w-0 flex-1">
              <p
                title={document.document_name}
                className="truncate text-sm font-medium"
              >
                {document.document_name}
              </p>

              <p className="mt-1 text-xs text-muted">
                {document.readable_pages} pages
                {" · "}
                {document.chunk_count} chunks
              </p>
            </div>

            <button
              disabled={busy}
              title={`Delete ${document.document_name}`}
              aria-label={`Delete ${document.document_name}`}
              onClick={() =>
                onDelete(document.document_id)
              }
              className="shrink-0 rounded-lg p-1.5
                         text-muted transition
                         hover:bg-red-500/10
                         hover:text-red-400"
            >
              <Trash2 size={15} />
            </button>

          </div>
        ))}
      </div>

      {/* Search scope */}

      <div className="mt-5 border-t border-line pt-4">

        <label
          htmlFor="document-scope"
          className="text-xs font-semibold
                     tracking-wider text-muted"
        >
          SEARCH SCOPE
        </label>

        <select
          id="document-scope"
          value={selectedDocument ?? ""}
          disabled={busy}
          onChange={(event) =>
            onSelectDocument(
              event.target.value || null
            )
          }
          className="mt-3 w-full rounded-xl
                     border border-line bg-background
                     px-3 py-2.5 text-sm
                     focus:border-highlight"
        >
          <option value="">
            All documents
          </option>
          {library &&
  selectedDocument !== null &&
  !library.documents.some(
    (document) =>
      document.document_id === selectedDocument
  ) && (
    <option value={selectedDocument}>
      Original document unavailable
    </option>
)}

          {library?.documents.map((document) => (
            <option
              key={document.document_id}
              value={document.document_id}
            >
              {document.document_name}
            </option>
          ))}
        </select>

        <p className="mt-2 text-[11px] text-muted">
          Changing scope starts a new conversation.
        </p>

      </div>

      {/* Footer */}

      <div className="mt-5 border-t border-line pt-4">

        <div className="flex items-center gap-2
                        text-xs text-muted">
          <Database size={15} />

          {library?.total_documents ?? 0} documents
          {" · "}
          {library?.total_chunks ?? 0} chunks
        </div>

        <div className="mt-3 flex items-center gap-2">
          <span
            className={`h-2 w-2 rounded-full ${
              library
                ? "bg-emerald-400"
                : "bg-amber-400"
            }`}
          />

          <span className="text-xs text-muted">
            {library
              ? "Library loaded"
              : "Library not loaded"}
          </span>
        </div>

      </div>

    </aside>
  );
}
