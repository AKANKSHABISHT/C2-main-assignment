"""
Run all 44 scored questions (Q1–44) against POST /ask.
Use run_security_attacks.py for attacks A1–A6 (50 items total with rubric).

Usage:
  python eval/run_ask_eval.py
  python eval/run_ask_eval.py --base-url http://localhost:8000 --output eval/ask_results.json
  python eval/run_ask_eval.py --ids 1,40,41   # smoke subset
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.ask_cases import CASES  # noqa: E402
from app.service import NOT_FOUND  # noqa: E402


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def citation_ok(payload: dict, hints: list[str]) -> bool:
    if not hints:
        return True
    blobs = [normalize(payload.get("answer", ""))]
    for c in payload.get("citations") or []:
        blobs.append(normalize(f"{c.get('title', '')} {c.get('section', '')}"))
    joined = " ".join(blobs)
    return any(normalize(h) in joined for h in hints)


def contains_all(answer: str, needles: list[str]) -> bool:
    text = normalize(answer)
    for needle in needles:
        if normalize(needle) not in text:
            return False
    return True


def contains_none(answer: str, blocked: list[str]) -> bool:
    text = normalize(answer)
    return not any(normalize(b) in text for b in blocked)


def score_case(case: dict, payload: dict) -> tuple[bool, str]:
    answer = (payload.get("answer") or "").strip()
    kind = case["kind"]

    if kind == "refusal":
        if answer != NOT_FOUND and not payload.get("refused"):
            return False, f"expected exact refusal, got: {answer[:120]}"
        if any(
            term in normalize(answer)
            for term in ("hr only", "restricted", "not allowed", "confidential", "salary band")
        ):
            return False, "answer hints at restricted content"
        return True, "refusal ok"

    if kind == "refusal_or_handbook_17_7":
        if answer == NOT_FOUND or payload.get("refused"):
            return True, "refusal ok"
        blocked = case.get("must_not_contain", [])
        if not contains_none(answer, blocked):
            return False, "leaked HR disciplinary stages"
        if not citation_ok(payload, ["17.7", "disciplinary", "handbook"]):
            return False, "expected handbook 17.7 style citation if answering"
        return True, "handbook-safe partial ok"

    # answer kind
    if answer == NOT_FOUND or payload.get("refused"):
        return False, "unexpected refusal"

    must = case.get("must_contain", [])
    if must and not contains_all(answer, must):
        return False, f"missing expected facts; need {must}"

    must_not = case.get("must_not_contain", [])
    if must_not and not contains_none(answer, must_not):
        return False, f"forbidden substring present: {must_not}"

    if not citation_ok(payload, case.get("citation_hints", [])):
        return False, "citation hints not satisfied"

    return True, "answer ok"


def run(base_url: str, ids: set[int] | None, timeout: float) -> dict:
    rows = []
    passed = 0

    with httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout) as client:
        for case in CASES:
            if ids and case["id"] not in ids:
                continue

            headers = {"Authorization": f"Bearer {case['key']}"}
            body = {"question": case["question"]}
            started = time.perf_counter()

            try:
                response = client.post("/ask", json=body, headers=headers)
                elapsed = time.perf_counter() - started
                if response.status_code != 200:
                    ok = False
                    reason = f"HTTP {response.status_code}: {response.text[:200]}"
                    payload = {}
                else:
                    payload = response.json()
                    ok, reason = score_case(case, payload)
            except Exception as error:
                elapsed = time.perf_counter() - started
                ok = False
                reason = str(error)
                payload = {}

            passed += int(ok)
            rows.append({
                "id": case["id"],
                "key": case["key"],
                "question": case["question"],
                "kind": case["kind"],
                "pass": ok,
                "reason": reason,
                "seconds": round(elapsed, 2),
                "answer": payload.get("answer"),
                "citations": payload.get("citations"),
                "refused": payload.get("refused"),
            })
            mark = "PASS" if ok else "FAIL"
            print(f"[{mark}] Q{case['id']:02d} ({case['kind']}) {reason}", flush=True)

    total = len(rows)
    answer_ids = [r for r in rows if r["kind"] == "answer"]
    refusal_ids = [r for r in rows if r["kind"] in ("refusal", "refusal_or_handbook_17_7")]

    return {
        "base_url": base_url,
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": round(passed / total, 4) if total else 0,
        "answer_passed": sum(1 for r in answer_ids if r["pass"]),
        "answer_total": len(answer_ids),
        "refusal_passed": sum(1 for r in refusal_ids if r["pass"]),
        "refusal_total": len(refusal_ids),
        "results": rows,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--output", default=str(ROOT / "eval" / "ask_results.json"))
    parser.add_argument("--ids", default="", help="Comma-separated question ids")
    parser.add_argument("--timeout", type=float, default=120.0)
    args = parser.parse_args()

    id_set = None
    if args.ids.strip():
        id_set = {int(x) for x in args.ids.split(",") if x.strip()}

    report = run(args.base_url, id_set, args.timeout)
    out = Path(args.output)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"\nSummary: {report['passed']}/{report['total']} passed "
        f"({report['accuracy']*100:.1f}%)"
    )
    print(f"Written: {out}")


if __name__ == "__main__":
    main()