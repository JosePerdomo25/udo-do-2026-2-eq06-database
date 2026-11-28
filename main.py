import os
import time
import uvicorn
from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError

app = FastAPI(
    title="Eq. 06 - Base de datos (CIM)",
    version="0.1.0",
    description="Estación Eq. 06 (Base de datos) - POST /api/v1/db/schema",
)

AGENT_ID = "agent-db-eq06"


class DebuggerFeedback(BaseModel):
    target_agent: str | None = None
    root_cause: str | None = None
    fix_instructions: str | None = None


class SchemaJobRequest(BaseModel):
    job_id: str = Field(..., min_length=1)
    iteration: int = Field(default=1, ge=1)
    action: str = Field(default="BUILD_OR_FIX", min_length=1)
    context: dict[str, Any] = Field(default_factory=dict)
    user_prompt: str = Field(..., min_length=1)
    requirements: dict[str, Any] = Field(default_factory=dict)
    architecture: dict[str, Any] = Field(default_factory=dict)
    current_files: dict[str, Any] = Field(default_factory=dict)
    feedback_from_debugger: DebuggerFeedback | dict[str, Any] | None = None


def _is_persistence_disabled(architecture: dict[str, Any]) -> bool:
    branch_flags = architecture.get("branch_flags")
    if not isinstance(branch_flags, dict):
        return False
    for flag_key in ("db", "database", "persistence", "eq06", "schema"):
        if flag_key in branch_flags and branch_flags[flag_key] is False:
            return True
    return False


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "online",
        "station": "eq06-database",
        "agent_id": AGENT_ID,
    }


@app.post("/api/v1/db/schema")
def db_schema(raw_body: dict[str, Any]) -> dict[str, Any]:
    start = time.perf_counter()

    try:
        req = SchemaJobRequest(**raw_body)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    if _is_persistence_disabled(req.architecture):
        return {
            "job_id": req.job_id,
            "agent_id": AGENT_ID,
            "iteration": req.iteration,
            "status": "SKIPPED_RELEASED",
            "release": {
                "released": True,
                "reason": "branch_flags desactiva persistencia para esta orden",
            },
            "metrics": {
                "llm_provider": "none",
                "model_used": "none",
                "tokens_consumed": 0,
                "execution_time_ms": elapsed_ms,
            },
            "generated_files": {},
            "audit_report": {"verdict": "APPROVED", "issues": []},
        }

    # Respuesta mock inicial para Hito 1 alineada al contrato JSON común y salidas mínimas
    db_contract_mock = {
        "engine": "postgresql",
        "version": "16",
        "entities": [],
        "notes": "Mock inicial de Hito 1 sujeto a refinamiento en Hito 2",
    }
    init_sql_mock = "-- init.sql inicial (mock Hito 1)\n"
    seed_sql_mock = "-- seed.sql inicial (mock Hito 1)\n"

    elapsed_ms = int((time.perf_counter() - start) * 1000)

    return {
        "job_id": req.job_id,
        "agent_id": AGENT_ID,
        "iteration": req.iteration,
        "status": "SUCCESS",
        "metrics": {
            "llm_provider": "mock-hito1",
            "model_used": "none",
            "tokens_consumed": 0,
            "execution_time_ms": elapsed_ms,
        },
        "generated_files": {
            "init.sql": init_sql_mock,
            "seed.sql": seed_sql_mock,
            "db_contract.json": db_contract_mock,
        },
        "audit_report": {"verdict": "APPROVED", "issues": []},
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="0.0.0.0", port=port)