# Screenshots

Evidence for the Secure Knowledge Assistant submission (similar layout to the [reference assessment repo](https://github.com/rishabhrpg/cs-assesment/tree/main/screenshots)).

| File | Description |
|------|-------------|
| `01-docker-running.png` | `docker ps` showing `secure-knowledge-assistant` running |
| `02-docker-compose-ps.png` | `docker compose ps` with ports 8000–8001 |
| `03-swagger-docs.png` | OpenAPI UI at `/docs` |
| `04-eval-summary.png` | Automated eval + attack summary |
| `05-swagger-ask-execute.png` | Swagger **Try it out** on `POST /ask` (HR leave question) |

Regenerate after eval:

```bash
python eval/run_security_attacks.py
python eval/run_ask_eval.py
pip install playwright && playwright install chromium
python scripts/capture_screenshots.py
```

Legacy files named `*.png.png` can be deleted after regeneration.