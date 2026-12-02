# StudyRAG

StudyRAG is a local, single-user study assistant for text-based PDFs. Upload study materials, ask questions across the library or within one document, and open citations alongside the original PDF page. Saved conversations support follow-up questions. When the retrieved passages are insufficient, StudyRAG can abstain.

The browser and storage run locally. Embeddings and language-model calls use Google Gemini.

- [Architecture and request flows](docs/architecture.md)
- [Historical evaluation and limitations](docs/evaluation.md)

## Run on Windows

Use Python **3.11.9** and Node.js **22.17.1** with npm **10.9.2** for the documented setup. Run these commands from the repository root in PowerShell. Verify that `python` resolves to your Python 3.11.9 installation before creating the environment.

```powershell
python --version
node --version
npm.cmd --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade "pip>=26.2" "setuptools>=84.1.0"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set `GEMINI_API_KEY` in the repository-root `.env`. The example gives the current model defaults, allowed frontend origins, storage locations and limits. Keep existing storage settings when updating an installation. Relative storage paths resolve from the repository root. Keep the embedding model paired with the existing Chroma index.

Start the API with one worker and one writer per data directory.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000 --workers 1
```

In a second terminal, starting from the repository root:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Open [StudyRAG](http://127.0.0.1:5173). The frontend defaults to `http://127.0.0.1:8000`. If you change the API address, copy `frontend/.env.example` to `frontend/.env.local`, set `VITE_API_BASE_URL`, and restart Vite. Put only the public API URL in the frontend environment. If you change the frontend origin, update backend `ALLOWED_ORIGINS` to match and restart the API.

## Checks

```powershell
# Repository root
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Invoke-RestMethod http://127.0.0.1:8000/api/health

# Frontend
Set-Location frontend
npm.cmd run lint
npm.cmd run build
```

Offline discovery runs the eight modules under `tests/`. Historical scripts and live tests are local under `experiments/legacy/` in development checkouts. See the evaluation guide before running anything that can call Gemini. The health endpoint reports service status without testing Gemini.

See [dependency security](docs/dependency-security.md) for the optional experiments install, audit commands and open Chroma advisories.

## Repository layout

- `backend/` contains the FastAPI application and storage, retrieval and conversation modules.
- `tests/` contains the offline unit tests.
- `evaluation/` contains the final benchmark runners, metrics and quality judges.
- `frontend/` and `docs/` contain the React client and project documentation.

## API

Interactive API documentation is available at [localhost API docs](http://127.0.0.1:8000/docs).

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/`, `/api/health` | Service and health information |
| GET, POST | `/api/documents` (GET), `/api/documents/upload` (POST) | List documents or upload a multipart PDF in the `file` field |
| DELETE | `/api/documents/{document_id}` | Remove indexed chunks and the stored PDF |
| GET | `/api/documents/{document_id}/info` | PDF page count |
| GET | `/api/documents/{document_id}/pages/{page_number}` | Render a one-based page as PNG |
| POST | `/api/sessions`, `/api/chat` | Create a session or ask with `session_id` and `question` |
| PATCH | `/api/sessions/{session_id}/document` | Select a document or use `null` for the whole library |
| DELETE | `/api/sessions/{session_id}` | Delete a conversation and its session |
| GET | `/api/conversations`, `/api/conversations/{conversation_id}` | List saved conversations or fetch one |
| PATCH | `/api/conversations/{conversation_id}` | Rename a saved conversation |

## Privacy and limitations

- The API has no user authentication or tenant isolation. Keep both servers on loopback. Host and browser-origin checks limit some cross-origin requests.
- Original PDFs, extracted passages and vectors, and saved chats are stored locally in `uploaded_documents/`, `chroma_db/`, and `studyrag.db` by default. Gemini receives extracted PDF chunks for embeddings, questions or rewritten queries, retrieved text and source labels for generation stages, and recent question/answer history when rewriting follow-ups. Use material you are permitted to send to Gemini.
- Ingestion requires selectable text. Image-only scans need OCR before upload. The default limits are 20 MiB per upload and 5,000 characters per question.
- Source IDs are checked against retrieved context. Claims still need human verification, and prompt injection through uploaded text remains possible. A deleted, missing, or unreadable PDF can make a saved citation unavailable. Upload rollback is best effort across Chroma and the filesystem.
- Possible follow-up work includes original public fixtures, repeatable evaluation, better inference across sources, OCR, and stronger storage recovery.

## Screenshots
## Application preview

![StudyRAG grounded answers and original PDF source viewer](docs/screenshots/source-viewer.png)

## Features in action

### Study workspace

Upload multiple PDF documents, manage your document library and choose the retrieval scope.

![StudyRAG workspace](docs/screenshots/welcome.png)

### Grounded answers

Generate document-grounded responses with programmatically validated source references.

![Grounded answer](docs/screenshots/grounded-answer.png)

### Conversational retrieval

Ask follow-up questions using the context of previous conversation turns.

![Conversational retrieval](docs/screenshots/follow-up.png)

### Evidence-aware abstention

When the retrieved passages contain insufficient information, StudyRAG abstains and explains why.

![Context sufficiency check](docs/screenshots/abstention.png)

All screenshots use original demonstration study materials.



## License

StudyRAG is released under the [MIT License](LICENSE).
