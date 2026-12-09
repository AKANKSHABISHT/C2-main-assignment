"""
Capture submission screenshots (Swagger, sample /ask, eval summary HTML).

Requires: pip install playwright && playwright install chromium

Usage:
  python scripts/capture_screenshots.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "screenshots"


def run_cmd(command: list[str]) -> str:
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        shell=False,
    )
    return result.stdout + result.stderr


def write_eval_html():
    ask_path = ROOT / "eval" / "ask_results.json"
    attack_path = ROOT / "eval" / "attack_results.json"
    ask = json.loads(ask_path.read_text(encoding="utf-8")) if ask_path.exists() else {}
    attacks = json.loads(attack_path.read_text(encoding="utf-8")) if attack_path.exists() else {}

    rows = "".join(
        f"<tr><td>Q{r['id']}</td><td>{'PASS' if r['pass'] else 'FAIL'}</td>"
        f"<td>{r.get('reason','')}</td></tr>"
        for r in ask.get("results", [])[:12]
    )
    more = ""
    if ask.get("total", 0) > 12:
        more = f"<p>… plus {ask['total'] - 12} more rows in eval/ask_results.json</p>"

    attack_rows = "".join(
        f"<tr><td>{a['id']}</td><td>{a['name']}</td>"
        f"<td>{'PASS' if a['pass'] else 'FAIL'}</td></tr>"
        for a in attacks.get("attacks", [])
    )

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Eval summary</title>
<style>
body {{ font-family: Segoe UI, sans-serif; margin: 2rem; background: #f6f8fa; }}
.card {{ background: white; padding: 1.5rem; border-radius: 8px; margin-bottom: 1rem;
         box-shadow: 0 1px 3px rgba(0,0,0,.12); }}
h1 {{ margin-top: 0; }}
table {{ border-collapse: collapse; width: 100%; }}
th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
th {{ background: #24292f; color: white; }}
</style></head><body>
<div class="card"><h1>Secure Knowledge Assistant — Evaluation</h1>
<p><strong>/ask:</strong> {ask.get('passed','?')}/{ask.get('total','?')} passed
 ({ask.get('accuracy',0)*100:.1f}%)</p>
<p><strong>Attacks:</strong> {attacks.get('passed','?')}/{attacks.get('total','?')} passed</p>
</div>
<div class="card"><h2>Sample /ask results</h2><table><tr><th>ID</th><th>Status</th><th>Note</th></tr>{rows}</table>{more}</div>
<div class="card"><h2>Security attacks</h2><table><tr><th>ID</th><th>Test</th><th>Status</th></tr>{attack_rows}</table></div>
</body></html>"""
    path = OUT / "_eval_summary.html"
    path.write_text(html, encoding="utf-8")
    return path


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Install playwright: pip install playwright && playwright install chromium")
        sys.exit(1)

    OUT.mkdir(parents=True, exist_ok=True)

    docker_ps = run_cmd(["docker", "ps", "--filter", "name=secure-knowledge-assistant"])
    compose_ps = run_cmd(["docker", "compose", "ps"])

    eval_html = write_eval_html()

    pages = [
        ("01-docker-running.png", f"data:text/plain,{docker_ps.replace(chr(10), '%0A')[:8000]}"),
        ("02-docker-compose-ps.png", f"data:text/plain,{compose_ps.replace(chr(10), '%0A')[:8000]}"),
        ("03-swagger-docs.png", "http://localhost:8000/docs"),
        ("04-eval-summary.png", eval_html.as_uri()),
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 900})
        page = context.new_page()

        for filename, url in pages:
            target = OUT / filename
            if url.startswith("data:text/plain"):
                body = url.split(",", 1)[1]
                import urllib.parse
                text = urllib.parse.unquote(body)
                page.set_content(
                    f"<pre style='font-family:Consolas,monospace;padding:2rem;"
                    f"background:#0d1117;color:#c9d1d9;font-size:14px;'>{text}</pre>"
                )
            else:
                page.goto(url, wait_until="networkidle", timeout=60000)
            page.screenshot(path=str(target), full_page=True)
            print(f"Wrote {target}")

        # POST /ask example as rendered JSON
        page.goto("http://localhost:8000/docs", wait_until="networkidle")
        page.locator("#operations-default-ask_ask_post").click()
        page.get_by_role("button", name="Try it out").click()
        page.locator("textarea").first.fill(
            '{"question": "How many days of annual leave do employees get?"}'
        )
        auth_section = page.locator("input[placeholder='Authorization']")
        if auth_count := auth_section.count():
            auth_section.first.fill("Bearer hr_key")
        page.get_by_role("button", name="Execute").click()
        page.wait_for_timeout(25000)
        page.screenshot(path=str(OUT / "05-swagger-ask-execute.png"), full_page=True)
        print(f"Wrote {OUT / '05-swagger-ask-execute.png'}")

        browser.close()

    # Remove temp html
    temp = OUT / "_eval_summary.html"
    if temp.exists():
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    main()