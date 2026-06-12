import uuid

from django.conf import settings
from django.db import models


class AIPlanDraft(models.Model):
    draft_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    coach = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_plan_drafts",
    )
    player = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_plan_drafts_as_player",
    )
    target_players = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="ai_plan_drafts_as_target",
        blank=True,
    )
    options = models.JSONField(default=list)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["coach", "expires_at"]),
            models.Index(fields=["player", "expires_at"]),
        ]
        ordering = ["-created_at"]


class AIChatThread(models.Model):
    chat_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_chat_threads",
    )
    title = models.CharField(max_length=120)
    last_message_preview = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "-updated_at"], name="ai_assistan_user_id_2dcd69_idx"),
            models.Index(fields=["updated_at"], name="ai_assistan_updated_d6b812_idx"),
        ]
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title


class AIChatMessage(models.Model):
    ROLE_USER = "USER"
    ROLE_ASSISTANT = "ASSISTANT"
    ROLE_CHOICES = [
        (ROLE_USER, "User"),
        (ROLE_ASSISTANT, "Assistant"),
    ]

    MODE_CHAT = "CHAT"
    MODE_BACKEND_DATA = "BACKEND_DATA"
    MODE_PLAN_DRAFT = "PLAN_DRAFT"
    MODE_CLARIFICATION = "CLARIFICATION"
    MODE_CHOICES = [
        (MODE_CHAT, "Chat"),
        (MODE_BACKEND_DATA, "Backend data"),
        (MODE_PLAN_DRAFT, "Plan draft"),
        (MODE_CLARIFICATION, "Clarification"),
    ]

    message_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    thread = models.ForeignKey(
        AIChatThread,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    html = models.TextField(blank=True)
    mode = models.CharField(max_length=30, choices=MODE_CHOICES, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["thread", "created_at"], name="ai_assistan_thread__598c15_idx"),
        ]
        ordering = ["created_at"]
