# Architecture

## LangGraph agent flow

```mermaid
flowchart TD
    A[POST /ask or MCP] --> B[Authenticate API key → team]
    B --> C[LangGraph: route]
    C --> D[retrieve: search_knowledge]
    D --> E[grade: relevance check]
    E -->|relevant| F[generate: LLM answer + citations]
    E -->|not relevant, first pass| G[rewrite query once]
    G --> D
    E -->|not relevant after rewrite| H[refuse: I don't know]
    F --> I[JSON response]
    H --> I
    D --> J[(ChromaDB + team filter)]
    J --> K[Reranker]
    K --> D
```

## Components

| Layer | Role |
|-------|------|
| `app/api.py` | REST `POST /ask`, Bearer auth |
| `app/mcp_server.py` | MCP tools on port 8001 (same auth) |
| `app/agent.py` | LangGraph: retrieve → grade → optional rewrite → answer/refuse |
| `app/service.py` | Access-controlled search, section fetch, source list |
| `app/store.py` | Embeddings (BGE-small), Chroma persistence, cross-encoder rerank |
| `app/ingest.py` | Section chunking, handbook subsection/chapter mode, latest doc version |
| `app/audit.py` | JSONL audit log (no API keys, no restricted body text) |

## Access control

Team is resolved **only** from the API key hash in `app/config.py`. Every Chroma query applies `team ∈ TEAM_ACCESS[team]` before any text is returned. Restricted documents return the same `NOT_FOUND` message as missing IDs.

## Ports

- **8000** — FastAPI (`/health`, `/ask`, OpenAPI docs)
- **8001** — MCP Streamable HTTP (`/mcp`)