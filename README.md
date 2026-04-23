# VetOps - Intelligent Operations Center

VetOps is a production-style, multi-channel communication platform for a veterinary clinic. It receives messages from Telegram, email, and webhooks, classifies urgency with an LLM, answers common questions with RAG, and exposes live operational metrics in a dashboard.

## What You Get

- `n8n` orchestration for message intake and routing
- FastAPI AI microservice (`/classify`, `/rag`, `/metrics`, `/health`)
- ChromaDB for vector storage and Redis for conversation memory
- React dashboard for real-time visibility
- Optional Cloudflare tunnel for public webhook access

## Architecture at a Glance

```
Telegram / Email / Webhooks
            |
            v
          n8n (orchestration)
            |
            v
   FastAPI AI Service (classification + RAG)
      |                  |
      v                  v
   ChromaDB            Redis
            |
            v
     React Dashboard
```

## Project Structure

```
.
|- backend/           # FastAPI AI service
|- frontend/          # React dashboard
|- n8n/               # Importable workflow JSON
|- docker/            # Docker Compose stack
`- README.md
```

## Quick Start (Recommended)

Follow these steps in order for the fastest and cleanest setup.

### 1) Prerequisites

- Docker and Docker Compose installed
- API credentials you plan to use (DeepSeek, Telegram, etc.)

### 2) Environment Setup

Create or update a root `.env` file with your own values.

Minimum values to confirm before startup:

```env
DEEPSEEK_API_KEY=your_deepseek_key
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=your_password
N8N_WEBHOOK_URL=https://your-public-url-or-local-placeholder
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_VET_CHAT_ID=your_chat_id
```

Notes:

- `docker/docker-compose.yml` is executed from the `docker/` folder and reads env values from `../.env`.
- If you are testing only locally, you can still run the stack without enabling external webhook traffic.

### 3) Start the Full Stack

```bash
cd docker
docker compose --env-file ../.env up -d --build
```

This starts the main services:

- `n8n` -> http://localhost:5678
- `ai-service` -> http://localhost:8080
- `chromadb` -> http://localhost:8000
- `redis` -> localhost:6379
- `frontend` -> http://localhost:3000
- `cloudflared` -> tunnel process (optional for public access)

### 4) Verify Everything Is Healthy

```bash
docker compose --env-file ../.env ps
curl http://localhost:8080/health
curl http://localhost:8080/metrics
```

Open the UIs:

- AI docs: http://localhost:8080/docs
- n8n: http://localhost:5678
- Dashboard: http://localhost:3000

### 5) Import and Activate the Workflow in n8n

1. Open n8n at `http://localhost:5678`.
2. Go to **Workflows** -> **Import from File**.
3. Import `n8n/workflow.json`.
4. Configure credentials (Telegram, email, Google Sheets if used).
5. Activate the workflow.

## Docker Commands You Will Use Most

Run these from the `docker/` directory.

### Start

```bash
docker compose --env-file ../.env up -d --build
```

### Check Status

```bash
docker compose --env-file ../.env ps
```

### Follow Logs

```bash
docker compose --env-file ../.env logs -f ai-service n8n frontend
```

### Restart One Service

```bash
docker compose --env-file ../.env restart ai-service
```

### Stop

```bash
docker compose --env-file ../.env down
```

### Clean Restart (remove volumes)

```bash
docker compose --env-file ../.env down -v
docker compose --env-file ../.env up -d --build
```

## Smoke Tests (Service Validation)

Use these quick checks after startup.

### Health Check

```bash
curl http://localhost:8080/health
```

### Classification Endpoint

```bash
curl -X POST http://localhost:8080/classify \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user-001",
    "channel": "telegram",
    "message": "My dog ate chocolate 20 minutes ago and is vomiting",
    "timestamp": "2026-04-23T10:30:00Z"
  }'
```

### RAG Endpoint

```bash
curl -X POST http://localhost:8080/rag \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user-001",
    "channel": "webhook",
    "message": "How much does puppy vaccination cost?"
  }'
```

### Metrics Endpoint

```bash
curl http://localhost:8080/metrics
```

## Local Development (Without Docker)

### Backend

```bash
cd backend
pip install -r requirements.txt
export DEEPSEEK_API_KEY=your_key
export REDIS_URL=redis://localhost:6379/0
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### Frontend

```bash
cd frontend
npm install
VITE_API_URL=http://localhost:8080 npm run dev
```

## Troubleshooting

- If `ai-service` is unhealthy, check logs with:

```bash
docker compose --env-file ../.env logs ai-service
```

- If `n8n` cannot receive webhooks, verify `N8N_WEBHOOK_URL` points to a reachable public URL.
- If RAG answers have low quality, add more relevant `.txt` files to `backend/rag_documents/` and restart `ai-service`.
