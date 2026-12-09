"""Run retrieval-free API benchmarks: /ask (Q1–44) + security attacks (A1–A6)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    commands = [
        [sys.executable, str(ROOT / "eval" / "run_security_attacks.py")],
        [sys.executable, str(ROOT / "eval" / "run_ask_eval.py")],
    ]
    for cmd in commands:
        print("\n>>>", " ".join(cmd))
        subprocess.check_call(cmd, cwd=ROOT)
    print("\nDone. See eval/attack_results.json and eval/ask_results.json")


if __name__ == "__main__":
    main()