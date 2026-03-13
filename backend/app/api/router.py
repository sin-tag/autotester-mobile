from fastapi import APIRouter

from app.api.v1 import auth, chat, cicd, cost_tracking, devices, llm_config, system, teams, test_cases, test_runs, ws

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(teams.router, prefix="/teams", tags=["teams"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(devices.router, prefix="/devices", tags=["devices"])
api_router.include_router(llm_config.router, prefix="/llm-config", tags=["llm-config"])
api_router.include_router(test_cases.router, prefix="/test-cases", tags=["test-cases"])
api_router.include_router(test_runs.router, prefix="/test-runs", tags=["test-runs"])
api_router.include_router(cost_tracking.router, prefix="/costs", tags=["costs"])
api_router.include_router(cicd.router, prefix="/cicd", tags=["cicd"])
api_router.include_router(ws.router, tags=["websocket"])
