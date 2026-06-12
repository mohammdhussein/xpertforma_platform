# XpertForma Diagram Generation Context

Use this as source material to generate these diagrams:

- Use-Case UML Diagram
- Class UML Diagram
- AI Chat Sequence Diagram
- Training Workflow Activity Diagram
- Detailed Database ER Diagram

Preferred output format: Mermaid or PlantUML. Keep names close to the Django model/API names below.

## System Summary

XpertForma Platform is a Django REST API backend for a sports/football training management platform.

Main modules:

- `accounts`: users, roles, coach/player/admin auth, profiles, coach approval, player invitations.
- `training`: training plans, sessions, assignments, session lifecycle, attendance, player check-ins, weekly load, AI insights.
- `organizations`: clubs and teams.
- `ai_assistant`: authenticated AI chat, ChatGPT-style chat threads/history, backend-data answers, Groq integration, AI-generated training-plan drafts, plan confirmation.
- `website`: public landing page and server-rendered staff/admin panel.

Authentication:

- JWT via SimpleJWT for API/mobile.
- Session authentication also used for staff/admin web panel.
- Coach accounts must be approved before coach-only functionality.

Important API convention:

- Any API player object should expose `position` as an object.
- Any API player object should include `avatar_url`.

## Actors For Use-Case UML

Actors:

- Guest/Public Visitor
- Player
- Coach
- Admin/Staff
- AI Provider/Groq
- Email Service

Use cases for Guest/Public Visitor:

- View public landing page.
- Register as coach.
- Complete invited player password setup.
- Login.

Use cases for Player:

- Login/logout/refresh token.
- View user info.
- View positions.
- View/update own player profile.
- View player home dashboard.
- View assigned training plans/sessions.
- View performance history.
- View sessions count.
- Check whether today's check-in was submitted.
- Submit today's check-in.
- Update today's check-in.
- Ask AI assistant general/backend-data questions.

Use cases for Coach:

- Login/logout/refresh token.
- View coach dashboard.
- Create player and send password setup invite.
- View roster/player list.
- View player profile/progress.
- Update player state such as ACTIVE or INJURED.
- List training plans by date range.
- Create training plan with sessions and assigned players.
- Retrieve training plan screen/details.
- Update training plan metadata.
- View training session details.
- Start session and mark present players.
- End session.
- Ask AI assistant.
- Ask AI assistant to suggest 1 to 5 training plan options.
- Confirm selected AI plan option to create a real training plan.

Use cases for Admin/Staff:

- Staff login/logout.
- View staff dashboard.
- View pending coach requests.
- Approve coach.
- Reject coach with optional reason.
- View coaches.
- Toggle coach active status.
- View players.
- Change user password.
- Use API admin coach approval endpoints.

External/service use cases:

- Email Service sends invited player password setup email.
- Groq generates AI chat answers and structured training-plan option JSON.

Recommended UML relationships:

- `Register as coach` leads to `Pending coach approval`.
- `Approve coach` enables coach-only use cases.
- `Create player` includes `Create password setup token` and may include `Send invitation email`.
- `Start session` includes `Validate plan ownership`, `Validate present players assigned to plan`, and `Create/update attendance`.
- `Ask AI assistant to suggest training plans` includes `Resolve coach roster target`, `Call Groq`, `Validate/repair plan JSON`, and `Save AIPlanDraft`.
- `Confirm selected AI plan option` includes `Validate draft`, `Validate coach/player access`, and `Create training plan`.

## Class UML Diagram Details

Core model classes and key fields:

### accounts

`User`

- `id: UUID PK`
- `first_name: string`
- `last_name: string`
- `email: email unique`
- `phone: string nullable`
- `date_of_birth: date nullable`
- `created_at: datetime`
- `last_login_at: datetime nullable`
- `last_seen_at: datetime nullable`
- `is_active: bool`
- `is_staff: bool`
- property `name`

`UserManager`

- `create_user(email, password, **extra)`
- `create_superuser(email, password, **extra)`

`Role`

- `role_id: int PK`
- `role_name: string unique`

`UserRole`

- `user: FK User`
- `role: FK Role`
- unique `(user, role)`

`CoachProfile`

- `user: OneToOne User`
- `certificate_image: image nullable`
- `phone_number: string nullable`
- `approval_status: PENDING|APPROVED|REJECTED`
- `approved_at: datetime nullable`
- `approved_by: FK User nullable`
- `rejection_reason: text`

`Position`

- `id: smallint PK`
- `name: string unique`
- `code: string unique`
- `category: string`

`PlayerProfile`

- `user: OneToOne User PK`
- `coach: FK User nullable`
- `height_cm: float nullable`
- `weight_kg: float nullable`
- `foot: RIGHT|LEFT|BOTH nullable`
- `state: ACTIVE|INJURED`
- `expected_return_date: date nullable`
- `position: FK Position nullable`
- `fitness_level: string`
- `login_status: FIRST_LOGIN|COMPLETE`
- `avatar: image nullable`
- `team: FK Team nullable`

`PlayerPerformanceSnapshot`

- `id: int PK`
- `player: FK User`
- `recorded_by: FK User nullable`
- `recorded_at: datetime`
- `speed: 0..100 nullable`
- `stamina: 0..100 nullable`
- `strength: 0..100 nullable`
- `skills: 0..100 nullable`
- `note: text`
- `focus_area_override: string`

`ManagerProfile`

- `user: OneToOne User PK`
- `club: FK Club`

`PasswordSetupToken`

- `id: int PK`
- `user: FK User`
- `token: string unique`
- `purpose: SET_PASSWORD`
- `is_used: bool`
- `expires_at: datetime`
- `created_at: datetime`

### organizations

`Club`

- `club_id: UUID PK`
- `name: string`
- `location: string`
- `subscription_status: string`

`Team`

- `team_id: UUID PK`
- `club: FK Club`
- `name: string`
- `age_group: string`

### training

`TrainingPlan`

- `plan_id: UUID PK`
- `creator: FK User`
- `title: string`
- `description: text`
- `start_date: date`
- `end_date: date`
- `status: DRAFT|PUBLISHED|ACTIVE`
- `players: M2M User through TrainingPlanPlayer`
- method/property `duration_days`

`TrainingSession`

- `session_id: UUID PK`
- `plan: FK TrainingPlan`
- `title: string`
- `session_date: date`
- `session_type: GROUP|TEAM|INDIVIDUAL`
- `start_time: time nullable`
- `end_time: time nullable`
- `notes: text`
- `intensity: LOW|MEDIUM|HIGH`
- `location: string`
- `squad_size: int nullable`

`TrainingPlanPlayer`

- `id: int PK`
- `plan: FK TrainingPlan`
- `player: FK User`
- `assigned_by: FK User nullable`
- `assigned_at: datetime`
- unique `(plan, player)`

`PlayerSessionProgress`

- `id: UUID PK`
- `player: FK User`
- `session: FK TrainingSession`
- `status: NOT_STARTED|IN_PROGRESS|COMPLETED`
- `updated_at: datetime`
- unique `(player, session)`

`SessionLifecycle`

- `session: OneToOne TrainingSession PK`
- `status: NOT_STARTED|IN_PROGRESS|COMPLETED`
- `started_at: datetime nullable`
- `started_by: FK User nullable`
- `ended_at: datetime nullable`
- `ended_by: FK User nullable`

`SessionAttendance`

- `id: UUID PK`
- `session: FK TrainingSession`
- `player: FK User`
- `status: PRESENT|LATE`
- `marked_by: FK User nullable`
- `marked_at: datetime`
- unique `(session, player)`

`PlayerCheckin`

- `id: UUID PK`
- `player: FK User`
- `date: date`
- `sleep_hours: decimal`
- `sleep_quality: POOR|FAIR|GOOD|GREAT`
- `mood: int 1..5`
- `sore_zones: string[]`
- `readiness_score: int`
- `created_at: datetime`
- `updated_at: datetime`
- unique `(player, date)`

`WeeklyLoad`

- `id: UUID PK`
- `player: FK User`
- `week_start: date`
- `distance_km: decimal`
- `acute_load: int`
- `chronic_load: int`
- `sessions_completed: int`
- `sessions_planned: int`
- `streak_days: int`
- `top_sprint_kmh: decimal nullable`
- `top_sprint_pb_kmh: decimal nullable`
- unique `(player, week_start)`

`AIInsight`

- `id: UUID PK`
- `player: FK User`
- `date: date`
- `tag: LOAD|INTENSITY|RECOVERY`
- `text: text`
- `created_at: datetime`
- unique `(player, date, tag)`

### ai_assistant

`AIPlanDraft`

- `draft_id: UUID PK`
- `coach: FK User`
- `player: FK User`
- `target_players: M2M User`
- `options: JSON`
- `expires_at: datetime`
- `created_at: datetime`

`AIChatThread`

- `chat_id: UUID PK`
- `user: FK User`
- `title: string`
- `last_message_preview: string`
- `created_at: datetime`
- `updated_at: datetime`

`AIChatMessage`

- `message_id: UUID PK`
- `thread: FK AIChatThread`
- `role: USER|ASSISTANT`
- `content: text`
- `html: text`
- `mode: CHAT|BACKEND_DATA|PLAN_DRAFT|CLARIFICATION`
- `created_at: datetime`

Service/controller classes or grouped functions to include if you want more than pure data models:

- `AIChatView`: handles POST `/api/ai/chat/`.
- `AIChatThreadListView`: handles GET `/api/ai/chats/`.
- `AIChatThreadDetailView`: handles GET and POST `/api/ai/chats/{chat_id}/`.
- `AIActionConfirmView`: handles POST `/api/ai/actions/confirm/`.
- `GroqChatClient`: calls Groq for text or JSON.
- `generate_chatbot_answer`: routes normal chat/backend-data questions.
- `record_chat_exchange`: saves successful user and assistant messages to a chat thread.
- `format_recent_thread_messages`: prepares recent thread messages as safe prompt context.
- `build_backend_context`: gathers permission-scoped app data.
- `generate_plan_options_for_players`: asks Groq for structured plan options and saves `AIPlanDraft`.
- `create_training_plan_from_draft_option`: validates draft and creates `TrainingPlan`.
- `create_coach_training_plan`: validates plan/sessions/assignees and saves plan data.
- `start_session` and `end_session`: manage session lifecycle and attendance.
- `submit_checkin`, `update_today_checkin`, `compute_readiness_score`: manage player check-ins.

Important class relationships:

- `UserManager` creates `User`.
- `User` 1 -- 0..1 `CoachProfile`.
- `User` 1 -- 0..1 `PlayerProfile`.
- `User` 1 -- 0..1 `ManagerProfile`.
- `User` M -- N `Role` through `UserRole`.
- `CoachProfile.approved_by` points to admin/staff `User`.
- Coach `User` 1 -- 0..N `PlayerProfile` through `PlayerProfile.coach`.
- `Position` 1 -- 0..N `PlayerProfile`.
- `Club` 1 -- 0..N `Team`.
- `Team` 1 -- 0..N `PlayerProfile`.
- `Club` 1 -- 0..N `ManagerProfile`.
- Coach `User` 1 -- 0..N `TrainingPlan` through `TrainingPlan.creator`.
- `TrainingPlan` 1 -- 0..N `TrainingSession`.
- `TrainingPlan` M -- N player `User` through `TrainingPlanPlayer`.
- `TrainingSession` 1 -- 0..1 `SessionLifecycle`.
- `TrainingSession` M -- N player `User` through `SessionAttendance`.
- `TrainingSession` M -- N player `User` through `PlayerSessionProgress`.
- Player `User` 1 -- 0..N `PlayerCheckin`, `WeeklyLoad`, `AIInsight`, `PlayerPerformanceSnapshot`.
- Coach `User` 1 -- 0..N `AIPlanDraft`; `AIPlanDraft` targets one or more player `User` records.
- User 1 -- 0..N `AIChatThread`.
- `AIChatThread` 1 -- 0..N `AIChatMessage`.

## AI Chat Sequence Diagram

Participants:

- Mobile App
- AIChatView
- AIChatRequestSerializer
- Chat History Service
- AIChatThread
- AIChatMessage
- Settings
- Authenticated User
- Plan Request Detector
- Backend Data Router
- Context Builder
- Fast Answer Service
- Prompt Builder
- GroqChatClient
- Response Parser
- AIPlanDraft
- TrainingPlan Service
- Database

Main chat flow:

1. Mobile App sends `POST /api/ai/chat/` with JWT and body `{message, response_format: "html", chat_id?}`.
2. `AIChatView` checks authentication.
3. `AIChatRequestSerializer` validates only supported fields, including optional `chat_id`.
4. If `chat_id` is provided, Chat History Service validates the thread belongs to the authenticated user and loads recent `AIChatMessage` rows as prompt context.
5. View checks `AI_ASSISTANT_ENABLED` and `GROQ_API_KEY`.
6. If message is not a plan-suggestion request, view calls `generate_chatbot_answer`.
7. `generate_chatbot_answer` first checks if message contains app-data keywords.
8. If backend-data related:
   - `route_backend_data_question` detects data sources, target, time range, question type.
   - `build_backend_context` loads permission-scoped context based on role: PLAYER, COACH, or ADMIN.
   - `build_fast_backend_response` may return direct answer for simple factual questions.
   - Otherwise `build_backend_data_prompts` prepares prompts, includes recent conversation when available, and `GroqChatClient.chat_json` calls Groq.
   - `parse_ai_response` extracts answer.
9. If not backend-data related, `build_chatbot_prompts` builds normal chat prompts, includes recent conversation when available, and `GroqChatClient.chat_text` calls Groq.
10. Chat History Service creates a new `AIChatThread` when `chat_id` was omitted, generates a title with Groq with fallback to the first message, and saves one USER and one ASSISTANT `AIChatMessage`.
11. View wraps response as mobile payload:
   - `chat`
   - `answer`
   - `render_type: html`
   - `html`
   - `cards: []`
   - `actions: []`
   - `suggested_questions`
12. Mobile App displays HTML answer and suggested questions, stores `chat.chat_id`, and uses it for follow-up messages in the same thread.

Plan-suggestion branch:

1. If message asks to suggest/create/generate/build/recommend/prepare/make plans, `AIChatView` treats it as a plan request.
2. View requires user to be an approved coach.
3. Parse requested option count; allowed range is 1 to 5; default is 3.
4. Resolve player target from the signed-in coach roster.
5. If no match, return clarification response.
6. If ambiguous, return response with `select_player` actions.
7. Parse optional date range from message.
8. `generate_plan_options_for_players` builds player context and Groq JSON prompt, including recent thread messages when a `chat_id` was provided.
9. `GroqChatClient.chat_json` requests structured JSON plan options.
10. `parse_plan_options` validates exact count, option ids, dates, sessions, times, `session_type`, and `intensity`.
11. If validation fails once, repair prompts are sent to Groq and parsed again.
12. Save `AIPlanDraft` with coach, first player, target players, options JSON, expiration.
13. Chat History Service saves the successful plan-draft response to `AIChatMessage` with mode `PLAN_DRAFT`.
14. Return chat metadata, answer, rendered plan-options HTML, and `select_plan_option` actions with `draft_id` and `option_id`.

Chat history branch:

1. Mobile App calls `GET /api/ai/chats/` to list saved chat threads for the authenticated user.
2. `AIChatThreadListView` returns newest threads first with `chat_id`, title, latest user-question preview, timestamps, and `next_before`.
3. Mobile App calls `GET /api/ai/chats/{chat_id}/` to open one thread.
4. `AIChatThreadDetailView` validates thread ownership and returns USER/ASSISTANT messages oldest-to-newest.
5. Historical assistant messages may include saved display HTML and mode, but do not replay native `actions`.
6. Mobile App calls `POST /api/ai/chats/{chat_id}/` with `{message, response_format}` to continue an existing thread without putting `chat_id` in the request body.

Confirm-action branch:

1. Mobile App sends `POST /api/ai/actions/confirm/` with `{action_type, draft_id, option_id}`.
2. `AIActionConfirmView` validates request.
3. View requires enabled AI and approved coach.
4. `create_training_plan_from_draft_option` loads draft.
5. Validate draft belongs to coach and is not expired.
6. Validate target players still belong to coach.
7. Find selected option in draft options.
8. Build training-plan create payload from option.
9. Validate dates, sessions, session types, intensities, and times.
10. `create_coach_training_plan` creates `TrainingPlan`, `TrainingSession` rows, and `TrainingPlanPlayer` assignments.
11. Return `201 Created` with created plan, sessions, and assigned player ids.

## Training Workflow Activity Diagram

Recommended swimlanes:

- Coach
- API Backend
- Database
- Player
- AI Assistant/Groq

Manual coach training-plan workflow:

1. Coach logs in.
2. Backend validates JWT and coach approval.
3. Coach opens training plans screen.
4. Coach submits create-plan request with:
   - title
   - start_date
   - end_date
   - sessions list
   - assignee_players list
5. Backend validates plan date range.
6. Backend validates each session:
   - date exists and is inside plan range
   - start_time/end_time both present or both absent
   - end_time after start_time
   - `session_type` in GROUP, TEAM, INDIVIDUAL
   - `intensity` in LOW, MEDIUM, HIGH
7. Backend validates assignee players:
   - request has at least one player
   - every player is linked to signed-in coach
8. Database transaction creates:
   - `TrainingPlan` with status DRAFT
   - related `TrainingSession` rows
   - `TrainingPlanPlayer` rows
9. API returns created plan result.
10. Players can now see assigned plans/sessions in player training/home APIs.

AI-assisted plan workflow:

1. Coach asks AI assistant to suggest plans for named player(s).
2. Backend checks approved coach.
3. Backend resolves player(s) from coach roster.
4. Backend asks Groq for 1 to 5 plan options.
5. Backend validates or repairs JSON.
6. Backend saves `AIPlanDraft`.
7. Coach selects one option in mobile app.
8. Backend confirms draft and converts selected option to real `TrainingPlan`, `TrainingSession`, and `TrainingPlanPlayer` records.

Session lifecycle workflow:

1. Coach opens a session.
2. Coach starts session and submits `presentPlayerIds`.
3. Backend verifies session belongs to one of coach's plans.
4. Backend verifies session has not already started.
5. Backend verifies present players are assigned to plan.
6. Backend creates/updates `SessionLifecycle` as IN_PROGRESS.
7. Backend creates/updates `SessionAttendance` for present players.
8. Coach ends session.
9. Backend verifies lifecycle is IN_PROGRESS.
10. Backend updates lifecycle to COMPLETED and sets ended metadata.
11. Backend returns present and missed player ids.

Player check-in workflow:

1. Player logs in.
2. Player checks today's check-in status.
3. If not submitted, player submits sleep hours, sleep quality, mood, sore zones.
4. Backend validates values.
5. Backend computes readiness score:
   - sleep hours component up to 40
   - sleep quality component up to 20
   - mood component up to 25
   - soreness penalty up to 15
   - final score clamped 0 to 100
6. Backend creates `PlayerCheckin`.
7. If updating, backend locks today's check-in, recomputes readiness, and updates it.

## Detailed Database ER Diagram

Tables/entities with PKs, FKs, and key constraints:

`accounts_user`

- PK `id`
- unique `email`
- fields: first_name, last_name, phone, date_of_birth, created_at, last_login_at, last_seen_at, is_active, is_staff, password

`accounts_role`

- PK `role_id`
- unique `role_name`

`accounts_userrole`

- FK `user_id` -> `accounts_user.id`
- FK `role_id` -> `accounts_role.role_id`
- unique `(user_id, role_id)`

`accounts_coachprofile`

- one-to-one FK `user_id` -> `accounts_user.id`
- FK `approved_by_id` -> `accounts_user.id` nullable
- fields: certificate_image, phone_number, approval_status, approved_at, rejection_reason

`accounts_position`

- PK `id`
- unique `name`
- unique `code`
- fields: category

`accounts_playerprofile`

- one-to-one PK/FK `user_id` -> `accounts_user.id`
- FK `coach_id` -> `accounts_user.id` nullable
- FK `position_id` -> `accounts_position.id` nullable
- FK `team_id` -> `organizations_team.team_id` nullable
- fields: height_cm, weight_kg, foot, state, expected_return_date, fitness_level, login_status, avatar

`accounts_playerperformancesnapshot`

- PK `id`
- FK `player_id` -> `accounts_user.id`
- FK `recorded_by_id` -> `accounts_user.id` nullable
- index `(player_id, recorded_at)`
- fields: recorded_at, speed, stamina, strength, skills, note, focus_area_override

`accounts_managerprofile`

- one-to-one PK/FK `user_id` -> `accounts_user.id`
- FK `club_id` -> `organizations_club.club_id`

`accounts_passwordsetuptoken`

- PK `id`
- FK `user_id` -> `accounts_user.id`
- unique `token`
- indexes `(user_id, purpose, is_used)` and `(expires_at)`
- fields: purpose, is_used, expires_at, created_at

`organizations_club`

- PK `club_id`
- fields: name, location, subscription_status

`organizations_team`

- PK `team_id`
- FK `club_id` -> `organizations_club.club_id`
- fields: name, age_group

`training_trainingplan`

- PK `plan_id`
- FK `creator_id` -> `accounts_user.id`
- fields: title, description, start_date, end_date, status

`training_trainingsession`

- PK `session_id`
- FK `plan_id` -> `training_trainingplan.plan_id`
- fields: title, session_date, session_type, start_time, end_time, notes, intensity, location, squad_size

`training_trainingplanplayer`

- PK `id`
- FK `plan_id` -> `training_trainingplan.plan_id`
- FK `player_id` -> `accounts_user.id`
- FK `assigned_by_id` -> `accounts_user.id` nullable
- unique `(plan_id, player_id)`
- field: assigned_at

`training_playersessionprogress`

- PK `id`
- FK `player_id` -> `accounts_user.id`
- FK `session_id` -> `training_trainingsession.session_id`
- unique `(player_id, session_id)`
- fields: status, updated_at

`training_sessionlifecycle`

- one-to-one PK/FK `session_id` -> `training_trainingsession.session_id`
- FK `started_by_id` -> `accounts_user.id` nullable
- FK `ended_by_id` -> `accounts_user.id` nullable
- fields: status, started_at, ended_at

`training_sessionattendance`

- PK `id`
- FK `session_id` -> `training_trainingsession.session_id`
- FK `player_id` -> `accounts_user.id`
- FK `marked_by_id` -> `accounts_user.id` nullable
- unique `(session_id, player_id)`
- fields: status, marked_at

`training_playercheckin`

- PK `id`
- FK `player_id` -> `accounts_user.id`
- unique `(player_id, date)`
- fields: date, sleep_hours, sleep_quality, mood, sore_zones, readiness_score, created_at, updated_at

`training_weeklyload`

- PK `id`
- FK `player_id` -> `accounts_user.id`
- unique `(player_id, week_start)`
- fields: week_start, distance_km, acute_load, chronic_load, sessions_completed, sessions_planned, streak_days, top_sprint_kmh, top_sprint_pb_kmh, created_at, updated_at

`training_aiinsight`

- PK `id`
- FK `player_id` -> `accounts_user.id`
- unique `(player_id, date, tag)`
- fields: date, tag, text, created_at

`ai_assistant_aiplandraft`

- PK `draft_id`
- FK `coach_id` -> `accounts_user.id`
- FK `player_id` -> `accounts_user.id`
- indexes `(coach_id, expires_at)` and `(player_id, expires_at)`
- fields: options JSON, expires_at, created_at

`ai_assistant_aiplandraft_target_players`

- implicit M2M table for `AIPlanDraft.target_players`
- FK `aiplandraft_id` -> `ai_assistant_aiplandraft.draft_id`
- FK `user_id` -> `accounts_user.id`

`ai_assistant_aichatthread`

- PK `chat_id`
- FK `user_id` -> `accounts_user.id`
- indexes `(user_id, updated_at)` and `(updated_at)`
- fields: title, last_message_preview, created_at, updated_at

`ai_assistant_aichatmessage`

- PK `message_id`
- FK `thread_id` -> `ai_assistant_aichatthread.chat_id`
- index `(thread_id, created_at)`
- fields: role, content, html, mode, created_at

ER cardinalities:

- User M:N Role through UserRole.
- User 1:0..1 CoachProfile.
- User 1:0..1 PlayerProfile.
- User 1:0..1 ManagerProfile.
- User(coach) 1:N PlayerProfile.
- Position 1:N PlayerProfile.
- Club 1:N Team.
- Team 1:N PlayerProfile.
- Club 1:N ManagerProfile.
- User(coach/creator) 1:N TrainingPlan.
- TrainingPlan 1:N TrainingSession.
- TrainingPlan M:N User(player) through TrainingPlanPlayer.
- TrainingSession 1:0..1 SessionLifecycle.
- TrainingSession M:N User(player) through SessionAttendance.
- TrainingSession M:N User(player) through PlayerSessionProgress.
- User(player) 1:N PlayerCheckin.
- User(player) 1:N WeeklyLoad.
- User(player) 1:N AIInsight.
- User(player) 1:N PlayerPerformanceSnapshot.
- User(coach) 1:N AIPlanDraft.
- AIPlanDraft M:N User(player) through target_players.
- User 1:N AIChatThread.
- AIChatThread 1:N AIChatMessage.

## API Endpoints To Mention In Diagrams If Useful

Auth/common:

- `POST /api/auth/login/`
- `POST /api/auth/logout/`
- `POST /api/auth/refresh/`
- `POST /api/auth/register/coach/`
- `POST /api/auth/complete-set-password/`
- `GET /api/user-info/`
- `GET /api/positions/`

Admin API:

- `GET /api/admin/coaches/pending/`
- `POST /api/admin/coaches/{coach_id}/approve/`
- `POST /api/admin/coaches/{coach_id}/reject/`

Coach API:

- `GET /api/coach/dashboard/`
- `POST /api/coach/create-player/`
- `GET /api/coach/players/`
- `GET /api/coach/players/{player_id}/`
- `PATCH/PUT /api/coach/players/{player_id}/state/`
- `GET/POST /api/coach/plans/`
- `GET/PATCH/PUT /api/coach/plans/{plan_id}/`
- `GET /api/coach/plans/{plan_id}/sessions/{session_id}/`
- `POST /api/coach/plans/{plan_id}/sessions/{session_id}/start/`
- `POST /api/coach/plans/{plan_id}/sessions/{session_id}/end/`

Player API:

- `GET /api/player/home/`
- `GET /api/player/performance/`
- `GET/PATCH/PUT /api/player/profile/`
- `GET /api/player/training/`
- `GET /api/player/sessions/count/`
- `GET /api/player/checkins/today/status/`
- `POST/PUT /api/player/checkins/`

AI API:

- `POST /api/ai/chat/`
- `GET /api/ai/chats/`
- `GET /api/ai/chats/{chat_id}/`
- `POST /api/ai/chats/{chat_id}/`
- `POST /api/ai/actions/confirm/`

Staff website:

- `/staff/login/`
- `/staff/dashboard/`
- `/staff/coach-requests/`
- `/staff/coaches/`
- `/staff/players/`

## Copy-Ready Prompt For ChatGPT

Generate five diagrams for the XpertForma Platform using the context below:

1. Use-Case UML Diagram
2. Class UML Diagram
3. AI Chat Sequence Diagram
4. Training Workflow Activity Diagram
5. Detailed Database ER Diagram

Use Mermaid syntax unless PlantUML is more suitable. Keep the diagrams clean but detailed enough for a software engineering report. Use the exact class/entity names where possible. For the ER diagram, include PK/FK markers and cardinalities. For the class diagram, include fields and the most important relationships. For the sequence/activity diagrams, show branches for validation errors, AI plan draft creation, and plan confirmation.

Context:

Paste the full contents of this file after this sentence.
