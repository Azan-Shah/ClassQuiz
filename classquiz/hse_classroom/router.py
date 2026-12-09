# SPDX-License-Identifier: MPL-2.0

"""Host-led, private quiz using a single shared question and timer for the classroom."""

import re
import time
import uuid
from typing import Literal
from urllib.parse import parse_qs

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, HTTPException, Path, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError, model_validator
from starlette.concurrency import run_in_threadpool

from classquiz.config import redis
from classquiz.db import database
from classquiz.db.models import User
from classquiz.helpers.avatar import gzipped_user_avatar

from . import security
from .store import all_rows, execute, one, players, rooms

API_PATH = "/api/v1/hse-classroom"
ROOM_LIFETIME = 8 * 60 * 60
MAX_PLAYERS = 100
MAX_QUESTIONS = 100
MAX_ROUND_BYTES = 1024 * 1024
Role = Literal["host", "player"]
router = APIRouter(prefix=API_PATH, include_in_schema=False)


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=100)
    prompt: str = Field(min_length=1, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=10)
    type: Literal["single", "multiple", "truefalse"]

    @model_validator(mode="after")
    def valid_options(self):
        if any(not option.strip() or len(option) > 4000 for option in self.options):
            raise ValueError("Invalid option text")
        if self.type == "truefalse" and len(self.options) != 2:
            raise ValueError("Invalid true/false options")
        return self


class RoundInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room: str = Field(pattern=security.ID_PATTERN)
    title: str = Field(min_length=1, max_length=240)
    seconds: StrictInt = Field(ge=10, le=120)
    trainer_email: str = Field(min_length=3, max_length=100, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    questions: list[Question] = Field(min_length=1, max_length=MAX_QUESTIONS)

    @model_validator(mode="after")
    def unique_questions(self):
        if len({question.id for question in self.questions}) != len(self.questions):
            raise ValueError("Question IDs must be unique")
        return self


class Entry(BaseModel):
    role: Role
    room: str = Field(pattern=security.ID_PATTERN)
    jti: str = Field(pattern=security.ID_PATTERN)
    participant: str | None = Field(None, pattern=security.ID_PATTERN)
    allocation: str | None = Field(None, pattern=security.ID_PATTERN)
    name: str | None = Field(None, min_length=1, max_length=160)


class Revocation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room: str = Field(pattern=security.ID_PATTERN)
    participant: str | None = Field(None, pattern=security.ID_PATTERN)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=100)
    selected: list[StrictInt] = Field(min_length=1, max_length=10)


class Control(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["start", "close", "next", "finish"]
    index: StrictInt = Field(ge=-1, lt=MAX_QUESTIONS)


def clock():
    return int(time.time())


async def room_row(room, *, lock=False, shared=False):
    current_question = rooms.c.questions.op("->", return_type=JSONB)(rooms.c.question_index)
    query = sa.select(
        rooms.c.host_id,
        rooms.c.title,
        rooms.c.seconds,
        rooms.c.phase,
        rooms.c.question_index,
        rooms.c.deadline,
        rooms.c.expires_at,
        sa.func.jsonb_array_length(rooms.c.questions).label("question_count"),
        sa.case((rooms.c.question_index >= 0, current_question)).label("question"),
    ).where(rooms.c.id == room)
    if lock or shared:
        query = query.with_for_update(read=shared)
    record = await one(query)
    if record is None or record["expires_at"] <= clock():
        raise HTTPException(404, "This classroom round has expired or is unavailable.")
    return record


def player_query(room, participant):
    return (players.c.room_id == room) & (players.c.id == participant)


async def trainer_account(email):
    """Link a single existing email or provision an account with no local login credentials."""
    users = User.ormar_config.table
    normal = email.strip().lower()
    # Serialise provisions for the same canonical email across rooms.
    await execute(sa.select(sa.func.pg_advisory_xact_lock(sa.func.hashtext("hse-classroom:" + normal))))
    lookup = sa.select(users.c.id).where(sa.func.lower(sa.func.trim(users.c.email)) == normal).limit(2)
    matches = await all_rows(lookup)
    if len(matches) > 1:
        raise HTTPException(409, "Several ClassQuiz accounts use this email.")
    if matches:
        return matches[0]["id"]

    account_id = uuid.uuid4()
    avatar = await run_in_threadpool(gzipped_user_avatar)
    try:
        async with database.transaction():
            account = await User.objects.create(
                id=account_id,
                email=normal,
                username=f"hse-{account_id.hex[:22]}",
                avatar=avatar,
                verified=False,
                password=None,
            )
    except IntegrityError:
        matches = await all_rows(lookup)
        if len(matches) != 1:
            raise HTTPException(409, "The trainer account could not be linked uniquely.") from None
        return matches[0]["id"]
    return account.id


@router.post("/rooms", status_code=201)
async def create_room(request: Request):
    header = request.headers.get("authorization", "")
    verified = security.verify(header.removeprefix("Bearer "), security.CREATE_AUDIENCE)
    raw = await security.bounded_body(request, MAX_ROUND_BYTES)
    fingerprint = security.digest(raw)
    if verified.get("body") != fingerprint:
        raise HTTPException(401, "Invalid classroom request authentication.")
    try:
        data = RoundInput.model_validate_json(raw)
    except ValidationError:
        raise HTTPException(422, "Invalid classroom questions or timer.") from None
    async with database.transaction():
        # The room lock covers retries after a timeout, even before the first insert exists.
        await execute(sa.select(sa.func.pg_advisory_xact_lock(sa.func.hashtext("hse-room:" + data.room))))
        existing = await one(sa.select(rooms.c.source_digest, rooms.c.expires_at).where(rooms.c.id == data.room))
        if existing is not None:
            if existing["source_digest"] != fingerprint or existing["expires_at"] <= clock():
                raise HTTPException(
                    409, "The classroom room is already registered with different settings or has expired."
                )
        else:
            owner = await trainer_account(data.trainer_email)
            await execute(
                rooms.insert().values(
                    id=data.room,
                    host_id=owner,
                    source_digest=fingerprint,
                    title=data.title,
                    questions=[question.model_dump() for question in data.questions],
                    seconds=data.seconds,
                    phase="lobby",
                    question_index=-1,
                    deadline=0,
                    expires_at=clock() + ROOM_LIFETIME,
                )
            )
    return {"room": data.room}


@router.post("/revocations")
async def revoke(request: Request):
    header = request.headers.get("authorization", "")
    verified = security.verify(header.removeprefix("Bearer "), security.REVOKE_AUDIENCE)
    body = await security.bounded_body(request, 2048)
    if verified.get("body") != security.digest(body):
        raise HTTPException(401, "Invalid classroom request authentication.")
    try:
        revoked = Revocation.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Invalid classroom revocation.") from None

    async with database.transaction():
        room = await one(sa.select(rooms.c.phase).where(rooms.c.id == revoked.room).with_for_update())
        if room is None:
            return {"ok": True}
        active = (players.c.room_id == revoked.room) & players.c.delivery.in_(("waiting", "pending"))
        if revoked.participant:
            await execute(
                insert(players)
                .values(
                    room_id=revoked.room,
                    id=revoked.participant,
                    nickname="",
                    answers={},
                    delivery="ignored",
                    delivery_tries=0,
                    delivery_after=0,
                )
                .on_conflict_do_nothing()
            )
            active = active & (players.c.id == revoked.participant)
        elif room["phase"] != "finished":
            await execute(rooms.update().where(rooms.c.id == revoked.room).values(phase="cancelled", deadline=0))
        await execute(players.update().where(active).values(delivery="ignored", delivery_after=0))
    return {"ok": True}


@router.post("/entry")
async def enter(request: Request):
    if not security.enabled():
        raise HTTPException(404, "The HSE Hub integration is unavailable.")
    raw = await security.bounded_body(request, 8192)
    try:
        encoded = parse_qs(raw.decode("ascii"), max_num_fields=1)["ticket"][0]
        entry = Entry.model_validate(security.verify(encoded, security.ENTRY_AUDIENCE))
    except (KeyError, IndexError, ValueError, ValidationError):
        raise HTTPException(401, "Open the assessment from HSE Hub to continue.") from None
    if entry.role == "player" and not all((entry.participant, entry.name, entry.allocation)):
        raise HTTPException(401, "The learner entry is incomplete.")
    if not await redis.set(f"hse-classroom:ticket:{entry.jti}", "1", nx=True, ex=180):
        raise HTTPException(409, "This entry was already used. Reopen the assessment from HSE Hub.")
    async with database.transaction():
        room = await room_row(entry.room, lock=True)
        if entry.role == "host":
            if room["host_id"] is None:
                raise HTTPException(409, "The trainer account is unavailable.")
        else:
            existing = await one(sa.select(players.c.id).where(player_query(entry.room, entry.participant)))
            if not existing:
                if room["phase"] in {"finished", "cancelled"}:
                    raise HTTPException(409, "This live round is closed. Return to HSE Hub.")
                count = await one(
                    sa.select(sa.func.count().label("size")).where(
                        players.c.room_id == entry.room,
                        players.c.delivery != "ignored",
                    )
                )
                if count["size"] >= MAX_PLAYERS:
                    raise HTTPException(409, "This live classroom has reached its participant limit.")
                await execute(
                    insert(players)
                    .values(
                        room_id=entry.room,
                        id=entry.participant,
                        nickname=entry.name,
                        answers={},
                        delivery="waiting",
                        delivery_tries=0,
                        delivery_after=0,
                    )
                    .on_conflict_do_nothing()
                )
    value = security.encode(
        security.COOKIE_AUDIENCE,
        ROOM_LIFETIME,
        room=entry.room,
        role=entry.role,
        participant=entry.participant,
        allocation=entry.allocation,
    )
    response = RedirectResponse(
        f"/hse-classroom/{entry.room}/{entry.role}",
        status_code=303,
        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
    )
    response.set_cookie(
        "hse_classroom",
        value,
        max_age=ROOM_LIFETIME,
        httponly=True,
        secure=security.quiz_origin().startswith("https://"),
        samesite="lax",
        path=f"{API_PATH}/rooms/{entry.room}/{entry.role}",
    )
    return response


def identity(request, room, role):
    signed = security.verify(request.cookies.get("hse_classroom", ""), security.COOKIE_AUDIENCE, local=True)
    participant = signed.get("participant")
    allocation = signed.get("allocation")
    if signed.get("room") != room or signed.get("role") != role:
        raise HTTPException(403, "This classroom entry is for a different room.")
    if role == "player" and (
        not re.fullmatch(security.ID_PATTERN, participant or "")
        or not re.fullmatch(security.ID_PATTERN, allocation or "")
    ):
        raise HTTPException(403, "The learner entry is incomplete.")
    return participant, allocation


def browser_write(request):
    if request.headers.get("origin") != security.quiz_origin():
        raise HTTPException(403, "Open this classroom action in ClassQuiz.")


def effective_phase(room):
    if room["phase"] == "question" and room["deadline"] <= clock():
        return "closed"
    return room["phase"]


@router.get("/rooms/{room}/{role}")
async def state(request: Request, role: Role, room: str = Path(pattern=security.ID_PATTERN)):
    participant, allocation = identity(request, room, role)
    record = await room_row(room)
    index = record["question_index"]
    phase = effective_phase(record)
    question = record["question"] if phase in {"question", "closed"} else None
    reply = {
        "title": record["title"],
        "phase": phase,
        "index": index,
        "question_count": record["question_count"],
        "deadline": record["deadline"],
        "server_time": clock(),
        "question": question,
    }
    if role == "host":
        if record["host_id"] is None:
            raise HTTPException(409, "The trainer account is unavailable.")
        fields = [players.c.nickname, players.c.delivery]
        if question:
            fields.append((players.c.answers[question["id"]]).label("selected"))
        entries = await all_rows(
            sa.select(*fields)
            .where(players.c.room_id == room)
            .order_by(players.c.nickname, players.c.id)
            .limit(MAX_PLAYERS)
        )
        active = [row for row in entries if row["delivery"] != "ignored"]
        reply.update(
            names=[row["nickname"] for row in active] if phase == "lobby" else [],
            joined=len(active),
            answered=sum(bool(row.get("selected")) for row in active),
            pending=sum(row["delivery"] == "pending" for row in entries),
            delivered=sum(row["delivery"] == "delivered" for row in entries),
            rejected=sum(row["delivery"] == "ignored" for row in entries),
            delivery_error=sum(row["delivery"] == "review" for row in entries),
        )
        if phase == "closed":
            counts = [0] * len(question["options"])
            for entry in active:
                for option in entry["selected"] or []:
                    counts[option] += 1
            reply["counts"] = counts
    else:
        person = await one(sa.select(players).where(player_query(room, participant)))
        if person is None:
            raise HTTPException(404, "This classroom participant is unavailable.")
        if person["delivery"] == "ignored" and phase not in {"finished", "cancelled"}:
            reply.update(phase="cancelled", question=None)
            question = None
        reply.update(
            nickname=person["nickname"],
            delivery=person["delivery"],
            selected=person["answers"].get(question["id"], []) if question else [],
            return_url=f"{security.hse_origin()}/learning/allocations/{allocation}",
        )
    return JSONResponse(reply, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})


async def read_action(request, model):
    try:
        return model.model_validate_json(await security.bounded_body(request, 2048))
    except ValidationError:
        raise HTTPException(422, "Invalid classroom action.") from None


@router.post("/rooms/{room}/host/control")
async def control(request: Request, room: str = Path(pattern=security.ID_PATTERN)):
    browser_write(request)
    identity(request, room, "host")
    action = await read_action(request, Control)
    async with database.transaction():
        record = await room_row(room, lock=True)
        if record["host_id"] is None:
            raise HTTPException(409, "The trainer account is unavailable.")
        phase = effective_phase(record)
        index = record["question_index"]
        last = record["question_count"] - 1
        if index != action.index:
            raise HTTPException(409, "The room advanced. Refresh the current question.")
        if action.action == "start" and phase == "lobby":
            joined = await one(
                sa.select(players.c.id)
                .where(
                    players.c.room_id == room,
                    players.c.delivery == "waiting",
                )
                .limit(1)
            )
            if not joined:
                raise HTTPException(409, "Wait for participants to join before starting.")
            values = {"phase": "question", "question_index": 0, "deadline": clock() + record["seconds"]}
        elif action.action == "close" and phase in {"question", "closed"}:
            values = {"phase": "closed", "deadline": 0}
        elif action.action == "next" and phase == "closed" and index < last:
            values = {"phase": "question", "question_index": index + 1, "deadline": clock() + record["seconds"]}
        elif action.action == "finish" and phase == "closed" and index == last:
            values = {"phase": "finished", "deadline": 0}
            await execute(
                players.update()
                .where(players.c.room_id == room, players.c.delivery == "waiting")
                .values(delivery="pending", delivery_after=clock())
            )
        elif action.action == "finish" and phase == "finished":
            return {"ok": True}
        else:
            raise HTTPException(409, "This action is unavailable at the current classroom step.")
        await execute(rooms.update().where(rooms.c.id == room).values(**values))
    return {"ok": True}


@router.post("/rooms/{room}/player/answer")
async def answer(request: Request, room: str = Path(pattern=security.ID_PATTERN)):
    browser_write(request)
    participant, _allocation = identity(request, room, "player")
    submitted = await read_action(request, Answer)
    async with database.transaction():
        # Shared room lock lets participants answer in parallel and serialises
        # every accepted answer against advancing or finishing the question.
        record = await room_row(room, shared=True)
        if effective_phase(record) != "question":
            raise HTTPException(409, "This question is closed.")
        question = record["question"]
        options = submitted.selected
        if (
            submitted.question != question["id"]
            or len(set(options)) != len(options)
            or any(option < 0 or option >= len(question["options"]) for option in options)
            or question["type"] != "multiple"
            and len(options) != 1
        ):
            raise HTTPException(422, "Choose valid answers for the current question.")
        where = player_query(room, participant)
        person = await one(sa.select(players.c.answers, players.c.delivery).where(where).with_for_update())
        if person is None or person["delivery"] != "waiting":
            raise HTTPException(409, "This classroom entry is no longer active.")
        answers = person["answers"]
        existing = answers.get(question["id"])
        if existing is not None:
            if existing == sorted(options):
                return {"ok": True}
            raise HTTPException(409, "Your answer for this question is already recorded.")
        if record["deadline"] <= clock():
            raise HTTPException(409, "This question is closed.")
        await execute(players.update().where(where).values(answers={**answers, question["id"]: sorted(options)}))
    return {"ok": True}
