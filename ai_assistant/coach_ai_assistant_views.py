from django.conf import settings
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.statuses import is_approved_coach_approval_status
from ai_assistant.coach_ai_assistant_serializers import (
    AIActionConfirmRequestSerializer,
    AIChatContinueRequestSerializer,
    AIChatMessageListQuerySerializer,
    AIChatRequestSerializer,
    AIChatThreadListQuerySerializer,
)
from ai_assistant.models import AIChatMessage, AIChatThread
from ai_assistant.services.coach_ai_assistant_groq import (
    GroqConfigurationError,
    GroqServiceUnavailable,
    GroqTimeout,
)
from ai_assistant.services.coach_ai_assistant_html import (
    render_answer_html,
    render_plan_options_html,
)
from ai_assistant.services.coach_ai_assistant_players import (
    build_select_player_actions,
    format_player_names,
    resolve_coach_player_targets,
)
from ai_assistant.services.coach_ai_assistant_plans import (
    AIPlanDraftExpired,
    AIPlanDraftPermissionDenied,
    AIPlanInvalidResponse,
    AIPlanInvalidSelection,
    AIPlanOptionCountOutOfRange,
    create_training_plan_from_draft_option,
    generate_plan_options_for_players,
    is_plan_suggestion_request,
    parse_requested_plan_option_count,
    parse_requested_plan_date_range,
)
from ai_assistant.services.user_ai_assistant_chat import generate_chatbot_answer_with_mode
from ai_assistant.services.user_ai_assistant_history import (
    format_recent_thread_messages,
    get_user_chat_thread_or_404,
    record_chat_exchange,
    serialize_chat_message,
    serialize_chat_thread,
    serialize_chat_thread_list_item,
)
from training.serializers.training_plans import TrainingPlanCreateResultSerializer


class AIChatView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return _handle_chat_post(request)


def _handle_chat_post(request, *, path_chat_id=None):
    serializer_class = AIChatContinueRequestSerializer if path_chat_id else AIChatRequestSerializer
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    message = data["message"]
    chat_id = path_chat_id or data.get("chat_id")
    thread = get_user_chat_thread_or_404(user=request.user, chat_id=chat_id)
    conversation_history = format_recent_thread_messages(thread)

    disabled_response = _disabled_or_missing_key_response()
    if disabled_response is not None:
        return disabled_response

    if not is_plan_suggestion_request(message):
        try:
            chat_result = generate_chatbot_answer_with_mode(
                user=request.user,
                message=message,
                conversation_history=conversation_history,
            )
        except GroqConfigurationError:
            return Response(
                {"detail": "Missing GROQ_API_KEY."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except GroqTimeout:
            return Response(
                {"detail": "Groq request timed out."},
                status=status.HTTP_504_GATEWAY_TIMEOUT,
            )
        except GroqServiceUnavailable as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        answer = chat_result["answer"]
        html = render_answer_html(answer)
        return _successful_chat_response(
            user=request.user,
            thread=thread,
            user_message=message,
            answer=answer,
            html=html,
            mode=chat_result["mode"],
            suggested_questions=_suggested_questions(request.user, mode="chat"),
        )

    _ensure_approved_coach(request.user)
    try:
        option_count = parse_requested_plan_option_count(message)
    except AIPlanOptionCountOutOfRange:
        answer = "I can draft between 1 and 5 training plan options. Please ask for a number in that range."
        html = render_answer_html(answer)
        return _successful_chat_response(
            user=request.user,
            thread=thread,
            user_message=message,
            answer=answer,
            html=html,
            mode=AIChatMessage.MODE_CLARIFICATION,
            suggested_questions=_suggested_questions(request.user, mode="plan_count"),
        )

    player_resolution = resolve_coach_player_targets(coach_user=request.user, message=message)
    if player_resolution["status"] == "no_match":
        name_hint = player_resolution.get("name_hint")
        answer = (
            f"I could not find {name_hint} in your roster. Please include the player's full name."
            if name_hint
            else "I could not find that player in your roster. Please include the player's full name."
        )
        html = render_answer_html(answer)
        return _successful_chat_response(
            user=request.user,
            thread=thread,
            user_message=message,
            answer=answer,
            html=html,
            mode=AIChatMessage.MODE_CLARIFICATION,
            suggested_questions=_suggested_questions(request.user, mode="no_player"),
        )
    if player_resolution["status"] == "ambiguous":
        name_hint = player_resolution.get("name_hint")
        answer = (
            f"I found more than one match for {name_hint}. Please choose the player before I draft plans."
            if name_hint
            else "I found more than one matching player. Please choose the player before I draft plans."
        )
        html = render_answer_html(answer)
        return _successful_chat_response(
            user=request.user,
            thread=thread,
            user_message=message,
            answer=answer,
            html=html,
            mode=AIChatMessage.MODE_CLARIFICATION,
            actions=build_select_player_actions(player_resolution["profiles"]),
            suggested_questions=_suggested_questions(request.user, mode="multiple_players"),
        )

    try:
        player_profiles = player_resolution["profiles"]
        requested_date_range = parse_requested_plan_date_range(message)
        draft, options = generate_plan_options_for_players(
            coach_user=request.user,
            player_profiles=player_profiles,
            requested_date_range=requested_date_range,
            option_count=option_count,
            conversation_history=conversation_history,
        )
    except GroqConfigurationError:
        return Response(
            {"detail": "Missing GROQ_API_KEY."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except GroqTimeout:
        return Response(
            {"detail": "Groq request timed out."},
            status=status.HTTP_504_GATEWAY_TIMEOUT,
        )
    except GroqServiceUnavailable as exc:
        return Response(
            {"detail": str(exc)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except AIPlanInvalidResponse as exc:
        return Response(
            {"detail": "Groq returned an invalid plan response.", "error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    player_name = format_player_names(player_profiles)
    option_total = len(options)
    answer = f"I drafted {option_total} training plan {_option_word(option_total)} for {player_name}."
    actions = [
        {
            "type": "select_plan_option",
            "label": f"Use {option['title']}",
            "draft_id": str(draft.draft_id),
            "option_id": option["option_id"],
            "requires_confirmation": True,
        }
        for option in options
    ]
    html = render_plan_options_html(player_name=player_name, options=options)
    return _successful_chat_response(
        user=request.user,
        thread=thread,
        user_message=message,
        answer=answer,
        html=html,
        mode=AIChatMessage.MODE_PLAN_DRAFT,
        actions=actions,
        suggested_questions=_suggested_questions(
            request.user,
            mode="plan",
            player_name=player_name,
            option_count=option_total,
        ),
    )


class AIChatThreadListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = AIChatThreadListQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        limit = serializer.validated_data["limit"]
        before = serializer.validated_data.get("before")

        queryset = AIChatThread.objects.filter(user=request.user).order_by("-updated_at")
        if before is not None:
            queryset = queryset.filter(updated_at__lt=before)

        rows = list(queryset[: limit + 1])
        results = rows[:limit]
        next_before = serialize_chat_thread(results[-1])["updated_at"] if len(rows) > limit and results else None
        return Response(
            {
                "results": [serialize_chat_thread_list_item(thread) for thread in results],
                "next_before": next_before,
            }
        )


class AIChatThreadDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_id):
        serializer = AIChatMessageListQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        limit = serializer.validated_data["limit"]
        before = serializer.validated_data.get("before")
        thread = get_user_chat_thread_or_404(user=request.user, chat_id=chat_id)

        queryset = thread.messages.order_by("-created_at", "role")
        if before is not None:
            queryset = queryset.filter(created_at__lt=before)

        rows = list(queryset[: limit + 1])
        messages = rows[:limit]
        messages.reverse()
        next_before = serialize_chat_message(messages[0])["created_at"] if len(rows) > limit and messages else None
        return Response(
            {
                "chat": {
                    "chat_id": str(thread.chat_id),
                    "title": thread.title,
                },
                "messages": [serialize_chat_message(message) for message in messages],
                "next_before": next_before,
            }
        )

    def post(self, request, chat_id):
        return _handle_chat_post(request, path_chat_id=chat_id)


class AIActionConfirmView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AIActionConfirmRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if not getattr(settings, "AI_ASSISTANT_ENABLED", False):
            return Response(
                {"detail": "AI assistant is disabled"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        _ensure_approved_coach(request.user)
        try:
            result = create_training_plan_from_draft_option(
                coach_user=request.user,
                draft_id=data["draft_id"],
                selected_option_id=data["selected_option_id"],
            )
        except AIPlanDraftExpired:
            return Response({"detail": "Draft has expired."}, status=status.HTTP_400_BAD_REQUEST)
        except AIPlanDraftPermissionDenied:
            return Response({"detail": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)
        except AIPlanInvalidSelection:
            return Response({"detail": "Invalid selected option."}, status=status.HTTP_400_BAD_REQUEST)
        except AIPlanInvalidResponse as exc:
            return Response(
                {"detail": "Validation failed.", "error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "status": "success",
                **TrainingPlanCreateResultSerializer(result).data,
            },
            status=status.HTTP_201_CREATED,
        )


def _successful_chat_response(
    *,
    user,
    thread,
    user_message,
    answer,
    html,
    mode,
    actions=None,
    suggested_questions=None,
):
    thread = record_chat_exchange(
        user=user,
        thread=thread,
        user_message=user_message,
        assistant_answer=answer,
        assistant_html=html,
        mode=mode,
    )
    return Response(
        _mobile_response(
            answer=answer,
            html=html,
            chat=serialize_chat_thread(thread),
            actions=actions,
            suggested_questions=suggested_questions,
        )
    )


def _mobile_response(*, answer, html, chat=None, actions=None, suggested_questions=None):
    return {
        "chat": chat,
        "answer": answer,
        "render_type": "html",
        "html": html,
        "cards": [],
        "actions": actions or [],
        "suggested_questions": (suggested_questions or _default_suggested_questions())[:3],
    }


def _suggested_questions(user, *, mode, player_name=None, option_count=3):
    if mode == "plan" and player_name:
        return [
            f"Suggest {option_count} recovery plans for {player_name}",
            f"Suggest {option_count} speed plans for {player_name}",
            "How should I choose between these plans?",
        ]

    if mode == "plan_count":
        return [
            "Suggest 2 plans for one of my players",
            "Suggest 3 training plans for one of my players",
            "Suggest 5 recovery plans for one of my players",
        ]

    if mode == "no_player":
        return [
            "Suggest 3 plans using the player's full name",
            "What can you help me do as a coach?",
            "How should I structure this week's training?",
        ]

    if mode == "multiple_players":
        return [
            "Suggest 3 plans using the full player name",
            "What details can help identify the player?",
            "How should I choose a plan focus?",
        ]

    if hasattr(user, "player_profile"):
        return [
            "What should I focus on today?",
            "How should I recover after training?",
            "What should I ask my coach about my progress?",
        ]

    if hasattr(user, "coach_profile"):
        return [
            "Suggest 3 training plans for one of my players",
            "How should I structure this week's training?",
            "What can you help me do as a coach?",
        ]

    return _default_suggested_questions()


def _default_suggested_questions():
    return [
        "What can you help me with?",
        "How should I plan training this week?",
        "How can I improve recovery?",
    ]


def _option_word(count):
    return "option" if count == 1 else "options"


def _disabled_or_missing_key_response():
    if not getattr(settings, "AI_ASSISTANT_ENABLED", False):
        return Response(
            {"detail": "AI assistant is disabled"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if not getattr(settings, "GROQ_API_KEY", ""):
        return Response(
            {"detail": "Missing GROQ_API_KEY."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return None


def _ensure_approved_coach(user):
    if not hasattr(user, "coach_profile"):
        raise PermissionDenied("AI assistant plan actions are available for coaches.")
    if not is_approved_coach_approval_status(user.coach_profile.approval_status):
        raise PermissionDenied("Coach account is not approved.")
