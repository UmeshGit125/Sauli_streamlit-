# Souli Data Ingestion Pipeline: System Explanation

This document provides a complete explanation of the **Souli-Data-Ingestion** project, its architecture, file-by-file responsibilities, and core data flows.

## 1. High-Level Overview
The **Souli-Data-Ingestion** pipeline is a production-ready system designed to transform raw YouTube content (videos/playlists) and Excel-based energy framework data into structured, actionable datasets. These datasets power **Souli**, an AI wellness companion, allowing it to provide empathetic counseling, diagnose energy states, and suggest healing practices based on expert content.

## 2. Core Architecture
The project is structured as a modular Python package (`souli_pipeline`) with several specialized sub-components:

- **`youtube`**: Handles video downloading, transcription (captions or Whisper), chunking, and content classification.
- **`energy`**: Manages the "Energy Framework" (Excel), including normalization, heuristic filling of missing data, and quality control.
- **`retrieval`**: Manages vector storage (Qdrant) and semantic search/matching.
- **`conversation`**: The core state machine that orchestrates the user interaction (intake, diagnosis, RAG, and response generation).
- **`voice`**: Integrates with LiveKit for real-time voice-to-voice interaction.
- **`llm`**: Abstract interface for different Large Language Model providers (Ollama, HF, etc.).

---

## 3. File-by-File Responsibility

### Root Directory
- **`README.md`**: Project overview, setup instructions, and quickstart commands.
- **`Dockerfile` / `docker-compose.gcp.yml`**: Containerization logic for local and cloud deployment.
- **`requirements.txt`**: List of Python dependencies (Pandas, Typer, yt-dlp, LiveKit, etc.).
- **`Makefile`**: Shortcuts for common development tasks (install, lint, test).

### `souli_pipeline/` (Source Code)
- **`cli.py`**: The entry point for the system. Defines the `souli` command-line interface using `typer`.
- **`config.py`**: Pydantic models for structured configuration validation.
- **`config_loader.py`**: Logic for loading YAML/ENV configurations.

#### `youtube/` (Video Processing)
- **`pipeline.py`**: Orchestrates the full YouTube-to-teaching-card flow.
- **`captions.py`**: Downloads and parses YouTube VTT captions.
- **`whisper_fallback.py`**: Transcribes audio using `faster-whisper` if captions are missing.
- **`chunking.py`**: Splits long transcripts into coherent time-coded chunks.
- **`classify.py`**: Uses heuristics to label chunks as "problem", "teaching", or "noise".
- **`scoring.py`**: Scores chunks for quality/meaningfulness.
- **`energy_tagger.py`**: Uses a local LLM (Qwen) to automatically assign energy nodes to content chunks.

#### `energy/` (Framework Processing)
- **`pipeline.py`**: Runs the Excel normalization and enrichment workflow.
- **`normalize.py`**: Cleans up text labels (aspects, nodes) and infers missing energy nodes from problem descriptions.

#### `conversation/` (The Brain)
- **`engine.py`**: The main `ConversationEngine`. Manages phase transitions (Intake -> Diagnosis -> Solution).
- **`intake.py`**: Logic for empathetic questioning and probing for details.
- **`diagnosis.py`**: Maps user text to specific energy nodes (e.g., `blocked_energy`).
- **`intent.py`**: Detects if a user wants to "vent" or is looking for a "solution".
- **`counselor.py`**: Logic for generating warm, counselor-like responses using RAG context.
- **`solution.py`**: Formats and presents the healing framework practices from the Excel data.

#### `retrieval/` (Memory)
- **`qdrant_store.py`**: Handles ingestion and querying of text chunks in the Qdrant vector database.
- **`match.py`**: High-level matching logic for `souli match` command.

#### `voice/` (Interface)
- **`livekit_agent.py`**: Orchestrates the LiveKit voice pipeline (STT -> Souli -> TTS).
- **`stt.py` / `tts.py`**: Adapters for speech-to-text and text-to-speech services.

---

## 4. Primary Data Flows

### A. Data Ingestion Flow (Knowledge Creation)
1. **Source**: YouTube URL or Playlist.
2. **Download**: `yt-dlp` fetches audio/captions.
3. **Transcribe**: `captions.py` or `whisper_fallback.py`.
4. **Transform**: `chunking.py` creates small, time-aligned segments.
5. **Classify/Tag**: `classify.py` identifies teaching content; `energy_tagger.py` assigns energy categories.
6. **Store**: `qdrant_store.py` embeds and saves chunks for future retrieval.

### B. Conversation Flow (User Interaction)
1. **User Input**: Text or Voice.
2. **Intake**: `engine.py` greets and asks open-ended questions to gather context.
3. **Diagnosis**: System detects the user's `energy_node` (e.g., "scattered_energy").
4. **RAG (Retrieval-Augmented Generation)**: System searches Qdrant for YouTube chunks matching the user's problem and energy node.
5. **Response**: LLM (Llama 3.1) synthesizes the RAG context into a warm, helpful reply.
6. **Solution**: If the user seeks a solution, the system presents specific practices from the `gold.xlsx` framework.

---

## 5. Technology Stack
- **CLI**: Typer
- **Data**: Pandas, Openpyxl
- **Downloads**: yt-dlp
- **AI/LLM**: Ollama (Llama 3.1, Qwen 2.5), Whisper
- **Vector DB**: Qdrant
- **Voice**: LiveKit, SoundDevice
- **Logging**: Rich
