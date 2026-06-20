"""
gradio_app.py — AutoBiz AI Frontend

Tabs:
  1. Chat
  2. RAG Knowledge Base
  3. Image Generation
  4. Email Automation
  5. Settings / Health

Run:
  python gradio_app.py

Requires FastAPI running:
  uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any

import gradio as gr
import httpx
from dotenv import load_dotenv

load_dotenv()

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000").rstrip("/")
DEFAULT_USER_ID = os.getenv("DEFAULT_USER_ID", "string")

HEADERS: dict[str, str] = {}
TIMEOUT = 180.0


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _default_user() -> str:
    return DEFAULT_USER_ID or "string"


def _new_session() -> str:
    return str(uuid.uuid4())


def _safe_json_response(response: httpx.Response) -> dict[str, Any]:
    try:
        return response.json()
    except Exception:
        return {
            "error": f"Non-JSON response: HTTP {response.status_code}",
            "text": response.text[:1000],
        }


def _get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        response = httpx.get(
            f"{GATEWAY_URL}{path}",
            headers=HEADERS,
            params=params,
            timeout=TIMEOUT,
        )
        return _safe_json_response(response)
    except Exception as exc:
        return {"error": str(exc)}


def _post(
    path: str,
    json_body: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    try:
        if files:
            response = httpx.post(
                f"{GATEWAY_URL}{path}",
                headers=HEADERS,
                files=files,
                data=data,
                timeout=TIMEOUT,
            )
        else:
            response = httpx.post(
                f"{GATEWAY_URL}{path}",
                headers={**HEADERS, "Content-Type": "application/json"},
                json=json_body or {},
                timeout=TIMEOUT,
            )

        return _safe_json_response(response)

    except Exception as exc:
        return {"error": str(exc)}


def _delete(path: str, json_body: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        response = httpx.request(
            "DELETE",
            f"{GATEWAY_URL}{path}",
            headers={**HEADERS, "Content-Type": "application/json"},
            json=json_body or {},
            timeout=TIMEOUT,
        )
        return _safe_json_response(response)
    except Exception as exc:
        return {"error": str(exc)}


def _check_gateway() -> str:
    try:
        response = httpx.get(f"{GATEWAY_URL}/health", timeout=10)
        data = _safe_json_response(response)
        checks = data.get("checks", {})

        lines = [
            f"### Gateway",
            f"- **URL:** `{GATEWAY_URL}`",
            f"- **Status:** `{data.get('status', '?')}`",
            "",
            "### Checks",
        ]

        for key, value in checks.items():
            lines.append(f"- **{key}:** {'✅' if value else '❌'}")

        return "\n".join(lines)

    except Exception as exc:
        return f"❌ Gateway unreachable: {exc}"


# ──────────────────────────────────────────────────────────────────────────────
# Chat tab
# ──────────────────────────────────────────────────────────────────────────────

ChatHistory = list[dict[str, str]]


def chat_stream(message: str, history: ChatHistory | None, user_id: str, session_id: str):
    """
    Stream chat response from FastAPI /chat endpoint.

    Important:
    This uses messages format:
      {"role": "user", "content": "..."}
      {"role": "assistant", "content": "..."}
    """
    message = (message or "").strip()

    if not message:
        yield history or [], session_id, ""
        return

    user_id = (user_id or _default_user()).strip()

    if not session_id:
        session_id = _new_session()

    history = history or []
    history = history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": ""},
    ]

    yield history, session_id, "🔄 Routing..."

    payload = {
        "message": message,
        "user_id": user_id,
        "session_id": session_id,
        "stream": True,
    }

    assistant_text = ""
    intent_badge = ""

    try:
        with httpx.Client(timeout=TIMEOUT) as client:
            with client.stream(
                "POST",
                f"{GATEWAY_URL}/chat",
                headers={**HEADERS, "Content-Type": "application/json"},
                json=payload,
            ) as response:

                if response.status_code >= 400:
                    err = _safe_json_response(response)
                    history[-1]["content"] = f"❌ HTTP {response.status_code}: {err}"
                    yield history, session_id, "error"
                    return

                for line in response.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue

                    try:
                        chunk = json.loads(line[6:])
                    except json.JSONDecodeError:
                        continue

                    event = chunk.get("event")
                    data = chunk.get("data")

                    if event == "intent":
                        data = data or {}
                        confidence = float(data.get("confidence") or 0)
                        intent_badge = (
                            f"**Intent:** `{data.get('intent', '?')}` "
                            f"({confidence:.0%})"
                        )

                    elif event == "token":
                        assistant_text += str(data or "")
                        history[-1]["content"] = assistant_text
                        yield history, session_id, intent_badge

                    elif event == "done":
                        data = data or {}
                        history[-1]["content"] = assistant_text or data.get("full_response", "")
                        yield history, session_id, intent_badge
                        return

                    elif event == "error":
                        history[-1]["content"] = f"❌ {data}"
                        yield history, session_id, "error"
                        return

    except Exception as exc:
        history[-1]["content"] = f"❌ Connection error: {exc}"
        yield history, session_id, "error"


def chat_new_session(user_id: str):
    response = _post("/session/new", json_body={})
    session_id = response.get("session_id", _new_session())
    return [], session_id, "✅ New session started"


# ──────────────────────────────────────────────────────────────────────────────
# RAG tab
# ──────────────────────────────────────────────────────────────────────────────

EXT_MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".txt": "text/plain",
}


def _doc_label(doc: dict[str, Any]) -> str:
    filename = doc.get("filename", "unknown")
    doc_id = doc.get("doc_id", "")
    status = doc.get("status", "")
    chunks = doc.get("chunk_count", 0)
    return f"{filename}  ::  {doc_id}  ::  {status}  ::  {chunks} chunks"


def _doc_id_from_label(label: str) -> str:
    parts = label.split("::")
    if len(parts) >= 2:
        return parts[1].strip()
    return ""


def _format_docs_table(documents: list[dict[str, Any]]) -> list[list[Any]]:
    if not documents:
        return [["—", "No documents uploaded yet", "", "", "", ""]]

    rows: list[list[Any]] = []

    for doc in documents:
        rows.append(
            [
                doc.get("doc_id", ""),
                doc.get("filename", ""),
                doc.get("mime_type", "").split("/")[-1].upper(),
                doc.get("chunk_count", 0),
                doc.get("status", ""),
                (doc.get("uploaded_at") or "")[:19],
            ]
        )

    return rows


def rag_refresh(user_id: str):
    user_id = (user_id or _default_user()).strip()

    response = _get("/rag/documents", params={"user_id": user_id})

    if response.get("error"):
        return (
            f"❌ {response.get('error')}",
            [["—", "Could not load documents", "", "", "", ""]],
            gr.update(choices=[], value=[]),
        )

    documents = response.get("documents", []) or []
    choices = [_doc_label(doc) for doc in documents]

    status = response.get("message") or f"Found {len(documents)} document(s)."

    return (
        status,
        _format_docs_table(documents),
        gr.update(choices=choices, value=[]),
    )


def rag_upload_file(file: Any, user_id: str):
    if file is None:
        status, table, choices = rag_refresh(user_id)
        return "❌ Select a file to upload.", table, choices

    user_id = (user_id or _default_user()).strip()

    file_path = Path(getattr(file, "name", file))
    filename = file_path.name
    ext = file_path.suffix.lower()
    mime_type = EXT_MIME.get(ext, "application/octet-stream")

    try:
        with open(file_path, "rb") as f:
            raw = f.read()

        response = _post(
            "/rag/upload",
            files={"file": (filename, raw, mime_type)},
            data={
                "user_id": user_id,
                "session_id": "",
            },
        )

        refresh_status, table, choices = rag_refresh(user_id)

        if not response.get("success"):
            return (
                f"❌ Upload failed: {response.get('detail') or response.get('error') or response}",
                table,
                choices,
            )

        return (
            response.get("message", "✅ Uploaded successfully."),
            table,
            choices,
        )

    except Exception as exc:
        refresh_status, table, choices = rag_refresh(user_id)
        return f"❌ Upload error: {exc}", table, choices


def rag_query_docs(query: str, top_k: int, user_id: str) -> str:
    query = (query or "").strip()

    if not query:
        return "❌ Enter a question."

    user_id = (user_id or _default_user()).strip()

    response = _post(
        "/rag/query",
        json_body={
            "user_id": user_id,
            "query": query,
            "top_k": int(top_k),
        },
    )

    if not response.get("success"):
        return f"❌ {response.get('detail') or response.get('error') or response}"

    answer = response.get("answer", "")
    references = response.get("references", []) or []

    lines = [
        "## Answer",
        answer or "No answer generated.",
        "",
        "## References",
    ]

    if not references:
        lines.append("No relevant references found in uploaded documents.")
    else:
        for i, ref in enumerate(references, start=1):
            lines.append(f"### Reference {i}")
            lines.append(f"- **Document:** {ref.get('document', 'Unknown')}")
            lines.append(f"- **Page:** {ref.get('page', 'Unknown')}")
            lines.append("")
            lines.append(ref.get("text", ""))
            lines.append("")

    return "\n".join(lines)


def rag_delete_selected(selected_docs: list[str] | None, user_id: str):
    user_id = (user_id or _default_user()).strip()
    selected_docs = selected_docs or []

    if not selected_docs:
        status, table, choices = rag_refresh(user_id)
        return "❌ Select one or more documents to delete.", table, choices

    doc_ids = [_doc_id_from_label(label) for label in selected_docs]
    doc_ids = [doc_id for doc_id in doc_ids if doc_id]

    if not doc_ids:
        status, table, choices = rag_refresh(user_id)
        return "❌ Could not parse selected document IDs.", table, choices

    response = _delete(
        "/rag/delete",
        json_body={
            "user_id": user_id,
            "doc_ids": doc_ids,
        },
    )

    refresh_status, table, choices = rag_refresh(user_id)

    if not response.get("success"):
        return (
            f"❌ Delete issue: {response.get('message') or response.get('detail') or response}",
            table,
            choices,
        )

    return response.get("message", "✅ Deleted selected documents."), table, choices


def rag_delete_all(user_id: str):
    user_id = (user_id or _default_user()).strip()

    response = _delete(
        "/rag/delete",
        json_body={
            "user_id": user_id,
            "delete_all": True,
        },
    )

    refresh_status, table, choices = rag_refresh(user_id)

    if not response.get("success"):
        return (
            f"❌ Delete all issue: {response.get('message') or response.get('detail') or response}",
            table,
            choices,
        )

    return response.get("message", "✅ Deleted all documents."), table, choices


# ──────────────────────────────────────────────────────────────────────────────
# Image tab
# ──────────────────────────────────────────────────────────────────────────────

def image_generate(prompt: str, platform: str, style: str, user_id: str, session_id: str):
    prompt = (prompt or "").strip()

    if not prompt:
        return "❌ Please enter an image prompt.", None

    user_id = (user_id or _default_user()).strip()
    session_id = session_id or _new_session()

    message = (
        f"Create a {platform} image. "
        f"Prompt: {prompt}. "
        f"Style: {style or 'professional, high-quality'}."
    )

    response = _post(
        "/chat/sync",
        json_body={
            "message": message,
            "user_id": user_id,
            "session_id": session_id,
            "stream": False,
        },
    )

    if response.get("error") or response.get("detail"):
        return f"❌ {response.get('detail') or response.get('error')}", None

    preview_url = None

    for tool_result in response.get("tool_results", []) or []:
        data = tool_result.get("data", {}) or {}

        preview_url = (
            data.get("preview_url")
            or data.get("image_url")
            or data.get("url")
            or data.get("drive_url")
        )

        if preview_url:
            break

    return response.get("final_response", str(response)), preview_url


# ──────────────────────────────────────────────────────────────────────────────
# Email tab
# ──────────────────────────────────────────────────────────────────────────────

def email_read_and_draft(limit: int, instructions: str, user_id: str, session_id: str) -> str:
    user_id = (user_id or _default_user()).strip()
    session_id = session_id or _new_session()

    message = (
        f"Read my latest {int(limit)} emails. "
        "Identify which ones need a reply. "
        "For each email that needs a reply, generate a draft reply but do not send it. "
    )

    if instructions and instructions.strip():
        message += f"Additional instructions: {instructions.strip()}"

    response = _post(
        "/chat/sync",
        json_body={
            "message": message,
            "user_id": user_id,
            "session_id": session_id,
            "stream": False,
        },
    )

    return response.get("final_response", str(response))


def email_manual_draft(to: str, subject: str, body_hint: str, user_id: str, session_id: str) -> str:
    to = (to or "").strip()

    if not to:
        return "❌ Please enter recipient email address."

    user_id = (user_id or _default_user()).strip()
    session_id = session_id or _new_session()

    message = f"Draft an email to {to}"

    if subject and subject.strip():
        message += f" with subject '{subject.strip()}'"

    if body_hint and body_hint.strip():
        message += f". Content/instructions: {body_hint.strip()}"

    message += ". Create a draft only, do not send."

    response = _post(
        "/chat/sync",
        json_body={
            "message": message,
            "user_id": user_id,
            "session_id": session_id,
            "stream": False,
        },
    )

    return response.get("final_response", str(response))


# ──────────────────────────────────────────────────────────────────────────────
# UI
# ──────────────────────────────────────────────────────────────────────────────

CSS = """
footer { display: none !important; }
.intent-pill { font-size: 0.82rem; color: #6366f1; font-weight: 600; }
.small-muted { color: #64748b; font-size: 0.88rem; }
"""

with gr.Blocks(title="AutoBiz AI", css=CSS) as demo:
    user_id_state = gr.State(_default_user())
    session_id_state = gr.State(_new_session())

    gr.HTML(
        """
        <div style="text-align:center;padding:18px 0 6px">
            <h1 style="font-size:1.9rem;font-weight:700;color:#4f46e5;margin:0">
                🤖 AutoBiz AI System
            </h1>
            <p style="color:#64748b;margin:4px 0 0">
                Chat · RAG · Image Generation · Email Automation
            </p>
        </div>
        """
    )

    with gr.Tabs():
        # ─────────────────────────────────────────────────────────────
        # Chat
        # ─────────────────────────────────────────────────────────────
        with gr.Tab("💬 Chat"):
            gr.Markdown("Ask the assistant anything. This uses the FastAPI `/chat` streaming endpoint.")

            chatbot = gr.Chatbot(
                label="AutoBiz Assistant",
                height=460,
            )

            intent_out = gr.Markdown("", elem_classes=["intent-pill"])

            with gr.Row():
                chat_in = gr.Textbox(
                    placeholder="Ask anything…",
                    show_label=False,
                    scale=8,
                )
                send_btn = gr.Button("Send ➤", variant="primary", scale=1)

            with gr.Row():
                new_chat_btn = gr.Button("🔄 New Session", size="sm")
                sess_lbl = gr.Textbox(label="Current Session", interactive=False)

            send_btn.click(
                chat_stream,
                [chat_in, chatbot, user_id_state, session_id_state],
                [chatbot, session_id_state, intent_out],
            ).then(lambda: "", outputs=chat_in)

            chat_in.submit(
                chat_stream,
                [chat_in, chatbot, user_id_state, session_id_state],
                [chatbot, session_id_state, intent_out],
            ).then(lambda: "", outputs=chat_in)

            new_chat_btn.click(
                chat_new_session,
                [user_id_state],
                [chatbot, session_id_state, intent_out],
            )

            session_id_state.change(
                lambda s: s[:8] + "…" if s else "",
                session_id_state,
                sess_lbl,
            )

            gr.Examples(
                [
                    "Who are you?",
                    "What can you help me with?",
                    "Create an Instagram image of a luxury car showroom",
                    "Read my latest emails and draft replies",
                ],
                inputs=chat_in,
            )

        # ─────────────────────────────────────────────────────────────
        # RAG
        # ─────────────────────────────────────────────────────────────
        with gr.Tab("📚 RAG Knowledge Base"):
            gr.Markdown(
                "Upload documents, query them with Groq-powered RAG, and delete single/multiple/all documents."
            )

            with gr.Row():
                with gr.Column(scale=1):
                    gr.Markdown("### 📤 Upload")
                    kb_file = gr.File(
                        label="Select document",
                        file_types=[".pdf", ".docx", ".xlsx", ".pptx", ".txt"],
                    )
                    kb_upload_btn = gr.Button("Upload & Process", variant="primary")
                    kb_upload_status = gr.Textbox(label="Upload Status", lines=4, interactive=False)

                    gr.Markdown("### 🔍 Ask Documents")
                    kb_query = gr.Textbox(
                        label="Question",
                        lines=3,
                        placeholder="What does the document say about graphs?",
                    )
                    kb_top_k = gr.Slider(1, 10, value=5, step=1, label="Final top-k references")
                    kb_query_btn = gr.Button("Ask RAG", variant="primary")
                    kb_answer = gr.Markdown(label="Answer")

                with gr.Column(scale=1):
                    gr.Markdown("### 📋 Uploaded Documents")
                    kb_refresh_status = gr.Textbox(label="Document Status", interactive=False)

                    kb_table = gr.Dataframe(
                        headers=["Doc ID", "Filename", "Type", "Chunks", "Status", "Uploaded"],
                        datatype=["str", "str", "str", "number", "str", "str"],
                        row_count=8,
                        column_count=6,
                        interactive=False,
                        wrap=True,
                    )

                    kb_choices = gr.CheckboxGroup(
                        label="Select documents to delete",
                        choices=[],
                    )

                    with gr.Row():
                        kb_refresh_btn = gr.Button("🔄 Refresh")
                        kb_delete_selected_btn = gr.Button("Delete Selected", variant="stop")
                        kb_delete_all_btn = gr.Button("Delete All", variant="stop")

                    kb_delete_status = gr.Textbox(label="Delete Status", lines=3, interactive=False)

            kb_upload_btn.click(
                rag_upload_file,
                [kb_file, user_id_state],
                [kb_upload_status, kb_table, kb_choices],
            )

            kb_query_btn.click(
                rag_query_docs,
                [kb_query, kb_top_k, user_id_state],
                kb_answer,
            )

            kb_refresh_btn.click(
                rag_refresh,
                [user_id_state],
                [kb_refresh_status, kb_table, kb_choices],
            )

            kb_delete_selected_btn.click(
                rag_delete_selected,
                [kb_choices, user_id_state],
                [kb_delete_status, kb_table, kb_choices],
            )

            kb_delete_all_btn.click(
                rag_delete_all,
                [user_id_state],
                [kb_delete_status, kb_table, kb_choices],
            )

            demo.load(
                rag_refresh,
                [user_id_state],
                [kb_refresh_status, kb_table, kb_choices],
            )

        # ─────────────────────────────────────────────────────────────
        # Image Generation
        # ─────────────────────────────────────────────────────────────
        with gr.Tab("🖼️ Image Generation"):
            gr.Markdown(
                "Text-to-image generation. This goes through FastAPI `/chat/sync`, which routes to your n8n image workflow."
            )

            with gr.Row():
                with gr.Column():
                    ig_prompt = gr.Textbox(
                        label="Image Prompt",
                        lines=4,
                        placeholder="A luxury car showroom at golden hour, cinematic lighting...",
                    )
                    ig_platform = gr.Dropdown(
                        ["instagram", "linkedin", "twitter", "banner", "product"],
                        label="Platform",
                        value="instagram",
                    )
                    ig_style = gr.Textbox(
                        label="Style",
                        value="professional, high-quality, modern",
                    )
                    ig_btn = gr.Button("Generate Image", variant="primary")

                with gr.Column():
                    ig_result = gr.Textbox(label="Result", lines=10, interactive=False)
                    ig_preview = gr.Image(label="Preview", height=320)

            ig_btn.click(
                image_generate,
                [ig_prompt, ig_platform, ig_style, user_id_state, session_id_state],
                [ig_result, ig_preview],
            )

        # ─────────────────────────────────────────────────────────────
        # Email
        # ─────────────────────────────────────────────────────────────
        with gr.Tab("📧 Email Automation"):
            gr.Markdown(
                "Email read/write automation through FastAPI `/chat/sync`, routed to your n8n email workflows."
            )

            with gr.Row():
                with gr.Column():
                    gr.Markdown("### 📥 Read Emails + Generate Draft Replies")
                    em_limit = gr.Slider(1, 50, value=10, step=1, label="Emails to inspect")
                    em_instructions = gr.Textbox(
                        label="Extra instructions",
                        lines=4,
                        placeholder="Prioritize urgent emails. Keep replies professional and concise.",
                    )
                    em_read_btn = gr.Button("Read Emails & Draft Replies", variant="primary")
                    em_read_out = gr.Textbox(label="Email Automation Output", lines=16, interactive=False)

                with gr.Column():
                    gr.Markdown("### ✍️ Manual Draft Email")
                    em_to = gr.Textbox(label="To", placeholder="recipient@example.com")
                    em_subject = gr.Textbox(label="Subject")
                    em_body_hint = gr.Textbox(
                        label="Draft instructions",
                        lines=5,
                        placeholder="Tell them the project update is ready and ask for feedback.",
                    )
                    em_draft_btn = gr.Button("Create Draft", variant="primary")
                    em_draft_out = gr.Textbox(label="Draft Output", lines=12, interactive=False)

            em_read_btn.click(
                email_read_and_draft,
                [em_limit, em_instructions, user_id_state, session_id_state],
                em_read_out,
            )

            em_draft_btn.click(
                email_manual_draft,
                [em_to, em_subject, em_body_hint, user_id_state, session_id_state],
                em_draft_out,
            )

        # ─────────────────────────────────────────────────────────────
        # Settings
        # ─────────────────────────────────────────────────────────────
        with gr.Tab("⚙️ Settings / Health"):
            with gr.Row():
                with gr.Column():
                    gr.Markdown("### Identity & Backend")
                    s_user_id = gr.Textbox(label="User ID", value=_default_user())
                    s_gateway = gr.Textbox(label="Gateway URL", value=GATEWAY_URL)
                    s_apply = gr.Button("Apply Settings", variant="primary")
                    s_msg = gr.Textbox(label="Status", interactive=False)

                    def apply_settings(uid: str, gateway: str):
                        global GATEWAY_URL, DEFAULT_USER_ID

                        uid = (uid or "").strip()
                        gateway = (gateway or "").strip().rstrip("/")

                        if not uid:
                            return _default_user(), "❌ User ID cannot be empty."

                        if gateway:
                            GATEWAY_URL = gateway

                        DEFAULT_USER_ID = uid

                        return uid, "✅ Settings applied."

                    s_apply.click(
                        apply_settings,
                        [s_user_id, s_gateway],
                        [user_id_state, s_msg],
                    )

                with gr.Column():
                    gr.Markdown("### Health")
                    h_btn = gr.Button("Check FastAPI Health")
                    h_out = gr.Markdown()
                    h_btn.click(_check_gateway, [], h_out)

                    gr.Markdown("### Session")
                    s_session = gr.Textbox(label="Current Session ID", interactive=False)
                    s_new = gr.Button("New Session")
                    s_new.click(_new_session, [], session_id_state)
                    session_id_state.change(lambda s: s, session_id_state, s_session)

    gr.HTML(
        """
        <div style="text-align:center;padding:10px;color:#94a3b8;font-size:0.78rem">
            AutoBiz AI · FastAPI + LangChain RAG + Pinecone + Supabase + n8n
        </div>
        """
    )


if __name__ == "__main__":
    print("\n🚀 AutoBiz Gradio  →  http://localhost:7860")
    print(f"   Gateway : {GATEWAY_URL}")
    print(f"   User ID : {_default_user()}\n")

    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.getenv("GRADIO_PORT", "7860")),
        share=False,
        show_error=True,
    )