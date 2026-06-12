import json
import re

from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import NotFound

from ai_assistant.models import AIChatMessage, AIChatThread
from ai_assistant.services.coach_ai_assistant_groq import GroqChatClient
from ai_assistant.services.response_parser import strip_thinking


DEFAULT_TITLE = "New AI Chat"
TITLE_MAX_CHARS = 60
PREVIEW_MAX_CHARS = 240


def get_user_chat_thread_or_404(*, user, chat_id):
    if not chat_id:
        return None
    try:
        return AIChatThread.objects.get(chat_id=chat_id, user=user)
    except AIChatThread.DoesNotExist as exc:
        raise NotFound("Chat not found.") from exc


def format_recent_thread_messages(thread):
    if thread is None:
        return ""

    max_messages = int(getattr(settings, "AI_CHAT_HISTORY_MAX_PROMPT_MESSAGES", 12))
    max_chars = int(getattr(settings, "AI_CHAT_HISTORY_MAX_PROMPT_CHARS", 4000))
    messages = list(thread.messages.order_by("-created_at", "role")[:max_messages])
    messages.reverse()

    lines = []
    for message in messages:
        label = "User" if message.role == AIChatMessage.ROLE_USER else "Assistant"
        content = _compact_text(message.content)
        if content:
            lines.append(f"{label}: {content}")

    history = "\n".join(lines).strip()
    if len(history) <= max_chars:
        return history
    return history[-max_chars:].lstrip()


def record_chat_exchange(*, user, thread, user_message, assistant_answer, assistant_html, mode):
    if thread is not None and thread.user_id != user.id:
        raise NotFound("Chat not found.")

    with transaction.atomic():
        if thread is None:
            title = build_chat_title(user_message=user_message, assistant_answer=assistant_answer)
            thread = AIChatThread.objects.create(
                user=user,
                title=title,
                last_message_preview=_preview(user_message),
            )

        AIChatMessage.objects.create(
            thread=thread,
            role=AIChatMessage.ROLE_USER,
            content=user_message,
        )
        AIChatMessage.objects.create(
            thread=thread,
            role=AIChatMessage.ROLE_ASSISTANT,
            content=assistant_answer,
            html=assistant_html or "",
            mode=mode or AIChatMessage.MODE_CHAT,
        )
        thread.last_message_preview = _preview(user_message)
        thread.save(update_fields=["last_message_preview", "updated_at"])
        return thread


def build_chat_title(*, user_message, assistant_answer):
    try:
        title = generate_chat_title(user_message=user_message, assistant_answer=assistant_answer)
    except Exception:
        title = ""
    title = _clean_title(title)
    return title or fallback_chat_title(user_message)


def generate_chat_title(*, user_message, assistant_answer):
    system_prompt = (
        "You name XpertForma AI chat threads. Return only one concise title. "
        "Use 3 to 6 words. Do not include quotes, markdown, punctuation-only text, or explanations."
    )
    user_prompt = json.dumps(
        {
            "first_user_message": str(user_message or "")[:1000],
            "first_assistant_answer": str(assistant_answer or "")[:1000],
            "rules": [
                "Return the title only.",
                "Prefer football training language when relevant.",
                "Do not include private IDs or action payloads.",
            ],
        },
        ensure_ascii=True,
    )
    return GroqChatClient().chat_text(system_prompt=system_prompt, user_prompt=user_prompt)


def fallback_chat_title(user_message):
    title = _clean_title(user_message)
    if not title:
        return DEFAULT_TITLE
    return title


def serialize_chat_thread(thread):
    return {
        "chat_id": str(thread.chat_id),
        "title": thread.title,
        "created_at": _iso_datetime(thread.created_at),
        "updated_at": _iso_datetime(thread.updated_at),
    }


def serialize_chat_thread_list_item(thread):
    return {
        **serialize_chat_thread(thread),
        "last_message_preview": _latest_user_message_preview(thread),
    }


def serialize_chat_message(message):
    payload = {
        "message_id": str(message.message_id),
        "role": message.role,
        "content": message.content,
        "created_at": _iso_datetime(message.created_at),
    }
    if message.role == AIChatMessage.ROLE_ASSISTANT:
        payload["html"] = message.html
        payload["mode"] = message.mode or AIChatMessage.MODE_CHAT
    return payload


def _clean_title(value):
    title = strip_thinking(value)
    title = re.sub(r"^```(?:text)?\s*", "", title, flags=re.IGNORECASE)
    title = re.sub(r"\s*```$", "", title)
    title = re.sub(r"\s+", " ", title).strip(" \"'`*_-.")
    if not title:
        return ""
    return title[:TITLE_MAX_CHARS].rstrip(" \"'`*_-.")


def _compact_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _preview(value):
    text = _compact_text(value)
    if len(text) <= PREVIEW_MAX_CHARS:
        return text
    return f"{text[: PREVIEW_MAX_CHARS - 1].rstrip()}..."


def _latest_user_message_preview(thread):
    latest_user_message = (
        thread.messages
        .filter(role=AIChatMessage.ROLE_USER)
        .order_by("-created_at")
        .first()
    )
    if latest_user_message is None:
        return thread.last_message_preview
    return _preview(latest_user_message.content)


def _iso_datetime(value):
    if value is None:
        return None
    return value.isoformat().replace("+00:00", "Z")
