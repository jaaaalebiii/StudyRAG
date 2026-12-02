
import {
  useState,
  useEffect,
  useRef,
} from "react";

import {
  getConversations,
  getConversation,
  renameConversation,
} from "./api";

import type {
  ConversationSummary,
} from "./types";

import SourceViewer from "./components/SourceViewer";

import type {
  Citation,
  SourceViewerState,
} from "./types";
import {
  GraduationCap,
  ShieldCheck,
  UserRound,
  AlertCircle,
  LoaderCircle,
  Plus,
  LibraryBig,
} from "lucide-react";

import {
  getDocuments,
  createSession,
  sendMessage,
  deleteSession,
  uploadDocument,
  deleteDocument,
  selectDocument,
} from "./api";

import type {
  DocumentListResponse,
  ChatMessage,
} from "./types";

import Sidebar from "./components/Sidebar";
import WelcomeScreen from "./components/WelcomeScreen";
import ChatInput from "./components/ChatInput";
import AssistantMessage from "./components/AssistantMessage";


function App() {
  const [conversations, setConversations] =
  useState<ConversationSummary[]>([]);
  const [activeSource, setActiveSource] =
  useState<SourceViewerState | null>(null);
  const [uploading, setUploading] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [selectedDocument, setSelectedDocument] =
  useState<string | null>(null);

  const [notice, setNotice] = useState("");
  const [library, setLibrary] =
    useState<DocumentListResponse | null>(null);

  const [sessionId, setSessionId] =
    useState<string | null>(null);

  const [question, setQuestion] = useState("");

  const [messages, setMessages] =
    useState<ChatMessage[]>([]);

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const chatScrollRef = useRef<HTMLDivElement>(null);

  const selectedDocumentMissing =
  library !== null &&
  selectedDocument !== null &&
  !library.documents.some(
    (document) =>
      document.document_id === selectedDocument
  );


useEffect(() => {
  let active = true;

  getConversations()
    .then((data) => {
      if (active) {
        setConversations(data.conversations);
      }
    })
    .catch((err) => {
      if (active) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load conversations."
        );
      }
    });

  return () => {
    active = false;
  };
}, []);


  useEffect(() => {
    let active = true;

    getDocuments()
      .then((data) => {
        if (active) {
          setLibrary(data);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err.message);
        }
      });

    return () => {
      active = false;
    };
  }, []);
useEffect(() => {
  const container = chatScrollRef.current;

  if (container) {
    container.scrollTop = container.scrollHeight;
  }
}, [messages, loading, sessionId]);

  async function handleSend() {
    const trimmedQuestion = question.trim();

    if (
      !trimmedQuestion ||
      loading ||
      uploading||
      !library?.total_documents
    ) {
      return;
    }
    if (selectedDocumentMissing) {
  setError(
    "The original document is no longer available. " +
    "Reupload it or start a new conversation."
  );

  return;
}

    setLoading(true);
    setError("");
    setQuestion("");

    const userMessageId = crypto.randomUUID();

    setMessages((previous) => [
      ...previous,
      {
        id: userMessageId,
        role: "user",
        content: trimmedQuestion,
      },
    ]);
    try {
      let currentSession = sessionId;

      if (!currentSession) {
  const session = await createSession();

  currentSession = session.session_id;

  try {
    if (selectedDocument !== null) {
      await selectDocument(
        currentSession,
        selectedDocument
      );
    }
  } catch (err) {
    await deleteSession(currentSession).catch(
      console.warn
    );

    throw err;
  }

  setSessionId(currentSession);
}

      const result = await sendMessage(
        currentSession,
        trimmedQuestion
      );

      setMessages((previous) => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          result,
        },
      ]);

      await refreshConversations().catch((err) => {
        console.warn("Unable to refresh conversation history:", err);
      });

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );

      setMessages((previous) =>
        previous.filter(
          (message) =>
            message.id !== userMessageId
        )
      );

      setQuestion(trimmedQuestion);

    } finally {
      setLoading(false);
    }
  }

  async function handleNewChat() {
  if (loading || uploading) return;

  setSessionId(null);
  setMessages([]);
  setQuestion("");
  setError("");
  setNotice("");
  setActiveSource(null);
  setSidebarOpen(false);
}


async function refreshLibrary() {
  const data = await getDocuments();

  setLibrary(data);
}


async function handleUpload(file: File) {
  if (loading || uploading) return;

  setError("");
  setNotice("");

  if (!file.name.toLowerCase().endsWith(".pdf")) {
    setError("Only PDF files are supported.");
    return;
  }

  if (file.size > 20 * 1024 * 1024) {
    setError("PDF must be smaller than 20 MiB.");
    return;
  }

  setUploading(true);

  try {
    const result = await uploadDocument(file);

    if (result.status === "already_indexed") {
      setNotice(
        `${file.name} is already in your library.`
      );
    } else {
      setNotice(
        `Indexed ${file.name}: ` +
        `${result.new_chunks} new chunks.`
      );
    }

    await refreshLibrary();

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Document upload failed."
    );

  } finally {
    setUploading(false);
  }
}


async function handleDelete(documentId: string) {
  if (loading || uploading) return;

  const document = library?.documents.find(
    (item) => item.document_id === documentId
  );

  if (!document) return;

  const confirmed = window.confirm(
    `Delete "${document.document_name}" from your library?\n\n` +
    "Your saved conversations will be preserved."
  );

  if (!confirmed) return;

  setLoading(true);
  setError("");
  setNotice("");

  try {
    const result = await deleteDocument(documentId);

    if (activeSource?.documentId === documentId) {
      setActiveSource(null);
    }

    await refreshLibrary();

    setNotice(
      `Removed ${result.deleted_chunks} indexed chunks.`
    );

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Document deletion failed."
    );

  } finally {
    setLoading(false);
  }
}


async function handleDocumentSelection(
  documentId: string | null
) {
  if (
    loading ||
    uploading ||
    selectedDocument === documentId
  ) {
    return;
  }

  if (
    messages.length > 0 &&
    !window.confirm(
      "Changing the search scope will start a new chat. Continue?"
    )
  ) {
    return;
  }

  setLoading(true);
  setError("");
  setNotice("");

  try {
    

    setSelectedDocument(documentId);
    setSessionId(null);
    setMessages([]);
    setQuestion("");
    setActiveSource(null);

    setNotice("Search scope updated.");

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Unable to change search scope."
    );

  } finally {
    setLoading(false);
  }
}
function handleOpenSource(citation: Citation) {
  setActiveSource({
    documentId: citation.document_id,
    documentName: citation.document_name,
    page: citation.page,
  });
}


async function refreshConversations() {
  const data = await getConversations();

  setConversations(data.conversations);
}


async function handleOpenConversation(
  conversationId: string
) {
  if (
    loading ||
    uploading ||
    sessionId === conversationId
  ) {
    return;
  }

  setLoading(true);
  setError("");
  setNotice("");

  try {
    const conversation = await getConversation(
      conversationId
    );

    const restoredMessages: ChatMessage[] = [];

    for (const message of conversation.messages) {
      if (message.role === "user") {
        restoredMessages.push({
          id: String(message.id),
          role: "user",
          content: message.content,
        });
      } else if (message.result) {
        restoredMessages.push({
          id: String(message.id),
          role: "assistant",
          result: message.result,
        });
      }
    }

    setSessionId(conversation.id);

    setSelectedDocument(
      conversation.document_id
    );

    setMessages(restoredMessages);
    setQuestion("");
    setActiveSource(null);
    setSidebarOpen(false);

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Unable to open conversation."
    );

  } finally {
    setLoading(false);
  }
}


async function handleRenameConversation(
  conversationId: string,
  currentTitle: string
) {
  if (loading || uploading) return;

  const newTitle = window.prompt(
    "Enter a new conversation title:",
    currentTitle
  );

  if (newTitle === null) return;

  const title = newTitle.trim();

  if (!title || title.length > 100) {
    setError(
      "Title must contain 1 to 100 characters."
    );

    return;
  }

  setLoading(true);
  setError("");

  try {
    await renameConversation(
      conversationId,
      title
    );

    await refreshConversations();

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Unable to rename conversation."
    );

  } finally {
    setLoading(false);
  }
}


async function handleDeleteConversation(
  conversationId: string
) {
  if (loading || uploading) return;

  const confirmed = window.confirm(
    "Permanently delete this conversation?"
  );

  if (!confirmed) return;

  setLoading(true);
  setError("");
  setNotice("");

  try {
    await deleteSession(conversationId);

    if (sessionId === conversationId) {
      setSessionId(null);
      setMessages([]);
      setQuestion("");
      setActiveSource(null);
      setSelectedDocument(null);
    }

    await refreshConversations();

    setNotice("Conversation deleted.");

  } catch (err) {
    setError(
      err instanceof Error
        ? err.message
        : "Unable to delete conversation."
    );

  } finally {
    setLoading(false);
  }
}



  return (
    <div className="flex h-dvh overflow-hidden
                    bg-background text-foreground">

      
<Sidebar
  library={library}
  open={sidebarOpen}
  onClose={() => setSidebarOpen(false)}
  loading={loading}
  uploading={uploading}
  selectedDocument={selectedDocument}
  onNewChat={handleNewChat}
  onUpload={handleUpload}
  onDelete={handleDelete}
  onSelectDocument={handleDocumentSelection}
  conversations={conversations}
  activeSessionId={sessionId}
  onOpenConversation={handleOpenConversation}
  onRenameConversation={handleRenameConversation}
  onDeleteConversation={handleDeleteConversation}
/>


      <main className={`${sidebarOpen ? "hidden md:flex" : "flex"}
                 h-full min-h-0 min-w-0 flex-1 flex-col overflow-hidden`}>

        {/* Header */}

        <header className="flex h-16 shrink-0
                           items-center justify-between
                           border-b border-line
                           px-5 md:px-8">

          <div className="flex min-w-0 items-center gap-3">

            <button
              type="button"
              aria-label="Open documents and conversations"
              aria-controls="workspace-sidebar"
              aria-expanded={sidebarOpen}
              onClick={() => setSidebarOpen(true)}
              className="shrink-0 rounded-lg p-2 text-accent hover:bg-surface md:hidden"
            >
              <LibraryBig size={24} />
            </button>

            <h2 className="truncate text-sm font-medium">
  {
    conversations.find(
      (conversation) =>
        conversation.id === sessionId
    )?.title ?? "Study workspace"
  }
</h2>

            <button
              onClick={handleNewChat}
              disabled={loading}
              aria-label="New chat"
              className="shrink-0 rounded-lg p-2
                         hover:bg-surface md:hidden"
            >
              <Plus size={18} />
            </button>

          </div>

          <div className="ml-3 flex shrink-0 items-center gap-2
                          text-xs text-muted">

            <ShieldCheck
              size={17}
              className="text-accent"
            />

            Grounded AI

          </div>

        </header>

        {/* Scrollable conversation */}

        <div
  ref={chatScrollRef}
  className="min-h-0 flex-1 overflow-y-auto
             overscroll-contain"
>

          {messages.length === 0 ? (

            <WelcomeScreen
              onPromptSelect={setQuestion}
            />

          ) : (

            <div className="mx-auto max-w-3xl
                            space-y-8 px-5 py-8">

              {messages.map((message) => (
                <article
                  key={message.id}
                  className={`flex gap-3 ${
                    message.role === "user"
                      ? "justify-end"
                      : "justify-start"
                  }`}
                >

                  {message.role === "user" ? (
                    <>
                      <div className="max-w-[85%]
                                      whitespace-pre-wrap
                                      break-words
                                      rounded-2xl
                                      rounded-tr-sm
                                      border border-line
                                      bg-raised px-5 py-3
                                      text-sm leading-6">
                        {message.content}
                      </div>

                      <div className="flex h-9 w-9
                                      shrink-0 items-center
                                      justify-center
                                      rounded-xl bg-raised">
                        <UserRound size={18} />
                      </div>
                    </>
                  ) : (
                    <>
                      <div className="flex h-9 w-9
                                      shrink-0 items-center
                                      justify-center
                                      rounded-xl bg-raised">
                        <GraduationCap
                          size={21}
                          className="text-accent"
                        />
                      </div>

                      <div className="min-w-0 flex-1">

                        <p className="mb-3 text-sm
                                      font-semibold">
                          StudyRAG
                        </p>

                        <AssistantMessage
  result={message.result}
  onOpenSource={handleOpenSource}
/>

                      </div>
                    </>
                  )}

                </article>
              ))}

              {loading && (
                <div className="flex items-center
                                gap-3 text-sm text-muted">
                  <LoaderCircle
                    size={20}
                    className="animate-spin text-accent"
                  />
                  Searching your study materials...
                </div>
              )}

              

            </div>

          )}
        </div>

        {/* Error feedback */}

        {error && (
          <div className="mx-auto flex w-full
                          max-w-3xl items-start
                          gap-2 px-5 py-2
                          text-sm text-red-400">

            <AlertCircle
              size={18}
              className="shrink-0"
            />

            {error}

          </div>
        )}

        {/* Chat input */}
{notice && (
  <div className="mx-auto flex w-full max-w-3xl
                  items-center justify-between
                  gap-3 px-5 py-2
                  text-sm text-emerald-400">

    <span>{notice}</span>

    <button
      onClick={() => setNotice("")}
      className="rounded-lg px-2 py-1
                 text-xs text-muted
                 hover:bg-surface"
    >
      Dismiss
    </button>

  </div>
)}

{selectedDocumentMissing && (
  <div className="mx-auto mb-3 w-full max-w-3xl px-5">

    <div className="rounded-xl border
                    border-amber-500/30
                    bg-amber-500/5 p-4">

      <div className="flex items-center gap-2
                      text-sm font-medium
                      text-amber-300">

        <AlertCircle size={17} />

        Original document unavailable

      </div>

      <p className="mt-2 text-xs leading-relaxed
                    text-muted">

        This conversation references a PDF that
        is no longer in your library. Your saved
        messages are still available.

        Reupload the original PDF to continue
        this conversation, or start a new chat.

      </p>

      <button
        onClick={() => {
          handleNewChat();
          setSelectedDocument(null);
        }}
        disabled={loading || uploading}
        className="mt-3 rounded-lg border
                   border-line px-3 py-2
                   text-xs hover:bg-surface"
      >

        Start a new chat

      </button>

    </div>

  </div>
)}

        <ChatInput
  question={question}
  loading={loading}
  disabled={
    uploading ||
    !library?.total_documents ||
    selectedDocumentMissing
  }
  onChange={setQuestion}
  onSend={handleSend}
/>

      </main>

{activeSource && (
  <SourceViewer
    key={
      `${activeSource.documentId}-${activeSource.page}`
    }
    source={activeSource}
    onClose={() => setActiveSource(null)}
  />
)}

    </div>
  );
}

export default App;
