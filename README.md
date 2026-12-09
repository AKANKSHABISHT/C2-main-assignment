# Secure Knowledge Assistant

Company knowledge assistant that answers from internal Markdown policies with **citations**, **team-based access control**, and a shared **I don't know** response when content is missing or not permitted.

## Features

- **Retrieval pipeline**: section-level chunking, metadata (team, version, date), BGE embeddings, cross-encoder reranking, latest-version deduplication per `doc_id`
- **MCP server** (port 8001): `search_knowledge`, `get_document_section`, `list_sources` — team from API key only
- **LangGraph agent**: retrieve → grade → one optional query rewrite → answer with citations or refuse
- **REST API** (port 8000): `POST /ask` with Bearer authentication
- **Audit log**: `audit.jsonl` — timestamp, team, tool, query, outcome (no raw keys or restricted content)

## Quick start (Docker)

**Prerequisites:** [Docker Desktop](https://www.docker.com/products/docker-desktop/), [Ollama](https://ollama.com/) with `llama3.2:3b` pulled for answer generation.

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000/docs  
- Health: http://localhost:8000/health  
- MCP: http://localhost:8001/mcp  

On startup the container rebuilds the Chroma index from `data/sample_docs/` (the answer key under `eval/` is **never** indexed).

### API keys (demo)

| Key | Team | Visible documents |
|-----|------|---------------------|
| `hr_key` | hr | HR + `all` |
| `finance_key` | finance | Finance + `all` |
| `general_key` | general | `all` only |
| `revoked_key` | — | 401 Unauthorized |

```bash
curl -s -X POST http://localhost:8000/ask \
  -H "Authorization: Bearer hr_key" \
  -H "Content-Type: application/json" \
  -d "{\"question\": \"How many days of annual leave do employees get?\"}"
```

Standard refusal text (missing **or** restricted):

```text
I don't know based on the available documents.
```

## Local development (without Docker)

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
python -m app.store      # build chroma_db
uvicorn app.api:app --port 8000
# separate terminal:
python -m app.mcp_server
```

Environment variables: see `.env.example` (`LLM_MODEL`, `OLLAMA_API_BASE`, `HANDBOOK_CHUNK_MODE`).

## MCP authentication

Send `Authorization: Bearer <key>` on every HTTP request to the MCP endpoint. Tools read the team from request context — never from the user question.

Example (with MCP inspector or client):

- `list_sources` — documents visible to the key
- `search_knowledge` — semantic search with server-side team filter
- `get_document_section` — `doc_id` + section name; same not-found message if inaccessible

## Architecture

See [docs/architecture.md](docs/architecture.md) for the LangGraph diagram and component overview.

## Evaluation

```bash
# Retrieval-only (no LLM)
python eval/run_retrieval_eval.py

# Full 50-question /ask benchmark (needs API + Ollama)
python eval/run_ask_eval.py

# Access-control attacks A1–A6
python eval/run_security_attacks.py

# Screenshots for submission
pip install playwright && playwright install chromium
python scripts/capture_screenshots.py
```

Results: [eval/EVALUATION_REPORT.md](eval/EVALUATION_REPORT.md). Sample outputs: `eval/ask_results.json`, `eval/attack_results.json`. Screenshots: [screenshots/](screenshots/).

Manual checks: use `eval/answer_key_reference.txt` for the full 50-question key (Parts A–F). Run access-control attacks (A1–A6) against the API and MCP directly.

## Tests

```bash
python test_auth.py
python test_service.py
python test_access.py
```

## Project layout

```
app/           # API, MCP, agent, ingest, store, auth, audit
data/sample_docs/   # 12 policy markdown files (indexed)
eval/          # benchmarks and report (not indexed)
docs/          # architecture diagram
docker-compose.yml
dockerfile
```

## Screen recording checklist (4–5 min)

1. `docker compose up` and health check  
2. `hr_key` vs `finance_key` on the same HR question (refusal vs answer)  
3. MCP `list_sources` for `general_key` (5 documents only)  
4. Cited answer from `/ask`  
5. Show `audit.jsonl` line without secrets  

## License

Educational submission — Secure Knowledge Assistant assignment.