
import { useRef, useState } from "react";

import {
  CloudUpload,
  LoaderCircle,
} from "lucide-react";

interface Props {
  uploading: boolean;
  disabled: boolean;
  onUpload: (file: File) => void;
}

export default function FileUpload({
  uploading,
  disabled,
  onUpload,
}: Props) {
  const inputRef = useRef<HTMLInputElement>(null);

  const [dragging, setDragging] = useState(false);

  function handleFile(file?: File) {
    if (!file || disabled || uploading) return;

    onUpload(file);
  }

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault();

        if (!disabled && !uploading) {
          setDragging(true);
        }
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();

        setDragging(false);

        handleFile(event.dataTransfer.files[0]);
      }}
      className={`rounded-xl border border-dashed
                  p-4 text-center transition ${
        dragging
          ? "border-highlight bg-raised"
          : "border-line bg-background"
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,application/pdf"
        className="hidden"
        disabled={disabled || uploading}
        onChange={(event) => {
          handleFile(event.target.files?.[0]);

          event.target.value = "";
        }}
      />

      <button
        type="button"
        disabled={disabled || uploading}
        onClick={() => inputRef.current?.click()}
        className="flex w-full flex-col
                   items-center gap-2"
      >
        {uploading ? (
          <LoaderCircle
            size={27}
            className="animate-spin text-accent"
          />
        ) : (
          <CloudUpload
            size={27}
            className="text-accent"
          />
        )}

        <span className="text-sm font-medium">
          {uploading
            ? "Indexing document..."
            : "Upload PDF"}
        </span>

        <span className="text-xs text-muted">
          {uploading
            ? "Generating embeddings"
            : "Drag and drop or browse"}
        </span>

        <span className="text-[11px] text-muted">
          Maximum 20 MiB
        </span>
      </button>
    </div>
  );
}
