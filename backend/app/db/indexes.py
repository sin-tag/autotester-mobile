from app.db.mongodb import get_database


async def ensure_indexes() -> None:
    db = get_database()

    # Test cases: full-text search on title, description, tags
    await db.test_cases.create_index(
        [("title", "text"), ("description", "text"), ("tags", "text")],
        name="test_cases_text_search",
    )
    await db.test_cases.create_index(
        [("app_package", 1), ("feature", 1), ("screen_name", 1)],
        name="test_cases_filter",
    )
    await db.test_cases.create_index([("tags", 1)], name="test_cases_tags")

    # LLM costs: aggregation indexes
    await db.llm_costs.create_index(
        [("test_run_id", 1), ("timestamp", 1)],
        name="llm_costs_by_run",
    )
    await db.llm_costs.create_index(
        [("provider", 1), ("model", 1), ("timestamp", 1)],
        name="llm_costs_by_provider_model",
    )
    await db.llm_costs.create_index(
        [("is_vision_call", 1), ("timestamp", 1)],
        name="llm_costs_vision_vs_text",
    )

    # Devices: unique serial
    await db.devices.create_index([("serial", 1)], unique=True, name="devices_serial")

    # Test results: unique per run + case
    await db.test_results.create_index(
        [("test_run_id", 1), ("test_case_id", 1)],
        unique=True,
        name="test_results_run_case",
    )

    # Test runs: status + created_at for listing
    await db.test_runs.create_index(
        [("status", 1), ("created_at", -1)],
        name="test_runs_status",
    )

    # Users: unique email and username
    await db.users.create_index([("email", 1)], unique=True, name="users_email")
    await db.users.create_index([("username", 1)], unique=True, name="users_username")

    # Chat sessions: by user, by status
    await db.chat_sessions.create_index(
        [("user_id", 1), ("created_at", -1)],
        name="chat_sessions_user",
    )

    # Chat messages: by session, ordered by time
    await db.chat_messages.create_index(
        [("session_id", 1), ("created_at", 1)],
        name="chat_messages_session",
    )

    # Teams: by member user_id
    await db.teams.create_index(
        [("members.user_id", 1)],
        name="teams_members",
    )
