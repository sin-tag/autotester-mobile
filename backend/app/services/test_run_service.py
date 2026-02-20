"""Orchestrates test run execution."""

import asyncio
import logging
from datetime import datetime, timezone

from bson import ObjectId

from app.config import settings
from app.core.device.android_controller import AndroidController
from app.core.engine.dependency_resolver import DependencyResolver
from app.core.engine.test_compiler import TestCompiler
from app.core.engine.test_engine import TestEngine
from app.core.llm.cost_tracker import CostTracker
from app.core.llm.provider import LLMProvider
from app.db.mongodb import get_database
from app.models.test_case import TestCase, TestCaseLink
from app.models.test_run import TestRun, TestRunCreate, TestRunStatus
from app.services.llm_config_service import get_provider

logger = logging.getLogger(__name__)

# Active WebSocket queues per run_id
_event_queues: dict[str, asyncio.Queue] = {}


def get_event_queue(run_id: str) -> asyncio.Queue:
    if run_id not in _event_queues:
        _event_queues[run_id] = asyncio.Queue()
    return _event_queues[run_id]


def remove_event_queue(run_id: str) -> None:
    _event_queues.pop(run_id, None)


async def create_test_run(data: TestRunCreate) -> dict:
    db = get_database()

    # Resolve dependencies
    test_cases = []
    all_links: dict[str, list[TestCaseLink]] = {}

    for tc_id in data.test_case_ids:
        doc = await db.test_cases.find_one({"_id": ObjectId(tc_id)})
        if doc:
            doc["_id"] = str(doc["_id"])
            tc = TestCase(**doc)
            test_cases.append(tc)
            all_links[tc_id] = tc.links

    resolver = DependencyResolver()
    ordered_ids, block_map = resolver.resolve(data.test_case_ids, all_links)

    run_doc = {
        "name": data.name or f"Run {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}",
        "test_case_ids": ordered_ids,
        "device_serial": data.device_serial,
        "llm_provider_id": data.llm_provider_id,
        "apk_build_id": data.apk_build_id,
        "status": TestRunStatus.PENDING,
        "total_cases": len(ordered_ids),
        "passed": 0,
        "failed": 0,
        "skipped": 0,
        "total_cost_usd": 0.0,
        "created_at": datetime.now(timezone.utc),
        "triggered_by": data.triggered_by,
    }

    result = await db.test_runs.insert_one(run_doc)
    run_id = str(result.inserted_id)
    run_doc["_id"] = run_id

    # Start execution in background
    asyncio.create_task(_run_tests(run_id, ordered_ids, block_map, data))

    return run_doc


async def _run_tests(
    run_id: str,
    ordered_ids: list[str],
    block_map: dict[str, set[str]],
    data: TestRunCreate,
) -> None:
    """Background task that executes all test cases in order."""
    db = get_database()
    event_queue = get_event_queue(run_id)

    # Update status to running
    await db.test_runs.update_one(
        {"_id": ObjectId(run_id)},
        {"$set": {"status": TestRunStatus.RUNNING, "started_at": datetime.now(timezone.utc)}},
    )
    await event_queue.put({"type": "run_started", "data": {"run_id": run_id}})

    # Get LLM provider config
    provider_doc = await get_provider(data.llm_provider_id)
    if not provider_doc:
        logger.error("LLM provider %s not found", data.llm_provider_id)
        await db.test_runs.update_one(
            {"_id": ObjectId(run_id)},
            {"$set": {"status": TestRunStatus.FAILED}},
        )
        return

    from app.models.llm_provider import LLMProviderConfig
    provider_config = LLMProviderConfig(**provider_doc)
    cost_tracker = CostTracker()
    llm = LLMProvider(config=provider_config, cost_tracker=cost_tracker)
    controller = AndroidController(serial=data.device_serial, adb_path=settings.ADB_PATH)
    compiler = TestCompiler()
    engine = TestEngine(
        controller=controller,
        llm=llm,
        screenshot_dir=settings.SCREENSHOT_STORAGE_DIR,
        event_queue=event_queue,
    )

    failed_ids: set[str] = set()
    passed = 0
    failed = 0
    skipped = 0

    for tc_id in ordered_ids:
        # Check if blocked by a failed test
        should_skip = any(
            blocker_id in failed_ids
            for blocker_id, blocked_set in block_map.items()
            if tc_id in blocked_set
        )
        if should_skip:
            skipped += 1
            await db.test_results.insert_one({
                "test_run_id": run_id,
                "test_case_id": tc_id,
                "status": "skipped",
                "step_results": [],
            })
            await event_queue.put({"type": "case_completed", "data": {
                "test_case_id": tc_id, "status": "skipped",
            }})
            continue

        # Get test case and compile
        tc_doc = await db.test_cases.find_one({"_id": ObjectId(tc_id)})
        if not tc_doc:
            continue
        tc_doc["_id"] = str(tc_doc["_id"])
        tc = TestCase(**tc_doc)
        instruction = compiler.compile(tc)

        await event_queue.put({"type": "case_started", "data": {"test_case_id": tc_id, "title": tc.title}})

        try:
            result = await engine.execute(instruction, run_id)

            # Save result
            result_doc = result.model_dump()
            await db.test_results.update_one(
                {"test_run_id": run_id, "test_case_id": tc_id},
                {"$set": result_doc},
                upsert=True,
            )

            if result.status == "passed":
                passed += 1
            else:
                failed += 1
                failed_ids.add(tc_id)

        except Exception as e:
            logger.exception("Error executing test case %s", tc_id)
            failed += 1
            failed_ids.add(tc_id)
            await db.test_results.insert_one({
                "test_run_id": run_id,
                "test_case_id": tc_id,
                "status": "error",
                "step_results": [],
            })

        await event_queue.put({"type": "case_completed", "data": {
            "test_case_id": tc_id,
            "status": "passed" if tc_id not in failed_ids else "failed",
        }})

        # Update running totals
        await db.test_runs.update_one(
            {"_id": ObjectId(run_id)},
            {"$set": {"passed": passed, "failed": failed, "skipped": skipped}},
        )

    # Finalize
    final_status = TestRunStatus.COMPLETED if failed == 0 else TestRunStatus.FAILED
    await db.test_runs.update_one(
        {"_id": ObjectId(run_id)},
        {"$set": {
            "status": final_status,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "completed_at": datetime.now(timezone.utc),
        }},
    )
    await event_queue.put({"type": "run_completed", "data": {
        "run_id": run_id,
        "status": final_status,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
    }})

    remove_event_queue(run_id)


async def list_test_runs(status: str | None = None, skip: int = 0, limit: int = 20) -> list[dict]:
    db = get_database()
    query: dict = {}
    if status:
        query["status"] = status
    cursor = db.test_runs.find(query).sort("created_at", -1).skip(skip).limit(limit)
    runs = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        runs.append(doc)
    return runs


async def get_test_run(run_id: str) -> dict | None:
    db = get_database()
    doc = await db.test_runs.find_one({"_id": ObjectId(run_id)})
    if doc:
        doc["_id"] = str(doc["_id"])
        return doc
    return None


async def get_run_results(run_id: str) -> list[dict]:
    db = get_database()
    results = []
    async for doc in db.test_results.find({"test_run_id": run_id}):
        doc["_id"] = str(doc["_id"])
        results.append(doc)
    return results


async def cancel_test_run(run_id: str) -> bool:
    db = get_database()
    result = await db.test_runs.update_one(
        {"_id": ObjectId(run_id), "status": TestRunStatus.RUNNING},
        {"$set": {"status": TestRunStatus.CANCELLED, "completed_at": datetime.now(timezone.utc)}},
    )
    return result.modified_count > 0
