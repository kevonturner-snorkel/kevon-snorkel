# Render setup (you are logged in)

## Step 1 — Deploy from GitHub (Blueprint)

1. Open [Render Blueprints](https://dashboard.render.com/blueprints).
2. Click **New Blueprint Instance**.
3. Connect **kevon-snorkel** → repo **kevon-snorkel** → branch **main**.
4. Render reads `render.yaml` and shows one worker: **tb3-support-bot**.
5. When prompted, paste these **secret** values (from your local `.env`):
   - `SLACK_BOT_TOKEN` (`xoxb-...`)
   - `SLACK_APP_TOKEN` (`xapp-...`)
   - `PORTKEY_API_KEY`
6. Click **Apply** / **Deploy**.

## Step 2 — Confirm logs

Open the **tb3-support-bot** worker → **Logs**. Wait for:

- `Starting T-Bench bot runtime v16 (resources first, LLM+web search)`
- `Slack auth_test OK`

If SSL fails, add env var `SSL_CERT_FILE` = `/opt/render/project/src/.venv/lib/python3.12/site-packages/certifi/cacert.pem` (path may vary; check build logs).

## Step 3 — Stop local bot

```bash
pkill -f 'Python main.py'
```

Only one process (Render) should run Socket Mode.

## Step 4 — Test in Slack

`/invite @tbench_30_bot_dev` in your test channel, then `@tbench_30_bot_dev hello`.
