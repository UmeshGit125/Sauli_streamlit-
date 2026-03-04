from __future__ import annotations

from pathlib import Path
from typing import Optional

import streamlit as st

from souli_pipeline.config_loader import load_config
from souli_pipeline.conversation.counselor import fallback_response
from souli_pipeline.conversation.engine import ConversationEngine
from souli_pipeline.llm.ollama import OllamaLLM


DEFAULT_CONFIG_PATH = "configs/pipeline.yaml"


def _clean_optional_path(value: str) -> Optional[str]:
    value = (value or "").strip()
    return value or None


def _load_engine(config_path: str, gold_path: Optional[str], excel_path: Optional[str]) -> ConversationEngine:
    cfg = load_config(config_path)
    return ConversationEngine.from_config(cfg, gold_path=gold_path, excel_path=excel_path)


def _is_ollama_available(engine: ConversationEngine) -> bool:
    try:
        llm = OllamaLLM(model=engine.chat_model, endpoint=engine.ollama_endpoint)
        return llm.is_available()
    except Exception:
        return False


def _is_qdrant_available(engine: ConversationEngine) -> bool:
    try:
        from qdrant_client import QdrantClient
        client = QdrantClient(host=engine.qdrant_host, port=engine.qdrant_port, timeout=2)
        client.get_collections()
        return True
    except Exception:
        return False


def _reset_chat() -> None:
    engine: ConversationEngine = st.session_state.engine
    engine.reset()
    st.session_state.ui_messages = [{"role": "assistant", "content": engine.greeting()}]


st.set_page_config(page_title="Souli Chat", layout="wide")
st.title("Souli Conversation UI")
st.caption("Local-only Streamlit chat over your existing Souli conversation pipeline.")

with st.sidebar:
    st.subheader("Pipeline Settings")
    config_path = st.text_input("Config path", value=st.session_state.get("config_path", DEFAULT_CONFIG_PATH))
    gold_path = st.text_input("Gold file (optional)", value=st.session_state.get("gold_path", ""))
    excel_path = st.text_input("Excel file (optional)", value=st.session_state.get("excel_path", ""))
    enable_stream = st.checkbox("Stream response", value=st.session_state.get("enable_stream", True))
    show_diagnosis = st.checkbox("Show diagnosis metadata", value=st.session_state.get("show_diagnosis", True))

    init_clicked = st.button("Initialize / Reload Engine", type="primary")
    new_chat_clicked = st.button("Start New Chat")

gold_path = _clean_optional_path(gold_path)
excel_path = _clean_optional_path(excel_path)
engine_signature = (config_path, gold_path, excel_path)

if init_clicked or "engine" not in st.session_state or st.session_state.get("engine_signature") != engine_signature:
    try:
        st.session_state.engine = _load_engine(config_path, gold_path, excel_path)
        st.session_state.engine_signature = engine_signature
        st.session_state.ui_messages = [{"role": "assistant", "content": st.session_state.engine.greeting()}]
        st.success("Engine initialized.")
    except Exception as exc:
        st.error(f"Failed to initialize engine: {exc}")
        st.stop()

st.session_state.config_path = config_path
st.session_state.gold_path = gold_path or ""
st.session_state.excel_path = excel_path or ""
st.session_state.enable_stream = enable_stream
st.session_state.show_diagnosis = show_diagnosis

if new_chat_clicked:
    _reset_chat()

engine: ConversationEngine = st.session_state.engine
ui_messages = st.session_state.ui_messages
ollama_up = _is_ollama_available(engine)
qdrant_up = _is_qdrant_available(engine)

for msg in ui_messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_text = st.chat_input("Share what's on your heart...")
if user_text:
    ui_messages.append({"role": "user", "content": user_text})
    with st.chat_message("user"):
        st.markdown(user_text)

    with st.chat_message("assistant"):
        can_stream = enable_stream and ollama_up
        if enable_stream and not can_stream:
            st.info("Ollama is not reachable. Switching to non-stream fallback for this turn.")

        if can_stream:
            chunk_buffer: list[str] = []
            placeholder = st.empty()
            try:
                for chunk in engine.turn_stream(user_text):
                    chunk_buffer.append(chunk)
                    placeholder.markdown("".join(chunk_buffer))
                assistant_text = "".join(chunk_buffer).strip()
            except Exception as exc:
                if chunk_buffer:
                    assistant_text = "".join(chunk_buffer).strip()
                else:
                    assistant_text = fallback_response(engine.state.energy_node)
                placeholder.markdown(assistant_text)

            if not assistant_text:
                assistant_text = "I'm here with you."
                placeholder.markdown(assistant_text)

            # Streaming path does not persist assistant reply in engine history by default.
            engine.state.messages.append({"role": "assistant", "content": assistant_text})
        else:
            try:
                assistant_text = engine.turn(user_text)
            except Exception:
                assistant_text = fallback_response(engine.state.energy_node)
            st.markdown(assistant_text)

    ui_messages.append({"role": "assistant", "content": assistant_text})

    if show_diagnosis:
        diag = engine.diagnosis_summary
        st.caption(
            f"node: {diag.get('energy_node') or 'unknown'} | "
            f"phase: {diag.get('phase')} | intent: {diag.get('intent') or 'unknown'} | "
            f"turn: {diag.get('turn_count')}"
        )

with st.sidebar:
    st.markdown("---")
    st.caption(f"Ollama: {'up' if ollama_up else 'down'} ({engine.ollama_endpoint})")
    st.caption(f"Qdrant: {'up' if qdrant_up else 'down'} ({engine.qdrant_host}:{engine.qdrant_port})")
    st.caption("Tips")
    st.caption("- Keep only one of `gold` or `excel` if possible.")
    st.caption("- Bot will still respond when Ollama is down (safe fallback mode).")
    st.caption("- Start Ollama + Qdrant for full model + RAG behavior.")
    if gold_path and not Path(gold_path).exists():
        st.warning("Gold path not found.")
    if excel_path and not Path(excel_path).exists():
        st.warning("Excel path not found.")
