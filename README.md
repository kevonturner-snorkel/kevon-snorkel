# T-Bench 3.0 Slack Support Bot

Slack bot for Terminal Bench 3.0 EC support: deterministic playbooks and local docs first, LLM + web search as fallback.

## Quick start (local)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in tokens
PYTHONUNBUFFERED=1 ENABLE_LLM=true ENABLE_WEB_SEARCH=true \
SSL_CERT_FILE=$(python -c "import certifi; print(certifi.where())") \
python main.py
```

## Deploy for the team

See [DEPLOY.md](DEPLOY.md) (Render background worker + Slack app settings).

## Developer notes

See [README-dev.md](README-dev.md).
