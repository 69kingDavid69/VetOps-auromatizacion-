# VetOps - Intelligent Operations Center

Production-ready multi-channel communication system for a veterinary clinic. Processes messages from Telegram, Email, and Webhooks; performs automatic triage using an LLM; answers queries via RAG; and executes actions based on classification.

## Architecture

```
                    ┌─────────────────────────────────────────────┐
                    │              CLOUDFLARE TUNNEL               │
                    │         (Public URL → localhost)             │
                    └──────────────────┬──────────────────────────┘
                                       │
                    ┌──────────────────▼──────────────────────────┐
                    │                  n8n                         │
                    │           (Workflow Orchestrator)            │
                    │                                              │
                    │  Telegram ─┐                                 │
                    │  Email    ─┼─► Normalize ─► Classify ─► Route│
                    │  Webhook  ─┘                    │            │
                    └─────────────────────────────────┼────────────┘
                                                      │
                    ┌─────────────────────────────────▼────────────┐
                    │         FastAPI AI Microservice               │
                    │         (LangChain + DeepSeek)                │
                    │                                               │
                    │  POST /classify  → Triage classification      │
                    │  POST /rag       → RAG-powered Q&A            │
                    │  GET  /metrics   → Dashboard metrics          │
                    │                                               │
                    │  ┌────────┐  ┌────────┐  ┌──────────────┐   │
                    │  │ChromaDB│  │ Redis  │  │  HuggingFace │   │
                    │  │(Vector)│  │(Memory)│  │ (Embeddings) │   │
                    │  └────────┘  └────────┘  └──────────────┘   │
                    └──────────────────────────────────────────────┘
                                       │
                    ┌──────────────────▼──────────────────────────┐
                    │            React Dashboard                   │
                    │     (Real-time metrics & test panel)         │
                    └─────────────────────────────────────────────┘
```

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Orchestrator | n8n (local + Cloudflare Tunnel) |
| AI Service | FastAPI + LangChain |
| LLM | DeepSeek API (deepseek-chat) |
| Embeddings | HuggingFace sentence-transformers (all-MiniLM-L6-v2) |
| Vector DB | ChromaDB |
| Memory | Redis |
| Frontend | React + Vite |
| Tunnel | Cloudflare Tunnel (cloudflared) |
| Containers | Docker Compose |

## Project Structure

```
.
├── backend/                    # FastAPI AI Microservice
│   ├── main.py                 # Application entry point
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── routers/
│   │   ├── classify.py         # POST /classify
│   │   ├── rag.py              # POST /rag
│   │   ├── metrics.py          # GET /metrics
│   │   └── health.py           # GET /health
│   ├── services/
│   │   ├── classifier.py       # LangChain + DeepSeek classification
│   │   └── metrics_tracker.py  # Thread-safe metrics singleton
│   ├── rag/
│   │   ├── engine.py           # RAG engine with ChromaDB
│   │   ├── rag_service.py      # Async RAG service
│   │   └── documents_loader.py # Document loading utility
│   ├── memory/
│   │   ├── manager.py          # Redis conversation memory
│   │   └── conversation_memory.py
│   └── rag_documents/          # Knowledge base (4 documents)
│       ├── protocolos_emergencia.txt    # Emergency protocols
│       ├── precios_servicios.txt        # Service prices
│       ├── preguntas_frecuentes.txt     # FAQs
│       └── politicas_clinica.txt        # Clinic policies
├── frontend/                   # React Dashboard
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       └── components/
│           ├── MetricsCards.jsx
│           ├── ChannelChart.jsx
│           ├── CategoryChart.jsx
│           ├── PriorityBreakdown.jsx
│           ├── CostPanel.jsx
│           └── TestPanel.jsx
├── n8n/
│   └── workflow.json           # Complete n8n workflow (importable)
├── docker/
│   └── docker-compose.yml      # Full stack: n8n, AI, ChromaDB, Redis, Cloudflared, Frontend
├── .mcp/
│   └── mcp-servers.json        # MCP server configuration
├── .env.example                # Environment variables template
└── README.md
```

## Prerequisites

- Docker and Docker Compose
- A DeepSeek API key (https://platform.deepseek.com)
- A Telegram Bot Token (via @BotFather)
- A Cloudflare account with a tunnel configured
- (Optional) Google Sheets API credentials for appointment storage

## Quick Start

### 1. Clone and Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and fill in your credentials:

```env
DEEPSEEK_API_KEY=sk-your-deepseek-key
TELEGRAM_BOT_TOKEN=123456:ABC-DEF
TELEGRAM_VET_CHAT_ID=-100123456789
CLOUDFLARE_TUNNEL_TOKEN=your-tunnel-token
```

### 2. Start with Docker Compose

```bash
cd docker
docker compose --env-file ../.env up -d
```

This starts all 6 services:
- **n8n** → http://localhost:5678
- **AI Service** → http://localhost:8080
- **ChromaDB** → http://localhost:8000
- **Redis** → localhost:6379
- **Frontend** → http://localhost:3000
- **Cloudflared** → Exposes n8n to the internet

### 3. Verify Services

```bash
# Check AI service health
curl http://localhost:8080/health

# Check API docs
open http://localhost:8080/docs

# Open dashboard
open http://localhost:3000

# Open n8n
open http://localhost:5678
```

### 4. Import n8n Workflow

1. Open n8n at http://localhost:5678
2. Go to **Workflows** → **Import from File**
3. Select `n8n/workflow.json`
4. Configure credentials:
   - Telegram Bot credentials (Bot Token)
   - Google Sheets credentials (if using appointments)
   - Email IMAP credentials (if using email channel)
5. Activate the workflow

## Cloudflare Tunnel Setup

### Create a Tunnel

1. Log into [Cloudflare Zero Trust](https://one.dash.cloudflare.com/)
2. Go to **Networks** → **Tunnels** → **Create a tunnel**
3. Name it `vetops-tunnel`
4. Copy the tunnel token

### Configure the Tunnel

1. In the tunnel settings, add a **Public hostname**:
   - Subdomain: `vetops` (or your choice)
   - Domain: your Cloudflare domain
   - Service: `http://n8n:5678`

2. Add the token to your `.env`:
```env
CLOUDFLARE_TUNNEL_TOKEN=eyJhIjoiNjQ...your-token
N8N_WEBHOOK_URL=https://vetops.yourdomain.com
```

3. Restart the stack:
```bash
docker compose --env-file ../.env up -d cloudflared n8n
```

### Configure Telegram Webhook

Set the Telegram bot webhook to use your tunnel URL:

```bash
curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook?url=https://vetops.yourdomain.com/webhook/telegram"
```

Now Telegram messages will flow through:
```
Telegram → Cloudflare Tunnel → n8n → AI Service → Response
```

## API Reference

### POST /classify

Classify a veterinary clinic message.

```bash
curl -X POST http://localhost:8080/classify \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-001",
    "channel": "telegram",
    "message": "My dog ate chocolate 20 minutes ago and is vomiting",
    "timestamp": "2026-04-17T10:30:00Z"
  }'
```

**Response:**
```json
{
  "category": "URGENCY",
  "priority": "HIGH",
  "justification": "Possible chocolate intoxication with active symptoms (vomiting). Requires immediate veterinary attention."
}
```

### POST /rag

Query the knowledge base.

```bash
curl -X POST http://localhost:8080/rag \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-001",
    "message": "How much does the vaccination for my puppy cost?",
    "channel": "webhook"
  }'
```

**Response:**
```json
{
  "answer": "At PetCare Veterinary Clinic, the puppy vaccination package includes...",
  "sources": ["precios_servicios.txt"],
  "confidence": 0.85
}
```

### GET /metrics

```bash
curl http://localhost:8080/metrics
```

**Response:**
```json
{
  "total_messages": 42,
  "messages_per_channel": {
    "telegram": 25,
    "email": 10,
    "webhook": 7
  },
  "classification_distribution": {
    "URGENCY": 5,
    "SCHEDULING": 12,
    "CONSULTATION": 15,
    "FOLLOW_UP": 6,
    "ADMINISTRATIVE": 4
  },
  "priority_distribution": {
    "HIGH": 5,
    "MEDIUM": 18,
    "LOW": 19
  },
  "escalation_rate": 11.9,
  "total_rag_queries": 15,
  "estimated_cost_usd": 0.000234,
  "avg_confidence": 0.78
}
```

### Webhook Endpoint (via n8n)

```bash
curl -X POST https://vetops.yourdomain.com/webhook/vetops \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "web-form-user",
    "channel": "webhook",
    "message": "I want to schedule an appointment to neuter my cat",
    "timestamp": "2026-04-17T14:00:00Z"
  }'
```

## Classification Categories

| Category | Description | Action |
|----------|-------------|--------|
| URGENCY | Medical emergencies | Alert sent to vet via Telegram |
| SCHEDULING | Appointment requests | Stored in Google Sheets |
| CONSULTATION | General questions | Answered via RAG automatically |
| FOLLOW_UP | Follow-up messages | Stored and confirmed |
| ADMINISTRATIVE | Admin/billing queries | Predefined template response |

## MCP Configuration

The project includes MCP server configuration in `.mcp/mcp-servers.json` for integration with Claude Code and other MCP-compatible tools:

- **vetops-ai-service**: Direct access to classify, RAG, and metrics endpoints
- **vetops-n8n**: Webhook trigger for the full processing pipeline
- **filesystem**: File system access to project directories

## Development

### Run Backend Locally (without Docker)

```bash
cd backend
pip install -r requirements.txt

# Set environment variables
export DEEPSEEK_API_KEY=your-key
export REDIS_URL=redis://localhost:6379/0

# Start the service
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### Run Frontend Locally

```bash
cd frontend
npm install
VITE_API_URL=http://localhost:8080 npm run dev
```

### Add New RAG Documents

1. Add `.txt` files to `backend/rag_documents/`
2. Restart the AI service (documents are loaded on startup)

## Troubleshooting

| Issue | Solution |
|-------|----------|
| ChromaDB connection error | Check ChromaDB is running: `docker logs vetops-chromadb` |
| Redis fallback warning | Redis container may not be ready; service uses in-memory fallback |
| Cloudflare tunnel not connecting | Verify tunnel token, check `docker logs vetops-cloudflared` |
| n8n webhook not receiving | Ensure `N8N_WEBHOOK_URL` matches your tunnel public URL |
| Telegram bot not responding | Verify bot token and webhook URL registration |
| RAG returns low confidence | Add more relevant documents to `rag_documents/` |

## Environment Variables Reference

| Variable | Description | Required |
|----------|-------------|----------|
| `DEEPSEEK_API_KEY` | DeepSeek API key | Yes |
| `DEEPSEEK_BASE_URL` | DeepSeek API base URL | No (default: https://api.deepseek.com) |
| `DEEPSEEK_MODEL` | Model name | No (default: deepseek-chat) |
| `REDIS_URL` | Redis connection URL | No (default: redis://redis:6379/0) |
| `CLOUDFLARE_TUNNEL_TOKEN` | Cloudflare tunnel token | Yes (for public access) |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token | Yes (for Telegram channel) |
| `TELEGRAM_VET_CHAT_ID` | Vet notification chat ID | Yes (for urgency alerts) |
| `N8N_WEBHOOK_URL` | Public webhook URL via tunnel | Yes |
| `N8N_BASIC_AUTH_USER` | n8n admin username | No (default: admin) |
| `N8N_BASIC_AUTH_PASSWORD` | n8n admin password | Yes |
| `GOOGLE_SHEETS_ID` | Google Sheet for appointments | No |
| `IMAP_HOST` | Email server hostname | No |
| `IMAP_USER` | Email account | No |
| `IMAP_PASSWORD` | Email password | No |
