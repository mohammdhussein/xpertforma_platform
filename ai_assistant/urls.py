from django.urls import path

from ai_assistant.coach_ai_assistant_views import (
    AIActionConfirmView,
    AIChatThreadDetailView,
    AIChatThreadListView,
    AIChatView,
)


urlpatterns = [
    path("chat/", AIChatView.as_view(), name="ai-chat"),
    path("chat", AIChatView.as_view(), name="ai-chat"),
    path("chats/", AIChatThreadListView.as_view(), name="ai-chat-list"),
    path("chats", AIChatThreadListView.as_view(), name="ai-chat-list"),
    path("chats/<uuid:chat_id>/", AIChatThreadDetailView.as_view(), name="ai-chat-detail"),
    path("chats/<uuid:chat_id>", AIChatThreadDetailView.as_view(), name="ai-chat-detail"),
    path("actions/confirm/", AIActionConfirmView.as_view(), name="ai-actions-confirm"),
    path("actions/confirm", AIActionConfirmView.as_view(), name="ai-actions-confirm"),
]
