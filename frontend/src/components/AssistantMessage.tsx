
import Markdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

import { ExternalLink } from "lucide-react";

import type { Citation } from "../types";
import {
  FileText,
  ChevronDown,
  Info,
} from "lucide-react";

import "katex/dist/katex.min.css";

import type { ChatResponse } from "../types";

interface Props {
  result: ChatResponse;
  onOpenSource: (citation: Citation) => void;
}

function normalizeMath(text: string) {
  return text
    .replace(/\\\[/g, "$$")
    .replace(/\\\]/g, "$$")
    .replace(/\\\(/g, "$")
    .replace(/\\\)/g, "$");
}

export default function AssistantMessage({
  result,
  onOpenSource,
}: Props) {
  if (result.status === "abstained") {
    return (
      <div className="rounded-xl border
                      border-amber-500/20
                      bg-amber-500/5 p-4">

        <div className="flex items-start gap-3">
          <Info
            size={20}
            className="shrink-0 text-amber-400"
          />
          <p className="text-sm leading-6">
            {result.answer}
          </p>
        </div>

        {result.reason && (
          <details className="mt-3 text-sm text-muted">
            <summary className="cursor-pointer">
              View explanation
            </summary>

            <p className="mt-2">
              {result.reason}
            </p>
          </details>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {result.sections.map((section, index) => (
        <section key={index}>

          <div className="markdown-content">
            <Markdown
              remarkPlugins={[remarkMath]}
              rehypePlugins={[rehypeKatex]}
              disallowedElements={["a", "img"]}
              unwrapDisallowed
            >
              {normalizeMath(section.text)}
            </Markdown>
          </div>

          <div className="mt-3 space-y-2">

            {section.citations.map((citation) => (
              <details
                key={citation.source_id}
                className="group overflow-hidden
                           rounded-lg border
                           border-line bg-surface"
              >
                <summary className="flex cursor-pointer
                                    list-none items-center
                                    gap-2 px-3 py-2.5
                                    text-xs text-accent">

                  <FileText
                    size={14}
                    className="shrink-0"
                  />

                  <span className="min-w-0 flex-1 truncate">
                    {citation.document_name}
                    {" · Page "}
                    {citation.page}
                  </span>

                  <ChevronDown
                    size={14}
                    className="shrink-0 transition
                               group-open:rotate-180"
                  />

                </summary>

                <pre className="max-h-64 overflow-auto
                                whitespace-pre-wrap
                                break-words border-t
                                border-line p-4
                                font-sans text-xs
                                leading-6 text-muted">
                  {citation.text}
                </pre>

<div className="border-t border-line p-3">

  <button
    type="button"
    onClick={() => onOpenSource(citation)}
    className="flex items-center gap-2
               rounded-lg bg-raised
               px-3 py-2 text-xs font-medium
               text-accent transition
               hover:text-highlight"
  >
    <ExternalLink size={14} />
    View original PDF page
  </button>

</div>


              </details>
            ))}

          </div>
        </section>
      ))}

      {result.question !== result.standalone_query && (
        <details className="text-xs text-muted">
          <summary className="cursor-pointer">
            Contextual query
          </summary>
          <p className="mt-2">
            {result.standalone_query}
          </p>
        </details>
      )}

    </div>
  );
}
