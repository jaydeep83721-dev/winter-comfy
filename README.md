# Layerline — Winter Wardrobe Rotator

**Built for AWS Winter Hacks (Bharat Builds Tour, Dec 17–20, 2026)**

A multi-climate winter travel packing assistant built with **AWS open-source local tooling (LocalStack S3 + DynamoDB)**, **Ollama local vision AI**, and **Open-Meteo live weather**.

If you leave **Lucknow at 14°C** by overnight train and land in **Bengaluru at 28°C**, you don't need five heavy sweaters—you need a **peel-off transit plan**, a **carry-on vs. suitcase split**, and a **minimum-to-maximum set count with one emergency buffer**.

## Architecture

- **Frontend:** Editorial single-page app (`frontend/index.html`) — zero build step.
- **Backend:** FastAPI (`backend/main.py`) using real `boto3` AWS SDK calls pointed at LocalStack.
- **AWS Local Stack:**
  - **S3 (`layerline-closet-photos`)** — stores uploaded clothing photos.
  - **DynamoDB (`LayerlineCloset`, `LayerlineTrips`)** — stores detected garments, fabric overrides, trip plans, and live checklist ticks.
- **Local AI (Ollama):**
  - Vision model (`llama3.2-vision`) estimates item type, fabric texture (cotton/fleece/wool/nylon/denim), warmth (1–5), and breathability (1–5) from uploaded photos.
  - Text model (`llama3.2`) writes the concise route layering summary.
  - Graceful fallback heuristics ensure demos never crash even on CPU-only laptops.
- **Weather:** Open-Meteo free geocoding & forecast API (no API key required).

## Quick Start

### 1. Start LocalStack (S3 + DynamoDB)
```bash
docker compose up -d
```

### 2. Start Ollama & pull models (optional but recommended for live vision)
```bash
ollama pull llama3.2-vision
ollama pull llama3.2
```

### 3. Setup Python backend & initialize AWS resources
```bash
cp .env.example .env
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python init_aws.py
uvicorn main:app --reload --port 8000
```

Open **http://localhost:8000** in your browser.

### 4. Verify LocalStack AWS resources live (great for demo video)
```bash
aws --endpoint-url=http://localhost:4566 s3 ls s3://layerline-closet-photos --recursive
aws --endpoint-url=http://localhost:4566 dynamodb scan --table-name LayerlineCloset
```

## Push to GitHub

```bash
git init
git add .
git commit -m "feat: initial Layerline local AWS + Ollama winter wardrobe rotator"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```

## Disclosure (Winter Hacks Rules)
- **AWS tooling:** LocalStack (emulating Amazon S3 & DynamoDB via real `boto3` SDK calls). Note: Local open-source AWS builds are used because the team's new AWS account encountered a billing verification hold.
- **External APIs:** Open-Meteo (free weather forecast), Ollama (local open-weight vision & language models).
- **AI coding tools:** List any AI editors/assistants your team used during Dec 17–20 here before submitting.
