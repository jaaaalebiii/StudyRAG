
import { ArrowUp, LoaderCircle } from "lucide-react";

interface Props {
  question: string;
  loading: boolean;
  disabled: boolean;
  onChange: (value: string) => void;
  onSend: () => void;
}

export default function ChatInput({
  question,
  loading,
  disabled,
  onChange,
  onSend,
}: Props) {
  return (
    <div className="shrink-0 bg-background px-4
                    pb-4 pt-3 md:px-8">

      <form
        onSubmit={(event) => {
          event.preventDefault();

          if (!loading && !disabled && question.trim()) {
            onSend();
          }
        }}
        className="mx-auto max-w-3xl rounded-2xl
                   border border-line bg-surface
                   p-4 transition
                   focus-within:border-highlight"
      >
        <textarea
          aria-label="Your question"
          rows={2}
          maxLength={5000}
          value={question}
          disabled={loading || disabled}
          placeholder="Ask anything from your study materials..."
          onChange={(event) =>
            onChange(event.target.value)
          }
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();

              if (
                question.trim() &&
                !loading &&
                !disabled
              ) {
                onSend();
              }
            }
          }}
          className="w-full resize-none bg-transparent
                     text-sm leading-6 outline-none
                     placeholder:text-muted"
        />

        <div className="mt-2 flex items-center
                        justify-between">

          <p className="text-xs text-muted">
            Shift + Enter for a new line
          </p>

          <button
            type="submit"
            aria-label="Send question"
            disabled={
              loading ||
              disabled ||
              !question.trim()
            }
            className="flex h-10 w-10 items-center
                       justify-center rounded-xl
                       bg-accent text-background transition
                       enabled:hover:bg-highlight
                       disabled:bg-raised disabled:text-muted
                       disabled:opacity-100"
          >
            {loading ? (
              <LoaderCircle
                size={20}
                className="animate-spin"
              />
            ) : (
              <ArrowUp size={21} />
            )}
          </button>

        </div>
      </form>

      <p className="mx-auto mt-3 max-w-3xl
                    text-center text-xs text-muted">
        Answers grounded in your study materials.
        Verify important information.
      </p>

    </div>
  );
}
