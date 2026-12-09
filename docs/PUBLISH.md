# Publish to GitHub (public repo)

`gh` is optional. Use either flow below.

## Option A — GitHub website

1. Sign in at [github.com/new](https://github.com/new).
2. Repository name: e.g. `secure-knowledge-assistant` (public).
3. Do **not** add a README (this project already has one).
4. In PowerShell from the project folder:

```powershell
cd C:\Users\Akansha\Desktop\C2-main-assignment
git add .
git commit -m "Initial submission: Secure Knowledge Assistant"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/secure-knowledge-assistant.git
git push -u origin main
```

5. **Settings → General → Change visibility** → Public (if not already).

## Option B — GitHub CLI

```powershell
winget install GitHub.cli
gh auth login
gh repo create secure-knowledge-assistant --public --source=. --remote=origin --push
```

## Before you push

- Confirm `.env` is **not** staged (`git status`).
- Run eval and capture screenshots:

```powershell
python eval/run_security_attacks.py
python eval/run_ask_eval.py
python scripts/capture_screenshots.py
```

Commit `eval/attack_results.json`, `eval/ask_results.json`, and `screenshots/*.png` for graders.