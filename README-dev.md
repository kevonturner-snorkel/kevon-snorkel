# Developer notes (tb3-support-bot)

## Security

1. Never commit `.env`, tokens, or private reference files.
2. Rotate Slack and Portkey credentials if they were ever zipped or shared.
3. `main.py` requires `SLACK_BOT_TOKEN` and `SLACK_APP_TOKEN` — no hardcoded fallbacks.

## Architecture

```text
main.py → support_engine / thread_context → dispatcher → resources.py → static_answers → ai.py + web_search.py
```

| Module | Role |
|--------|------|
| `main.py` | Slack events, reactions, posting |
| `dispatcher.py` | Intent selection |
| `support_engine.py` | Thread state: TaskGroup, API error, validation gap |
| `resources.py` | Local docs (`Task-Quality-Baseline.md`, readme, guides) before LLM |
| `static_answers.py` | Short canned replies when resources do not match |
| `web_search.py` | DuckDuckGo context injected into LLM fallback only |
| `safety.py` | Redaction and reply cleanup |

LLM (`ai.py`, `llm_runtime.py`) runs only after resources + static paths miss. It uses web search when `ENABLE_WEB_SEARCH=true`. Disable quickly:

```bash
ENABLE_LLM=false .venv/bin/python main.py
```

## Tests (never import `main.py`)

```bash
.venv/bin/python test_dispatcher.py
.venv/bin/python test_support_engine.py
.venv/bin/python test_resources.py
```

## Local cleanup

```bash
rm -rf .venv __pycache__ __MACOSX
find . -name "__pycache__" -type d -prune -exec rm -rf {} +
find . -name "*.pyc" -delete
```

## Safe packaging

```bash
zip -r tb3-support-bot-clean.zip . \
  -x ".env" ".env.*" ".venv/*" "__pycache__/*" "*.pyc" "__MACOSX/*" "*.zip" \
  "Task-Idea*.txt" "rubrics*.txt" "archive/*"
```

## Run one bot process only

```bash
pkill -f 'python.*main\.py' || true
PYTHONUNBUFFERED=1 SSL_CERT_FILE=$(.venv/bin/python -c "import certifi; print(certifi.where())") .venv/bin/python main.py
```

Confirm: `Starting T-Bench bot runtime v16 (resources first, LLM+web search)`

## Deploy for the team (no local laptop)

See **[DEPLOY.md](DEPLOY.md)** — Slack app settings + Render/Railway background worker.

## Error log

While the bot runs, tail:

```bash
tail -f logs/support_bot.log
```

Look for `EVENT_RECEIVED`, `HANDLED_BY=`, `LLM_TIMEOUT`, `LLM_EXCEPTION`, `HANDLER_TIMEOUT_OR_ERROR`.

Multiple Socket Mode connections split events unpredictably. Run exactly one process.

## Slack settings

**Mentions:** Socket Mode, `app_mention`, `app_mentions:read`, `chat:write`, `reactions:write`, bot invited to channel.

**Thread follow-ups (optional):** `message.channels` / `message.groups`, `channels:history` / `groups:history`, then set `ENABLE_THREAD_MESSAGE_HANDLER = True` and `ENABLE_SUPPORT_THREAD_FOLLOWUP = True`.

Until then, users should @mention the bot for each follow-up.

## Grep checks before commit

```bash
grep -R "xoxb-\|xapp-\|sk-" . --exclude-dir=.venv --exclude-dir=__pycache__ --exclude-dir=archive
grep -R "from routing\|from responses\|from troubleshooting\|from thread_memory" main.py
```
