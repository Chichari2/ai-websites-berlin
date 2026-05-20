# Deploy

## Local check

```bash
cd /Users/artemvologdin/Desktop/Web-page
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8050
```

Open:

```text
http://127.0.0.1:8050/ru
```

## GitHub

```bash
cd /Users/artemvologdin/Desktop/Web-page
git init
git add .
git commit -m "Initial website deploy"
git branch -M main
```

Create an empty GitHub repository, then connect it:

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

## Render

1. Go to Render and create a new Blueprint or Web Service from the GitHub repo.
2. Use the included `render.yaml`, or set manually:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Set environment variable:
   - `BASE_URL=https://your-render-url.onrender.com`

Optional Telegram backend notifications:

```text
TELEGRAM_BOT_TOKEN=...
TELEGRAM_ADMIN_CHAT_ID=...
```
