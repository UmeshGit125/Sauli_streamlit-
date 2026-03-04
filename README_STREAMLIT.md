# Souli Streamlit Chat UI Guide

This guide shows how to run the local Streamlit UI for the Souli conversation pipeline with minimum setup issues.

The app file is:
- `streamlit_app.py`

It uses your existing pipeline components:
- `souli_pipeline.config_loader.load_config`
- `souli_pipeline.conversation.engine.ConversationEngine`

No file upload is required in the UI. You can type optional paths in the sidebar.

---

## 1) Prerequisites

Install:
- Python 3.10+
- Docker Desktop (for Qdrant)
- Ollama (for local LLM responses)

### Python deps
From repo root:

```powershell
pip install -r requirements.txt
```

---

## 2) Start required services

For full behavior (LLM + retrieval), both Ollama and Qdrant should be running.

## 2.1 Start Docker Desktop

- Open Docker Desktop
- Wait until engine is running

Verify:

```powershell
docker version
docker info
```

## 2.2 Start Qdrant

```powershell
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

If container already exists:

```powershell
docker rm -f qdrant
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

## 2.3 Install and run Ollama

Install from:
- https://ollama.com/download/windows

After install, open a new PowerShell:

```powershell
ollama --version
ollama serve
```

In another terminal:

```powershell
ollama pull llama3.1
```

---

## 3) Prepare retrieval data (Qdrant ingest)

If you want RAG context from your teaching outputs, ingest data first.

### Ingest from all outputs

```powershell
souli ingest --config configs/pipeline.yaml --outputs-dir outputs
```

### Ingest from one file

```powershell
souli ingest --config configs/pipeline.yaml --file outputs/<run_id>/youtube/merged_teaching_ready.xlsx
```

---

## 4) Run Streamlit app

From repo root:

```powershell
streamlit run streamlit_app.py
```

Open browser URL shown by Streamlit (usually `http://localhost:8501`).

---

## 5) First-use checklist inside UI

In sidebar:
- `Config path`: keep `configs/pipeline.yaml` unless custom
- `Gold file (optional)`: set if you want `gold.xlsx` framework
- `Excel file (optional)`: alternative if no `gold.xlsx`
- `Stream response`: optional
- `Show diagnosis metadata`: optional

Click:
- `Initialize / Reload Engine`

Check status shown in sidebar:
- `Ollama: up/down`
- `Qdrant: up/down`

If both are up, you are using full pipeline mode.

---

## 6) Behavior modes

- `Ollama up + Qdrant up`: full model + RAG retrieval.
- `Ollama up + Qdrant down`: model responses without retrieval context.
- `Ollama down`: safe fallback responses (no hard crash).

---

## 7) Troubleshooting

## Docker error: `failed to connect to the docker API ...`

Cause:
- Docker Desktop engine is not running.

Fix:
1. Start Docker Desktop.
2. Re-run `docker version`.
3. Start Qdrant container again.

## `ollama : The term 'ollama' is not recognized`

Cause:
- Ollama not installed or not on PATH.

Fix:
1. Install Ollama from the Windows download page.
2. Restart PowerShell.
3. Run `ollama --version`.

If still not found:

```powershell
& "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" --version
```

Then add that folder to PATH and reopen terminal.

## Streamlit starts but responses look generic

Check:
1. `Ollama: up` in sidebar.
2. `Qdrant: up` in sidebar.
3. You ingested data into Qdrant (`souli ingest ...`).

---

## 8) Quick run summary (copy/paste order)

```powershell
pip install -r requirements.txt
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
ollama serve
```

New terminal:

```powershell
ollama pull llama3.1
souli ingest --config configs/pipeline.yaml --outputs-dir outputs
streamlit run streamlit_app.py
```

