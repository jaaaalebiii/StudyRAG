
import {
  MessageSquare,
  Pencil,
  Trash2,
  History,
} from "lucide-react";

import type {
  ConversationSummary,
} from "../types";

interface Props {
  conversations: ConversationSummary[];
  activeSessionId: string | null;
  disabled: boolean;
  onOpen: (id: string) => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
}

export default function ConversationHistory({
  conversations,
  activeSessionId,
  disabled,
  onOpen,
  onRename,
  onDelete,
}: Props) {
  return (
    <section className="mt-6">

      <div className="mb-3 flex items-center gap-2
                      text-xs font-semibold
                      tracking-wider text-muted">

        <History size={15} />
        RECENT CONVERSATIONS

      </div>

      {conversations.length === 0 && (
        <p className="px-2 py-3 text-xs text-muted">
          Your saved conversations will appear here.
        </p>
      )}

      <div className="max-h-52 space-y-1
                      overflow-y-auto">

        {conversations.map((conversation) => (
          <div
            key={conversation.id}
            className={`group flex items-center gap-1
                        rounded-lg border p-1 transition ${
              activeSessionId === conversation.id
                ? "border-accent/40 bg-raised"
                : "border-transparent hover:bg-raised"
            }`}
          >

            <button
              type="button"
              disabled={disabled}
              onClick={() => onOpen(conversation.id)}
              className="flex min-w-0 flex-1
                         items-center gap-2
                         px-2 py-2 text-left"
            >

              <MessageSquare
                size={15}
                className="shrink-0 text-accent"
              />

              <div className="min-w-0">

                <p
                  title={conversation.title}
                  className="truncate text-sm"
                >
                  {conversation.title}
                </p>

                <p className="mt-1 text-[10px]
                              text-muted">
                  {conversation.message_count} messages
                </p>

              </div>

            </button>

            <button
              disabled={disabled}
              title="Rename conversation"
              aria-label="Rename conversation"
              onClick={() =>
                onRename(
                  conversation.id,
                  conversation.title
                )
              }
              className="rounded-md p-1.5
                         text-muted hover:bg-raised
                         hover:text-foreground"
            >
              <Pencil size={13} />
            </button>

            <button
              disabled={disabled}
              title="Delete conversation"
              aria-label="Delete conversation"
              onClick={() =>
                onDelete(conversation.id)
              }
              className="rounded-md p-1.5
                         text-muted
                         hover:bg-red-500/10
                         hover:text-red-400"
            >
              <Trash2 size={13} />
            </button>

          </div>
        ))}

      </div>
    </section>
  );
}
