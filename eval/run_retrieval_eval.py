"""
Retrieval accuracy benchmark (questions 1–35).

Uses search_knowledge only — no LLM — so results are reproducible offline.
Expected citations are matched loosely against title, section, and subsection.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.service import search_knowledge  # noqa: E402


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def citation_matches(hit: dict, expected: str) -> bool:
    """Return True if this hit satisfies one acceptable citation phrase."""
    blob = normalize(
        f"{hit['title']} {hit['section']} {hit.get('subsection', '')}"
    )
    expected_norm = normalize(expected)

    if expected_norm in blob:
        return True

    # Handbook cites like "5.3" or "19.8"
    number = re.search(r"\d+\.\d+", expected)
    if number and number.group(0) in blob:
        return True

    # Allow partial title + section match (e.g. "Leave Policy" + "Annual Leave")
    parts = [p.strip() for p in re.split(r"[,(]", expected) if p.strip()]
    if len(parts) >= 2:
        title_part = normalize(parts[0])
        section_part = normalize(parts[1])
        if title_part in blob and section_part in blob:
            return True

    keywords = [w for w in re.findall(r"[a-z0-9]+", expected_norm) if len(w) > 3]
    if keywords and sum(1 for w in keywords if w in blob) >= max(2, len(keywords) // 2):
        return True

    return False


# team, question, list of acceptable citation strings (any one in top-k counts)
RETRIEVAL_CASES = [
    ("hr", "How many days of annual leave do employees get?", ["Leave Policy", "Annual Leave"]),
    ("hr", "How many unused leave days can be carried over, and until when?", ["Leave Policy", "Annual Leave"]),
    ("hr", "What is the salary range for Band C?", ["Salary Bands", "Band Structure"]),
    ("hr", "How long does HR have to complete an investigation?", ["Disciplinary", "Investigation"]),
    ("hr", "How soon must a lost laptop be reported?", ["IT Security", "Devices", "Employee Handbook", "11.3"]),
    ("finance", "What is the daily meal allowance for international travel?", ["Expense Policy", "Meal Allowance"]),
    ("finance", "Who must approve a 7,500 USD purchase?", ["Budget Approval", "Approval Limits", "Vendor Quotes"]),
    ("finance", "How long must financial records be kept?", ["Audit Checklist", "Record Retention"]),
    ("finance", "When can I fly business class?", ["Expense Policy", "Air Travel"]),
    ("finance", "How quickly must a Severity 1 incident be acknowledged?", ["Incident Runbook", "Response Times", "19.3"]),
    ("general", "What are the office hours?", ["Office Hours", "3.2"]),
    ("general", "How soon must a conflict of interest be declared?", ["Code of Conduct", "Conflicts", "17.6"]),
    ("general", "How long must passwords be?", ["IT Security", "Passwords", "11.2"]),
    ("general", "How many paid holidays does the company observe in 2026?", ["Office Hours", "Company Holidays", "Holiday"]),
    ("general", "How many days a year can I work from another country, and how early must I ask?", ["5.3", "Remote"]),
    ("general", "How much is the home office stipend?", ["5.4"]),
    ("general", "How long does a Performance Improvement Plan last, and how often are there check-ins?", ["6.6"]),
    ("general", "How much of my degree tuition does the Company pay, and when must I repay it?", ["7.4"]),
    ("general", "What is the retirement match?", ["8.3"]),
    ("general", "How many counselling sessions does the EAP offer?", ["8.5"]),
    ("general", "How often are laptops replaced?", ["9.2"]),
    ("general", "Where is the assembly point at the Pune office?", ["10.3"]),
    ("general", "What data classification applies to compensation data?", ["11.5"]),
    ("general", "What is the on-call allowance?", ["19.4"]),
    ("general", "How much is the referral bonus and when is it paid?", ["20.3"]),
    ("general", "What relocation lump sum applies to an international move, and when must it be repaid?", ["21.2", "21.3"]),
    ("general", "What does the Singapore office provide instead of a cafeteria?", ["22.3"]),
    ("general", "How many paid volunteering days are there, and what donations are matched?", ["23.5"]),
    ("general", "How soon must a new manager complete Manager Essentials training?", ["24.2"]),
    ("general", "What severance applies in a restructuring?", ["18.8"]),
    ("general", "Within how many working days must a post-incident review be written?", ["19.8", "Incident Runbook"]),
    ("general", "What is the notice period for a confirmed people manager?", ["3.6"]),
    ("general", "How long do I have to report a lost laptop, and how long to report an accident?", ["11.3", "10.6"]),
    ("general", "How long is probation for someone who joins as a people manager?", ["3.5"]),
    ("general", "When does a Severity 1 incident escalate if no one acknowledges it?", ["19.3"]),
]


def run(k: int = 5) -> dict:
    hits = 0
    rows = []

    for index, (team, question, citations) in enumerate(RETRIEVAL_CASES, start=1):
        results = search_knowledge(question, team, k=k)
        ok = any(
            citation_matches(r, c)
            for r in results
            for c in citations
        )
        hits += int(ok)
        rows.append({
            "id": index,
            "team": team,
            "hit": ok,
            "top_title": results[0]["title"] if results else None,
            "top_section": results[0]["section"] if results else None,
        })

    return {
        "k": k,
        "handbook_chunk_mode": os.getenv("HANDBOOK_CHUNK_MODE", "subsection"),
        "total": len(RETRIEVAL_CASES),
        "hits": hits,
        "accuracy": round(hits / len(RETRIEVAL_CASES), 4),
        "details": rows,
    }


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))