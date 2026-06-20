"""
streamlit_app.py — AutoBiz AI Frontend

Tabs:
  1. Chat
  2. RAG Knowledge Base
  3. Image Generation
  4. Email Automation

Run:
  streamlit run streamlit_app.py

Requires FastAPI backend:
  uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import json
import os
import uuid
from typing import Any

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv()


# =============================================================================
# App config
# =============================================================================

st.set_page_config(
    page_title="AutoBiz AI",
    page_icon="🤖",
    layout="wide",
)

DEFAULT_GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000").rstrip("/")
DEFAULT_USER_ID = os.getenv("DEFAULT_USER_ID", "string")
TIMEOUT = float(os.getenv("STREAMLIT_HTTP_TIMEOUT", "240"))


# =============================================================================
# Session state
# =============================================================================

def init_state():
    if "gateway_url" not in st.session_state:
        st.session_state.gateway_url = DEFAULT_GATEWAY_URL

    if "user_id" not in st.session_state:
        st.session_state.user_id = DEFAULT_USER_ID

    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    if "documents" not in st.session_state:
        st.session_state.documents = []

    if "selected_doc_ids" not in st.session_state:
        st.session_state.selected_doc_ids = []

    if "last_health" not in st.session_state:
        st.session_state.last_health = None


init_state()


# =============================================================================
# HTTP helpers
# =============================================================================

def gateway_url() -> str:
    return st.session_state.gateway_url.rstrip("/")


def headers_json() -> dict[str, str]:
    return {"Content-Type": "application/json"}


def safe_json_response(response: httpx.Response) -> dict[str, Any]:
    try:
        return response.json()
    except Exception:
        return {
            "error": f"Non-JSON response: HTTP {response.status_code}",
            "text": response.text[:1000],
        }


def api_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            response = client.get(
                f"{gateway_url()}{path}",
                params=params,
            )
            return safe_json_response(response)
    except Exception as exc:
        return {"error": str(exc)}


def api_post(
    path: str,
    json_body: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            if files:
                response = client.post(
                    f"{gateway_url()}{path}",
                    files=files,
                    data=data,
                )
            else:
                response = client.post(
                    f"{gateway_url()}{path}",
                    headers=headers_json(),
                    json=json_body or {},
                )

            return safe_json_response(response)

    except Exception as exc:
        return {"error": str(exc)}


def api_delete(path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            response = client.request(
                "DELETE",
                f"{gateway_url()}{path}",
                headers=headers_json(),
                json=json_body or {},
            )
            return safe_json_response(response)
    except Exception as exc:
        return {"error": str(exc)}


# =============================================================================
# Backend functions
# =============================================================================

def check_health() -> dict[str, Any]:
    result = api_get("/health")
    st.session_state.last_health = result
    return result


def new_session():
    result = api_post("/session/new", json_body={})
    st.session_state.session_id = result.get("session_id", str(uuid.uuid4()))
    st.session_state.chat_messages = []


def list_documents() -> list[dict[str, Any]]:
    result = api_get(
        "/rag/documents",
        params={"user_id": st.session_state.user_id},
    )

    if result.get("success"):
        docs = result.get("documents", []) or []
        st.session_state.documents = docs
        return docs

    st.error(result.get("detail") or result.get("error") or result)
    return []


def upload_document(uploaded_file) -> dict[str, Any]:
    if uploaded_file is None:
        return {"success": False, "error": "No file selected."}

    file_bytes = uploaded_file.getvalue()
    filename = uploaded_file.name

    files = {
        "file": (
            filename,
            file_bytes,
            uploaded_file.type or "application/octet-stream",
        )
    }

    data = {
        "user_id": st.session_state.user_id,
        "session_id": st.session_state.session_id,
    }

    return api_post("/rag/upload", files=files, data=data)


def query_rag(query: str, top_k: int) -> dict[str, Any]:
    return api_post(
        "/rag/query",
        json_body={
            "user_id": st.session_state.user_id,
            "query": query,
            "top_k": top_k,
        },
    )


def delete_documents_by_ids(doc_ids: list[str]) -> dict[str, Any]:
    return api_delete(
        "/rag/delete",
        json_body={
            "user_id": st.session_state.user_id,
            "doc_ids": doc_ids,
        },
    )


def delete_all_documents() -> dict[str, Any]:
    return api_delete(
        "/rag/delete",
        json_body={
            "user_id": st.session_state.user_id,
            "delete_all": True,
        },
    )


def chat_sync(message: str) -> dict[str, Any]:
    return api_post(
        "/chat/sync",
        json_body={
            "message": message,
            "user_id": st.session_state.user_id,
            "session_id": st.session_state.session_id,
            "stream": False,
        },
    )


def image_generate(prompt: str, platform: str, style: str) -> dict[str, Any]:
    message = (
        f"Create a {platform} image. "
        f"Prompt: {prompt}. "
        f"Style: {style}. "
        "Use the image generation workflow."
    )
    return chat_sync(message)


def email_read_and_draft(limit: int, instructions: str) -> dict[str, Any]:
    message = (
        f"Read my latest {limit} emails. "
        "Identify emails that need a reply. "
        "Generate draft replies for emails that need a response. "
        "Do not send any emails. "
    )

    if instructions.strip():
        message += f"Additional instructions: {instructions.strip()}"

    return chat_sync(message)


def email_manual_draft(to: str, subject: str, body_hint: str) -> dict[str, Any]:
    message = f"Draft an email to {to}. Do not send it."

    if subject.strip():
        message += f" Subject: {subject.strip()}."

    if body_hint.strip():
        message += f" Instructions/content: {body_hint.strip()}."

    return chat_sync(message)


# =============================================================================
# SSE chat streaming
# =============================================================================

def stream_chat_response(message: str):
    """
    Streams from FastAPI /chat SSE endpoint.

    Yields assistant text chunks for Streamlit display.
    Also appends final assistant response to session state.
    """
    payload = {
        "message": message,
        "user_id": st.session_state.user_id,
        "session_id": st.session_state.session_id,
        "stream": True,
    }

    assistant_text = ""

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            with client.stream(
                "POST",
                f"{gateway_url()}/chat",
                headers=headers_json(),
                json=payload,
            ) as response:

                if response.status_code >= 400:
                    err = safe_json_response(response)
                    assistant_text = f"❌ HTTP {response.status_code}: {err}"
                    yield assistant_text
                    st.session_state.chat_messages.append(
                        {"role": "assistant", "content": assistant_text}
                    )
                    return

                for line in response.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue

                    try:
                        chunk = json.loads(line[6:])
                    except Exception:
                        continue

                    event = chunk.get("event")
                    data = chunk.get("data")

                    if event == "token":
                        token = str(data or "")
                        assistant_text += token
                        yield token

                    elif event == "done":
                        done_data = data or {}
                        if not assistant_text:
                            assistant_text = done_data.get("full_response", "")
                            yield assistant_text
                        break

                    elif event == "error":
                        assistant_text = f"❌ {data}"
                        yield assistant_text
                        break

    except Exception as exc:
        assistant_text = f"❌ Connection error: {exc}"
        yield assistant_text

    st.session_state.chat_messages.append(
        {"role": "assistant", "content": assistant_text}
    )


# =============================================================================
# UI helpers
# =============================================================================

def render_health_status():
    result = st.session_state.last_health

    if not result:
        st.info("Click **Check Backend Health** to verify FastAPI connection.")
        return

    if result.get("error"):
        st.error(result["error"])
        return

    status = result.get("status", "unknown")
    checks = result.get("checks", {})

    if status == "ok":
        st.success(f"Backend status: {status}")
    else:
        st.warning(f"Backend status: {status}")

    for key, value in checks.items():
        st.write(f"{'✅' if value else '❌'} **{key}**")


def extract_image_url(response: dict[str, Any]) -> str | None:
    """
    Extract image URL from possible n8n response structures.
    """
    for tool_result in response.get("tool_results", []) or []:
        data = tool_result.get("data", {}) or {}

        if isinstance(data, list) and data:
            data = data[0] if isinstance(data[0], dict) else {}

        if not isinstance(data, dict):
            continue

        for key in [
            "preview_url",
            "image_url",
            "url",
            "drive_url",
            "file_url",
            "output_url",
        ]:
            value = data.get(key)
            if value:
                return value

    return None


def render_rag_answer(response: dict[str, Any]):
    if not response.get("success"):
        st.error(response.get("detail") or response.get("error") or response)
        return

    st.subheader("Answer")
    st.write(response.get("answer", "No answer generated."))

    references = response.get("references", []) or []

    st.subheader("References")

    if not references:
        st.info("No relevant references found in uploaded documents.")
        return

    for idx, ref in enumerate(references, start=1):
        document = ref.get("document", "Unknown")
        page = ref.get("page", "Unknown")
        text = ref.get("text", "")

        with st.expander(f"Reference {idx}: {document} — Page {page}", expanded=idx == 1):
            st.markdown(f"**Document:** `{document}`")
            st.markdown(f"**Page:** `{page}`")
            st.markdown("**Supporting text:**")
            st.write(text)


def render_documents_table(documents: list[dict[str, Any]]):
    if not documents:
        st.info("No documents uploaded yet.")
        return

    rows = []

    for doc in documents:
        rows.append(
            {
                "Select": doc.get("doc_id") in st.session_state.selected_doc_ids,
                "Filename": doc.get("filename"),
                "Doc ID": doc.get("doc_id"),
                "Type": (doc.get("mime_type") or "").split("/")[-1].upper(),
                "Chunks": doc.get("chunk_count"),
                "Status": doc.get("status"),
                "Uploaded": (doc.get("uploaded_at") or "")[:19],
            }
        )

    st.dataframe(rows, use_container_width=True, hide_index=True)


def doc_display_options(documents: list[dict[str, Any]]) -> dict[str, str]:
    """
    Returns:
      label -> doc_id
    """
    options: dict[str, str] = {}

    for doc in documents:
        filename = doc.get("filename", "unknown")
        doc_id = doc.get("doc_id", "")
        status = doc.get("status", "")
        chunks = doc.get("chunk_count", 0)

        label = f"{filename} | {status} | {chunks} chunks | {doc_id}"
        options[label] = doc_id

    return options


# =============================================================================
# Sidebar
# =============================================================================

with st.sidebar:
    st.title("⚙️ Settings")

    st.session_state.gateway_url = st.text_input(
        "FastAPI Gateway URL",
        value=st.session_state.gateway_url,
    ).rstrip("/")

    st.session_state.user_id = st.text_input(
        "User ID",
        value=st.session_state.user_id,
        help="Use the same user_id for upload, query, list, and delete.",
    ).strip()

    st.text_input(
        "Session ID",
        value=st.session_state.session_id,
        disabled=True,
    )

    col_a, col_b = st.columns(2)

    with col_a:
        if st.button("New Session"):
            new_session()
            st.rerun()

    with col_b:
        if st.button("Health"):
            check_health()

    render_health_status()

    st.divider()

    st.caption("Tip: keep `DEFAULT_USER_ID=string` if your uploaded docs are under user_string.")


# =============================================================================
# Main UI
# =============================================================================

st.title("🤖 AutoBiz AI System")
st.caption("FastAPI + LangChain RAG + Pinecone + Supabase + n8n")

tab_chat, tab_rag, tab_image, tab_email = st.tabs(
    [
        "💬 Chat",
        "📚 RAG Knowledge Base",
        "🖼️ Image Generation",
        "📧 Email Automation",
    ]
)


# =============================================================================
# Chat tab
# =============================================================================

with tab_chat:
    st.header("💬 Chat")
    st.caption("Ask anything. This uses FastAPI `/chat` streaming endpoint.")

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    user_message = st.chat_input("Ask the assistant anything...")

    if user_message:
        st.session_state.chat_messages.append(
            {"role": "user", "content": user_message}
        )

        with st.chat_message("user"):
            st.markdown(user_message)

        with st.chat_message("assistant"):
            st.write_stream(stream_chat_response(user_message))


# =============================================================================
# RAG tab
# =============================================================================

with tab_rag:
    st.header("📚 RAG Knowledge Base")
    st.caption("Upload documents, query them, and delete selected/multiple/all documents.")

    rag_upload_col, rag_docs_col = st.columns([1, 1.2])

    with rag_upload_col:
        st.subheader("📤 Upload Document")

        uploaded_file = st.file_uploader(
            "Choose a document",
            type=["pdf", "docx", "xlsx", "pptx", "txt"],
        )

        if st.button("Upload & Process", type="primary", use_container_width=True):
            if uploaded_file is None:
                st.warning("Please select a file first.")
            else:
                with st.spinner("Uploading, parsing, OCR/chunking, embedding, and indexing..."):
                    result = upload_document(uploaded_file)

                if result.get("success"):
                    st.success(result.get("message", "Uploaded successfully."))
                    list_documents()
                else:
                    st.error(result.get("detail") or result.get("error") or result)

        st.divider()

        st.subheader("🔍 Ask Your Documents")

        rag_question = st.text_area(
            "Question",
            placeholder="What does the document say about graphs?",
            height=110,
        )

        top_k = st.slider(
            "Final top-k references",
            min_value=1,
            max_value=20,
            value=5,
            step=1,
        )

        if st.button("Ask RAG", type="primary", use_container_width=True):
            if not rag_question.strip():
                st.warning("Please enter a question.")
            else:
                with st.spinner("Retrieving, reranking, and generating answer..."):
                    response = query_rag(rag_question.strip(), top_k)

                render_rag_answer(response)

    with rag_docs_col:
        st.subheader("📋 Uploaded Documents")

        if st.button("Refresh Documents", use_container_width=True):
            list_documents()

        documents = st.session_state.documents or list_documents()

        render_documents_table(documents)

        st.divider()

        st.subheader("🗑️ Delete Documents")

        options = doc_display_options(documents)
        labels = list(options.keys())

        selected_labels = st.multiselect(
            "Select one or more documents to delete",
            options=labels,
        )

        selected_doc_ids = [options[label] for label in selected_labels]

        delete_col_1, delete_col_2 = st.columns(2)

        with delete_col_1:
            if st.button("Delete Selected", type="primary", use_container_width=True):
                if not selected_doc_ids:
                    st.warning("Select at least one document.")
                else:
                    with st.spinner("Deleting selected documents..."):
                        result = delete_documents_by_ids(selected_doc_ids)

                    if result.get("success"):
                        st.success(result.get("message", "Deleted selected documents."))
                        list_documents()
                        st.rerun()
                    else:
                        st.error(result.get("message") or result.get("detail") or result)

        with delete_col_2:
            confirm_delete_all = st.checkbox("Confirm delete all")

            if st.button("Delete All", use_container_width=True):
                if not confirm_delete_all:
                    st.warning("Check 'Confirm delete all' first.")
                else:
                    with st.spinner("Deleting all documents..."):
                        result = delete_all_documents()

                    if result.get("success"):
                        st.success(result.get("message", "Deleted all documents."))
                        list_documents()
                        st.rerun()
                    else:
                        st.error(result.get("message") or result.get("detail") or result)


# =============================================================================
# Image generation tab
# =============================================================================

with tab_image:
    st.header("🖼️ Image Generation")
    st.caption(
        "Text-to-image generation through FastAPI `/chat/sync`, routed to your local n8n image workflow."
    )

    st.info(
        "Before testing, activate/listen to your n8n test webhook: "
        "`http://localhost:5678/webhook-test/image-gen`"
    )

    image_col_1, image_col_2 = st.columns([1, 1])

    with image_col_1:
        image_prompt = st.text_area(
            "Image prompt",
            placeholder="A luxury car showroom at golden hour, cinematic lighting...",
            height=150,
        )

        platform = st.selectbox(
            "Platform",
            ["instagram", "linkedin", "twitter", "banner", "product"],
            index=0,
        )

        style = st.text_input(
            "Style",
            value="professional, high-quality, modern",
        )

        generate_btn = st.button(
            "Generate Image",
            type="primary",
            use_container_width=True,
        )

    with image_col_2:
        if generate_btn:
            if not image_prompt.strip():
                st.warning("Please enter an image prompt.")
            else:
                with st.spinner("Calling backend and n8n image workflow..."):
                    response = image_generate(
                        prompt=image_prompt.strip(),
                        platform=platform,
                        style=style,
                    )

                if response.get("error") or response.get("detail"):
                    st.error(response.get("detail") or response.get("error"))
                else:
                    st.subheader("Result")
                    st.write(response.get("final_response", response))

                    image_url = extract_image_url(response)

                    if image_url:
                        st.subheader("Preview")
                        st.image(image_url, use_container_width=True)
                        st.markdown(f"[Open image]({image_url})")
                    else:
                        st.info("No preview URL found in tool results. Check your n8n response fields.")


# =============================================================================
# Email automation tab
# =============================================================================

with tab_email:
    st.header("📧 Email Automation")
    st.caption(
        "Email read/write automation through FastAPI `/chat/sync`, routed to n8n email workflows."
    )

    email_col_1, email_col_2 = st.columns(2)

    with email_col_1:
        st.subheader("📥 Read Emails + Draft Replies")

        email_limit = st.slider(
            "How many latest emails to inspect?",
            min_value=1,
            max_value=50,
            value=10,
            step=1,
        )

        email_instructions = st.text_area(
            "Instructions",
            placeholder="Prioritize urgent emails. Keep replies concise and professional.",
            height=140,
        )

        if st.button("Read Emails & Generate Draft Replies", type="primary", use_container_width=True):
            with st.spinner("Calling backend and n8n email-read workflow..."):
                response = email_read_and_draft(
                    limit=email_limit,
                    instructions=email_instructions,
                )

            st.subheader("Output")
            st.write(response.get("final_response", response))

            if response.get("tool_results"):
                with st.expander("Raw tool results"):
                    st.json(response.get("tool_results"))

    with email_col_2:
        st.subheader("✍️ Manual Draft Email")

        to = st.text_input("To", placeholder="recipient@example.com")
        subject = st.text_input("Subject")
        body_hint = st.text_area(
            "Instructions/content",
            placeholder="Tell them the project update is ready and ask for feedback.",
            height=140,
        )

        if st.button("Create Draft Email", type="primary", use_container_width=True):
            if not to.strip():
                st.warning("Please enter a recipient email address.")
            else:
                with st.spinner("Calling backend and n8n email-write workflow..."):
                    response = email_manual_draft(
                        to=to.strip(),
                        subject=subject,
                        body_hint=body_hint,
                    )

                st.subheader("Output")
                st.write(response.get("final_response", response))

                if response.get("tool_results"):
                    with st.expander("Raw tool results"):
                        st.json(response.get("tool_results"))