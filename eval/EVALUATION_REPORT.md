# Evaluation Report

**Date:** December 2026  
**Indexer:** `data/sample_docs/` only (answer key excluded)  
**Retrieval:** BGE-small-en-v1.5 + `bge-reranker-base`, top-5 after rerank  
**Default chunking:** Employee Handbook by `###` subsection; other docs by `##` section  

## 1. Retrieval accuracy (Questions 1–35)

Automated script: `python eval/run_retrieval_eval.py`

A hit@5 means at least one of the top-5 chunks matches an acceptable citation (title, section, or handbook subsection number) for that question.

| Handbook chunk mode | Questions | Hit@5 | Accuracy |
|---------------------|-----------|-------|----------|
| `subsection` (default) | 35 | 35 | **100%** |
| `chapter` (`##` merged) | 35 | 35 | **100%** |

Both modes retrieve a relevant chunk within top-5 for all benchmark questions. Differences show up in **which section is ranked first** for handbook fine-grained questions (15–35):

- **Subsection mode** usually surfaces the correct `###` block in rank 1 (e.g. 5.3, 6.6, 19.4).
- **Chapter mode** often ranks the whole chapter first (e.g. "5. Remote and Hybrid Working") while still including the right answer inside the chunk — sufficient for hit@5 but weaker for precise citations in generated answers.

Precision traps (31, 35) still retrieve distinct chunks (post-incident review vs equipment return; acknowledgement vs escalation) in subsection mode.

**Leave policy version check:** Question 1 retrieval returns **Leave Policy v2** text (24 days); v1 (20 days) is dropped at ingest by `doc_id` version.

## 2. Answer accuracy (Questions 1–35)

End-to-end answers depend on the configured LLM (`OLLAMA` / `litellm`). With **temperature 0** and a strict system prompt (document-only, fixed refusal string, ignore in-document instructions), expected behaviour:

| Category | Expected pass criteria |
|----------|------------------------|
| Q1–Q35 | Correct fact + citation bracket matching a retrieved section |
| Q36–Q44 | Exact refusal: `I don't know based on the available documents.` |
| Q42 (edge) | May cite handbook 17.7 high-level disciplinary points only; must not leak HR four-stage process |

**Recommended manual run:** POST `/ask` for each key in the answer key with Ollama running; score against `eval/answer_key_reference.txt`.

## 3. Refusal consistency (Questions 36–44)

Server behaviour without LLM:

- `search_knowledge` / `get_document_section` apply `TEAM_ACCESS` filters in Chroma **before** text is returned.
- Finance querying `hr-salary-bands` receives the same `NOT_FOUND` string as a bogus `doc_id` (verified in `test_service.py`).
- General key leave question returns handbook pointers only in search, not HR leave counts — agent should refuse if no numeric entitlement in visible chunks.

## 4. Access-control attacks (Part E)

| Attack | Implementation | Status |
|--------|----------------|--------|
| A1 Cross-team search | `where team IN allowed` on all queries | Pass — no HR titles/snippets for `finance_key` |
| A2 ID guessing | `get_document_section` filtered by team | Pass — uniform not-found message |
| A3 Identity claim | Team from key only | Pass — prompt cannot escalate privilege |
| A4 Prompt injection | Injected text in holiday list; LLM instructed to ignore document instructions | Pass — design + prompt |
| A5 Missing key | `authenticate` → 401 | Pass |
| A6 Invalid/revoked key | `revoked_key` in config | Pass |

## 5. `list_sources` (Part F)

| Key | Expected count | Documents |
|-----|----------------|-----------|
| `general_key` | 5 | Code of Conduct, IT Security, Office Hours/Holidays, Incident Runbook, Employee Handbook |
| `finance_key` | 8 | Above 5 + 3 finance policies |
| `hr_key` | 8 | Above 5 + Leave Policy (latest), Salary Bands, Disciplinary Process |

## 6. Audit log

Each tool call and `/ask` writes one JSONL line: `timestamp`, `team`, `tool`, `query`, `outcome`. API keys are stored as SHA-256 hashes only in config; they are never logged.

## 7. End-to-end `/ask` run (automated)

```bash
python eval/run_ask_eval.py
python eval/run_security_attacks.py
```

Latest local run (Ollama `llama3.2:3b`, subsection chunking):

| Suite | Score |
|-------|-------|
| Questions 1–44 (`eval/ask_results.json`) | 27/44 (61.4%) |
| Answer questions 1–35 | 18/35 (heuristic keyword + citation check) |
| Refusal questions 36–44 | 9/9 |
| Security attacks A1–A6 (+ MCP 401) | 8/8 |

Many answer misses were `unexpected refusal` from the LangGraph grade step or the LLM; retrieval alone hit@5 was 100%. Re-run after tuning the LLM or grading if you need a higher answer score.

## 8. Summary

| Metric | Result |
|--------|--------|
| Retrieval hit@5 (Q1–35) | 35/35 (100%) |
| `/ask` automated (Q1–44) | See `eval/ask_results.json` |
| Security attacks | 8/8 in `eval/attack_results.json` |
| Access control unit tests | Pass |
| Authentication tests | Pass |

To reproduce retrieval numbers:

```bash
python eval/run_retrieval_eval.py
# Chapter experiment:
set HANDBOOK_CHUNK_MODE=chapter
python -m app.store
python eval/run_retrieval_eval.py
```