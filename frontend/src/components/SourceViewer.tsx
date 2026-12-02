
import { useEffect, useState } from "react";

import {
  X,
  FileText,
  ChevronLeft,
  ChevronRight,
  ZoomIn,
  ZoomOut,
  ExternalLink,
  LoaderCircle,
  AlertCircle,
} from "lucide-react";

import {
  getDocumentInfo,
  getPageUrl,
} from "../api";

import type { SourceViewerState } from "../types";

interface Props {
  source: SourceViewerState;
  onClose: () => void;
}

export default function SourceViewer({
  source,
  onClose,
}: Props) {
  const [page, setPage] = useState(source.page);

  const [totalPages, setTotalPages] =
    useState<number | null>(null);

  const [zoom, setZoom] = useState(100);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const [imageError, setImageError] =
    useState(false);

  useEffect(() => {
    let active = true;

    getDocumentInfo(source.documentId)
      .then((data) => {
        if (active) {
          setTotalPages(data.total_pages);
        }
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load PDF information."
          );
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, [source.documentId]);

  const pageUrl = getPageUrl(
    source.documentId,
    page,
    2
  );

  function changePage(nextPage: number) {
    if (
      nextPage < 1 ||
      totalPages === null ||
      nextPage > totalPages
    ) {
      return;
    }

    setImageError(false);
    setPage(nextPage);
  }

  return (
    <aside className="fixed inset-0 z-50 flex
                      min-w-0 flex-col bg-sidebar
                      md:static md:z-auto md:w-[42%]
                      md:shrink-0 md:border-l
                      md:border-line">

      {/* Header */}

      <header className="flex h-16 shrink-0
                         items-center justify-between
                         border-b border-line px-4">

        <div className="flex min-w-0 items-center gap-3">

          <FileText
            size={20}
            className="shrink-0 text-accent"
          />

          <div className="min-w-0">

            <h2 className="text-sm font-semibold">
              Source viewer
            </h2>

            <p
              title={source.documentName}
              className="truncate text-xs text-muted"
            >
              {source.documentName}
            </p>

          </div>
        </div>

        <button
          onClick={onClose}
          aria-label="Close source viewer"
          className="rounded-lg p-2 text-muted
                     enabled:hover:bg-raised hover:text-foreground"
        >
          <X size={20} />
        </button>

      </header>

      {/* PDF page area */}

      <div className="min-h-0 flex-1
                      overflow-auto bg-background p-4">

        {loading ? (

          <div className="flex h-full items-center
                          justify-center gap-3
                          text-sm text-muted">

            <LoaderCircle
              size={22}
              className="animate-spin text-accent"
            />

            Loading original document...

          </div>

        ) : error ? (

          <div className="rounded-xl border
                          border-red-500/20
                          bg-red-500/5 p-4">

            <AlertCircle
              size={22}
              className="mb-3 text-red-400"
            />

            <p className="text-sm text-red-300">
              {error}
            </p>

          </div>

        ) : imageError ? (

          <div className="rounded-xl border
                          border-line p-4">

            <p className="text-sm text-muted">
              Unable to render this page.
              Try another page or restore the PDF.
            </p>

          </div>

        ) : (

          <div
            className="mx-auto"
            style={{
              width: `${zoom}%`,
            }}
          >

            <img
              key={pageUrl}
              src={pageUrl}
              alt={`Page ${page} of ${source.documentName}`}
              onError={() => setImageError(true)}
              className="w-full rounded-md bg-white
                         shadow-lg"
            />

          </div>

        )}

      </div>

      {/* Page navigation */}

      <div className="shrink-0 border-t
                      border-line p-4">

        <div className="flex items-center
                        justify-between gap-3">

          <button
            onClick={() => changePage(page - 1)}
            disabled={loading || !!error || page <= 1}
            aria-label="Previous page"
            className="rounded-lg border border-line
                       p-2 enabled:hover:bg-raised"
          >
            <ChevronLeft size={19} />
          </button>

          <span className="text-sm text-muted">
            Page {page} / {totalPages ?? "—"}
          </span>

          <button
            onClick={() => changePage(page + 1)}
            disabled={
              loading ||
              !!error ||
              totalPages === null ||
              page >= totalPages
            }
            aria-label="Next page"
            className="rounded-lg border border-line
                       p-2 enabled:hover:bg-raised"
          >
            <ChevronRight size={19} />
          </button>

        </div>

        {/* Zoom controls */}

        <div className="mt-4 flex items-center
                        justify-center gap-3">

          <button
            onClick={() =>
              setZoom((previous) =>
                Math.max(50, previous - 25)
              )
            }
            disabled={zoom <= 50 || !!error}
            aria-label="Zoom out"
            className="rounded-lg p-2 text-muted
                       enabled:hover:bg-raised"
          >
            <ZoomOut size={18} />
          </button>

          <button
            onClick={() => setZoom(100)}
            className="min-w-14 text-sm text-muted"
            title="Reset zoom"
          >
            {zoom}%
          </button>

          <button
            onClick={() =>
              setZoom((previous) =>
                Math.min(250, previous + 25)
              )
            }
            disabled={zoom >= 250 || !!error}
            aria-label="Zoom in"
            className="rounded-lg p-2 text-muted
                       enabled:hover:bg-raised"
          >
            <ZoomIn size={18} />
          </button>

          {!loading && !error && (
            <a
              href={pageUrl}
              target="_blank"
              rel="noopener noreferrer"
              title="Open page in a new tab"
              aria-label="Open page in a new tab"
              className="rounded-lg p-2 text-muted
                         enabled:hover:bg-raised"
            >
              <ExternalLink size={18} />
            </a>
          )}

        </div>

      </div>

    </aside>
  );
}
