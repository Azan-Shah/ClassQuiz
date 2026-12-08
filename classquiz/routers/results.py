# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0


import json
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import bindparam, select, tuple_

from classquiz.auth import get_current_user
from classquiz.db import database
from classquiz.db.models import User, GameResults

router = APIRouter()


@router.get("/list")
async def list_game_results(
    user: User = Depends(get_current_user),
) -> list[GameResults]:
    results = (
        await GameResults.objects.select_related(GameResults.quiz)
        .order_by(GameResults.timestamp.desc())
        .all(user=user.id)
    )
    return results


@router.get("/list/{quiz_id}")
async def get_results_by_quiz(quiz_id: UUID, user: User = Depends(get_current_user)) -> list[GameResults]:
    res = await GameResults.objects.all(user=user.id, quiz=quiz_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Game Result not found")
    else:
        return res


class ResultSummary(BaseModel):
    id: UUID
    title: str
    timestamp: datetime
    note: str | None
    player_count: int


class ResultSummaryPage(BaseModel):
    items: list[ResultSummary]
    next_cursor: str | None


@router.get("/summary")
async def list_result_summaries(
    limit: int = Query(25, ge=1, le=100),
    cursor: str | None = Query(None, max_length=80),
    quiz_id: UUID | None = None,
    user: User = Depends(get_current_user),
) -> ResultSummaryPage:
    results = GameResults.ormar_config.table.c
    statement = select(
        results.id, results.title, results.timestamp, results.note, results.player_count, results.player_scores
    ).where(results.user == user.id)
    if quiz_id is not None:
        statement = statement.where(results.quiz == quiz_id)
    if cursor is not None:
        try:
            timestamp_text, result_id_text = cursor.split("|", 1)
            timestamp = datetime.fromisoformat(timestamp_text)
            result_id = UUID(result_id_text)
            if timestamp.tzinfo is not None:
                raise ValueError("Expected a timestamp without a time zone")
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid results cursor") from exc
        statement = statement.where(
            tuple_(results.timestamp, results.id)
            < tuple_(
                bindparam("cursor_timestamp", timestamp, type_=results.timestamp.type),
                bindparam("cursor_id", result_id, type_=results.id.type),
            )
        )

    statement = statement.order_by(results.timestamp.desc(), results.id.desc()).limit(limit + 1)
    async with database.get_query_executor() as executor:
        rows = await executor.fetch_all(statement)
    items = []
    for row in rows[:limit]:
        scores = row["player_scores"]
        # Historical results may carry a serialized score map. Retain the list's
        # score-map count, and use the stored count when no score map is available.
        if isinstance(scores, str):
            try:
                scores = json.loads(scores)
            except ValueError:
                scores = None
        items.append(
            ResultSummary(
                id=row["id"],
                title=row["title"],
                timestamp=row["timestamp"],
                note=row["note"],
                player_count=len(scores) if isinstance(scores, dict) else row["player_count"],
            )
        )
    next_cursor = None
    if len(rows) > limit:
        last = items[-1]
        next_cursor = f"{last.timestamp.isoformat()}|{last.id}"
    return ResultSummaryPage(items=items, next_cursor=next_cursor)


@router.get("/{game_id}")
async def get_game_result(game_id: UUID, user: User = Depends(get_current_user)) -> GameResults:
    res = await GameResults.objects.select_related(GameResults.quiz).get_or_none(user=user.id, id=game_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Game Result not found")
    else:
        return res


class _SetNoteInput(BaseModel):
    note: str


@router.post("/set_note")
async def set_note(id: UUID, data: _SetNoteInput, user: User = Depends(get_current_user)) -> GameResults:
    res = await GameResults.objects.get_or_none(user=user.id, id=id)
    if res is None:
        raise HTTPException(status_code=404, detail="Game Result not found")
    res.note = data.note
    return await res.update()


# skipcq: PYL-W0105
"""
@router.get("/export/{result_id}", response_class=StreamingResponse)
async def export_result(result_id: UUID, user: User = Depends(get_current_user)):
    res = await GameResults.objects.get_or_none(user=user.id, id=result_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Game Result not found")
    quiz = Quiz(title=res.title, questions=res.questions)
    spreadsheet = await generate_spreadsheet(
        quiz=quiz, quiz_results=data, player_fields=player_fields, player_scores=score_data
    )

    def iter_file():
        yield from spreadsheet

    return StreamingResponse(
        iter_file(),
        media_type="application/vnd.ms-excel",
        headers={
            "Content-Disposition": f"attachment;filename=ClassQuiz-{urllib.parse.quote(quiz.title)}-{datetime.strftime('%m-%d-%Y')}.xlsx"
            # noqa: E501
        },
    )

"""
