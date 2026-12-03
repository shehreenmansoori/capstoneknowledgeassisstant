# Capstone Knowledge Assistant

## Run the full stack with Docker

1. If you do not already have a `.env`, copy `.env.example` to `.env`. Set
   `GROQ_API_KEY` and a private `SECRET_KEY`. The example MongoDB and Qdrant
   URLs are for local development.
2. From the project root, run:

   ```powershell
   docker compose up --build
   ```

3. Open <http://localhost:8501>. The APIs are available on ports 8000 and 8001.

Compose starts MongoDB and Qdrant locally and persists their data in named
volumes. The Hugging Face embedding model is downloaded on first startup and
cached in a named volume. To stop the services, run `docker compose down`;
this keeps the data volumes.

## Run the apps directly on your machine

Docker is still used for the MongoDB and Qdrant services:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env and set GROQ_API_KEY and SECRET_KEY.
docker compose up -d mongo qdrant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

In separate terminals, with the virtual environment activated, run:

```powershell
python -m uvicorn main:app --host 0.0.0.0 --port 8000
python -m uvicorn auth:app --host 0.0.0.0 --port 8001
streamlit run app.py
```

The local UI defaults to the API ports above. Set `CHAT_API_URL` and
`AUTH_API_URL` to override those addresses. Do not commit `.env`; it contains
local secrets and is excluded from Docker build context.
