# StudyRAG architecture

## System

The React and TypeScript frontend uses Vite, Tailwind CSS, Lucide, React Markdown, and KaTeX through remark-math and rehype-katex. FastAPI runs under Uvicorn and uses Pydantic for API and model schemas, python-dotenv for settings, and python-multipart for uploads. PyMuPDF handles PDF text extraction and page rendering. Chroma stores the document index, and Python's SQLite module stores conversations. The Google Gen AI SDK connects to Gemini. The optional experiment manifest adds rank-bm25, NumPy and Streamlit. The web app uses dense retrieval with Gemini reranking.

```mermaid
flowchart LR
    UI["React browser at 127.0.0.1:5173"] --> API["backend.api:app at 127.0.0.1:8000"]
    API --> PDF["uploaded_documents/ and PyMuPDF"]
    API --> DB["studyrag.db (SQLite conversations)"]
    API --> IDX["chroma_db/ (persistent chunks and embeddings)"]
    API --> AI["Gemini embedding and generation APIs"]
```

The storage labels show the defaults. The backend loads the root .env and resolves relative storage settings against the repository root.

The API uses local host and browser-origin checks. Its write lock is process-local. Run a single worker with one writer per data directory. The lock and origin checks provide no user authentication.

## PDF ingestion

The upload route strips path components from the filename and checks the extension, byte limit and PDF signature before parsing. PyMuPDF extracts text page by page. The processor chunks text within each page using an 800-character window with 150-character overlap by default. It skips blank text pages and rejects PDFs without readable text. A content-derived document ID and page/chunk coordinates provide stable chunk IDs.

```mermaid
flowchart TD
    UP["Multipart PDF upload"] --> CHECK["Check filename, size and PDF signature"]
    CHECK --> TMP["Write temporary PDF"]
    TMP --> EX["Extract page text and form chunks"]
    EX --> FIND["Look up existing chunk IDs in Chroma"]
    FIND --> NEW{"New chunks?"}
    NEW -->|Yes| EMB["Embed all pending batches with Gemini"]
    EMB --> IDX["Upsert chunks, vectors and metadata"]
    IDX --> SAVE["Save original PDF using temporary file replacement"]
    NEW -->|No| SAVE
    SAVE --> DONE["Return indexed or already indexed"]
    IDX -->|Write failure| RB["Attempt cleanup of newly attempted chunk IDs"]
    SAVE -->|Write failure| RB
```

Successful reupload of the same PDF can restore an unavailable original. Chroma and the PDF directory have no shared transaction. The rollback preserves previously indexed chunks where possible and can be incomplete after a cleanup failure or process crash.

## Conversational RAG

A session uses up to five recent turns. The API reloads recent turns and document scope from SQLite when it restores a session. Once a conversation has messages, changing document scope requires a new conversation. A missing scoped document produces an API conflict. The default generation model is `gemini-3.5-flash-lite`. The default embedding model is `gemini-embedding-001`.

```mermaid
flowchart TD
    Q["Question and session ID"] --> MEM["Load scope and recent turns"]
    MEM --> H{"Prior turns?"}
    H -->|Yes| RW["Gemini rewrites a standalone query"]
    H -->|No| RET["Embed query and search scoped Chroma index"]
    RW --> RET
    RET --> HIT{"Any candidates?"}
    HIT -->|No| ABS["Return abstention"]
    HIT -->|Yes| RR["Gemini reranks up to 10 candidates"]
    RR --> MAP["Assign source IDs to up to 5 chunks"]
    MAP --> SUF{"Gemini judges evidence sufficient?"}
    SUF -->|No| ABS
    SUF -->|Yes| GEN["Generate and validate answer sections or abstention"]
    GEN --> SQL["Save completed turn in SQLite"]
    ABS --> SQL
```

The API restores its prior in-memory history if processing or persistence fails. The browser opens citations through the PDF info and PNG page routes. Missing, deleted, or unreadable originals and invalid page requests can cause source-view errors independently of chat.

## Validated response and abstention

Each structured stage uses strict schema checks plus application validation. The reranker must return every candidate exactly once. For an answer, each section must include source IDs present in the passage map. The backend resolves IDs to document, page and passage metadata. This checks citation identity. Whether a passage entails a claim remains a separate question.

```mermaid
flowchart TD
    P["Call Gemini with structured schema"] --> V{"Schema and application checks pass?"}
    V -->|No| R{"Correction attempt remaining?"}
    R -->|Yes| P
    R -->|No| ERR["Return API validation error"]
    V -->|Yes| S{"Result of final answer stage"}
    S -->|Answer| RES["Resolve citation IDs and return cited sections"]
    S -->|Abstention| A["Return abstention with empty sections"]
    P -->|Provider failure after SDK retries| E["Return provider error"]
```

The correction loop allows two total attempts per structured stage. Provider retries are separate. The API can return HTTP 429 for rate limiting and 502 for provider or validation failures. Empty retrieval, insufficient evidence, and valid generation-stage abstention are normal chat outcomes. Prompt instructions and structural checks leave residual prompt-injection risk.
