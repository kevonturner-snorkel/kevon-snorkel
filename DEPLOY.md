# Deploy T-Bench bot (so others can use it without your laptop)

Slack does **not** run your Python bot. Slack only delivers events. You need **one always-on process** (or a public HTTPS URL) that holds your tokens and runs `main.py`.

This repo uses **Socket Mode** (good for small teams): no public URL required.

## What stays on the Slack side

In [api.slack.com/apps](https://api.slack.com/apps) → your app:

1. **Socket Mode** — ON  
2. **App-Level Token** — scope `connections:write` → copy `xapp-...` → `SLACK_APP_TOKEN`  
3. **OAuth & Permissions** → Bot Token Scopes:
   - `app_mentions:read`
   - `chat:write`
   - `reactions:write`
   - `channels:history` (thread follow-ups in public channels)
   - `groups:history` (private channels, if used)
4. **Event Subscriptions** — ON, subscribe to:
   - `app_mention`
   - `message.channels` (and `message.groups` if needed)
5. **Install App** to the workspace → copy **Bot User OAuth Token** `xoxb-...` → `SLACK_BOT_TOKEN`  
6. **Invite the bot** to each channel where ECs will test:  
   `/invite @tbench_30_bot_dev` (or your bot name)

No change to the above when you move off your laptop — same app, same tokens, different host.

## What you host (pick one)

| Option | Effort | Notes |
|--------|--------|--------|
| **Render Background Worker** | Low | Matches `Procfile`; free tier may sleep |
| **Railway / Fly.io worker** | Low | Same env vars as local |
| **Small VM** (EC2, etc.) | Medium | `systemd` + your start command |
| **HTTP Events API** | Higher | Requires code change away from Socket Mode |

**Important:** Run **exactly one** `main.py` process per bot token. Two processes (local + cloud) split Socket Mode events and look “wonky.”

## Recommended: Render background worker

1. Push this repo to GitHub (no `.env`, no `archive/` private files).  
2. [render.com](https://render.com) → **New → Background Worker** → connect repo.  
3. Settings:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `python main.py` (or use the repo `Procfile`)
   - **Instance:** smallest is fine to start  
4. **Environment** (same as `.env`):

   | Variable | Value |
   |----------|--------|
   | `SLACK_BOT_TOKEN` | `xoxb-...` |
   | `SLACK_APP_TOKEN` | `xapp-...` |
   | `PORTKEY_API_KEY` | your key |
   | `PORTKEY_PROVIDER` | `anthropic` |
   | `PORTKEY_MODEL` | `@anthropic/claude-opus-4-6` |
   | `ENABLE_LLM` | `true` |
   | `ENABLE_WEB_SEARCH` | `true` |
   | `ENABLE_CONVERSATIONAL_THREADS` | `true` |
   | `LLM_TIMEOUT_SEC` | `18` |
   | `PYTHONUNBUFFERED` | `1` |

   On Render/Linux, SSL usually works without `SSL_CERT_FILE`; if auth fails, add:  
   `SSL_CERT_FILE` = output of `python -c "import certifi; print(certifi.where())"` in a one-off shell.

5. Deploy → logs should show:  
   `Starting T-Bench bot runtime v16 (resources first, LLM+web search)`  
   and `Slack auth_test OK`.

6. **Stop local bot** before testing cloud:

   ```bash
   pkill -f 'Python main.py'
   ```

## How others try it

1. Bot is installed in the **Snorkel Expert Contributors** workspace (or reinstall to another workspace from the same Slack app).  
2. Add the bot to a channel (e.g. `#t-bench-3-0-bot-test-channel`).  
3. Users `@mention` the bot or reply in threads (if conversational threads are enabled).  
4. No one else needs Python or `.env` — only reviewers need Portkey/Slack tokens on the **server**.

## Pre-commit checklist

```bash
python3 test_dispatcher.py
python3 test_support_engine.py
python3 test_resources.py
python3 test_thread_context.py
grep -R "xoxb-\|xapp-\|sk-" . --exclude-dir=.venv --exclude-dir=archive
```

## Troubleshooting hosted bot

- **No replies:** only one process running; bot invited to channel; Socket Mode on.  
- **Random misses:** two connections (local + Render) — kill one.  
- **SSL errors on host:** set `SSL_CERT_FILE` to certifi path.  
- **Logs:** `logs/support_bot.log` on the host, or Render log stream.
