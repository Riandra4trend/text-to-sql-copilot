"""Ask a question, run or check SQL, and list recent questions."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, Request
from sql_copilot.answer.model import Answer
from sql_copilot.errors import CopilotError

from ..history import ANSWERED, HistoryEntry
from ..schemas import AskRequest, CheckResponse, SqlRequest
from .deps import PERSONA_HEADER, get_services

router = APIRouter(prefix="/api")
PersonaHeader = Annotated[str | None, Header(alias=PERSONA_HEADER)]


@router.post("/ask")
def ask(body: AskRequest, request: Request, persona: PersonaHeader = None) -> Answer:
    services = get_services(request)
    persona_id, principal = services.principal(persona)
    try:
        answer = services.copilot.ask(body.question, principal)
    except CopilotError as error:
        services.history.add(persona_id, body.question, error.code)
        raise
    services.history.add(persona_id, body.question, ANSWERED, answer.provenance, answer.headline, answer.row_count)
    return answer


@router.post("/sql/run")
def run_sql(body: SqlRequest, request: Request, persona: PersonaHeader = None) -> Answer:
    services = get_services(request)
    _, principal = services.principal(persona)
    return services.copilot.run_sql(body.sql, principal, body.language)


@router.post("/sql/check")
def check_sql(body: SqlRequest, request: Request, persona: PersonaHeader = None) -> CheckResponse:
    services = get_services(request)
    _, principal = services.principal(persona)
    check = services.copilot.check_sql(body.sql, principal)
    guarded = check.guarded
    return CheckResponse(
        sql=guarded.sql,
        original_sql=guarded.original_sql,
        notices=check.notices,
        injected=guarded.injected,
        tables=guarded.tables,
        columns=guarded.columns,
        cost=check.cost,
    )


@router.get("/history")
def history(request: Request, persona: PersonaHeader = None) -> list[HistoryEntry]:
    services = get_services(request)
    persona_id, _ = services.principal(persona)
    return services.history.list(persona_id)
