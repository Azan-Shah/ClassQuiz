# SPDX-FileCopyrightText: 2023 Marlon W (Mawoka)
#
# SPDX-License-Identifier: MPL-2.0


import base64
import hashlib
import json
import os
import random
from collections import Counter
from datetime import datetime

import socketio
from cryptography.fernet import Fernet, InvalidToken
from pydantic import BaseModel, ValidationError
from redis.exceptions import WatchError

from classquiz.config import redis, settings
from classquiz.db.models import (
    AnswerData,
    AnswerDataList,
    GamePlayer,
    GameResults,
    GameSession,
    PlayGame,
    QuizQuestion,
    QuizQuestionType,
    VotingQuizAnswer,
)
from classquiz.socket_server.export_helpers import save_quiz_to_storage
from classquiz.socket_server.helpers import (
    check_answer,
    check_captcha,
    has_already_answered,
)
from classquiz.socket_server.session import get_session, save_session

from .models import (
    ConnectSessionIdEvent,
    JoinGameData,
    KickPlayerInput,
    RegisterAsAdminData,
    RejoinGameData,
    ReturnQuestion,
    SubmitAnswerData,
)

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=[])
settings = settings()


def get_fernet_key() -> bytes:
    hlib = hashlib.sha256()
    hlib.update(settings.secret_key.encode("utf-8"))
    return base64.urlsafe_b64encode(hlib.hexdigest().encode("latin-1")[:32])


fernet = Fernet(get_fernet_key())


# The measured latency is taken off a player's answer time. A client can delay
# its echo on purpose, so the credit is small, measured once per connection, and
# the echoed token has to be the one sent to that connection.
MAX_LATENCY_CREDIT_MS = 300
TIME_SYNC_MAX_AGE_SECONDS = 30


def time_sync_token(sid: str) -> str:
    return fernet.encrypt(f"{sid}|{datetime.now().isoformat()}".encode("utf-8")).decode("utf-8")


async def generate_final_results(game_data: PlayGame, game_pin: str) -> dict:
    results = {}
    for i in range(len(game_data.questions)):
        redis_res = await redis.lrange(f"game_session:{game_pin}:{i}", 0, -1)
        if not redis_res:
            continue
        else:
            results[str(i)] = [json.loads(a) for a in redis_res]
    return results


async def get_question_time_left(game: PlayGame, game_pin: str) -> int | None:
    if not game.question_show or game.question_timer_stopped:
        return None
    if not 0 <= game.current_question < len(game.questions):
        return None
    started_at = await redis.get(f"game:{game_pin}:current_time")
    if started_at is None:
        return None
    elapsed = (datetime.now() - datetime.fromisoformat(started_at)).total_seconds()
    return max(0, round(float(game.questions[game.current_question].time) - elapsed))


def calculate_score(z: float, t: int) -> int:
    t = t * 1000
    res = (t - z) / t
    return int(res * 1000)


async def set_answer(game_pin: str, q_index: int, data: AnswerData, live_poll: bool = False) -> int | None:
    key = f"game_session:{game_pin}:{q_index}"
    claim = f"{key}:answered:{data.username}"
    try:
        async with redis.pipeline(transaction=True) as pipe:
            await pipe.watch(claim)
            if await pipe.exists(claim):
                return None
            pipe.multi()
            pipe.rpush(key, data.model_dump_json())
            pipe.expire(key, 7200)
            if live_poll:
                pipe.hincrby(f"{key}:poll", data.answer, 1)
                pipe.expire(f"{key}:poll", 7200)
                pipe.incr(f"{key}:poll_revision")
                pipe.expire(f"{key}:poll_revision", 7200)
            pipe.hincrby(f"game_session:{game_pin}:player_scores", data.username, data.score)
            pipe.set(claim, "1", ex=7200)
            result = await pipe.execute()
    except WatchError:
        return None

    answer_count = result[0]
    if live_poll:
        option_count = result[2]
        if result[4] != answer_count:
            # A game that was running before an update may have answers without a tally.
            entries = await redis.lrange(key, 0, -1)
            option_count = sum(AnswerData.model_validate_json(item).answer == data.answer for item in entries)
        await sio.emit(
            "poll_response",
            {"question_index": q_index, "answer": data.answer, "count": option_count},
            room=f"presenter-poll:{game_pin}",
        )
    return answer_count


def has_live_poll(question: QuizQuestion) -> bool:
    return question.type == QuizQuestionType.VOTING and not question.hide_results


def question_for_players(question: QuizQuestion) -> dict:
    """A question as the players may see it: without its solutions."""
    data = question.model_dump()
    if question.type == QuizQuestionType.VOTING:
        data["answers"] = [VotingQuizAnswer(**answer) for answer in data["answers"]]
    elif question.type == QuizQuestionType.TEXT:
        # The answers of a text question are the accepted solutions. Players only get an input field.
        data["answers"] = []
    return ReturnQuestion(**data).model_dump(mode="json")


def build_question_payload(game_data: PlayGame, question_number: int) -> dict:
    question = game_data.questions[int(question_number)]
    order_q_order = []
    if question.type == QuizQuestionType.ORDER:
        question = question.model_copy(deep=True)
        order_q_order = random.sample(
            range(len(question.answers)),
            k=len(question.answers),
        )
        question.answers = [question.answers[i] for i in order_q_order]
    translations: dict[str, dict] = {}
    if game_data.translations is not None:
        for lng, qs in game_data.translations.items():
            tls = qs[question_number]
            if question.type == QuizQuestionType.ORDER:
                tls.answers = [tls.answers[i] for i in order_q_order]
            translations[lng] = question_for_players(tls)

    return {
        "question_index": question_number,
        "question": question_for_players(question),
        "question_translations": translations if len(translations) != 0 else None,
    }


@sio.event
async def rejoin_game(sid: str, data: dict):
    redis_res = await redis.get(f"game:{data['game_pin']}")
    if redis_res is None:
        await sio.emit("game_not_found", room=sid)
        return
    try:
        d = RejoinGameData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    sid_key = f"game_session:{d.game_pin}:players:{d.username}"
    token_key = f"{sid_key}:token"
    player_token = await redis.get(token_key)
    if player_token is None or player_token != d.player_token:
        await sio.emit("rejoin_failed", room=sid)
        return
    # Refresh the token TTL, so long-lasting games stay recoverable
    await redis.set(token_key, player_token, ex=7200)
    old_sid = await redis.get(sid_key)
    encrypted_datetime = time_sync_token(sid)
    await sio.emit("time_sync", encrypted_datetime, room=sid)
    await redis.set(sid_key, sid, ex=7200)
    if old_sid is not None and old_sid != sid:
        await redis.srem(
            f"game_session:{d.game_pin}:players",
            GamePlayer(username=d.username, sid=old_sid).model_dump_json(),
        )
        await sio.leave_room(old_sid, d.game_pin)
    await redis.sadd(
        f"game_session:{d.game_pin}:players",
        GamePlayer(username=d.username, sid=sid).model_dump_json(),
    )
    game_data = PlayGame.model_validate_json(redis_res)
    session = {
        "game_pin": d.game_pin,
        "username": d.username,
        "sid_custom": sid,
        "admin": False,
    }
    await save_session(sid, sio, session)
    await sio.enter_room(sid, d.game_pin)
    await sio.emit(
        "rejoined_game",
        (game_data.to_player_data(), player_token),
        room=sid,
    )

    if game_data.finished:
        await sio.emit(
            "final_results",
            await generate_final_results(game_data, d.game_pin),
            room=sid,
        )
    elif game_data.current_question >= 0:
        replayed_results = await generate_final_results(game_data, d.game_pin)
        if game_data.question_show:
            sync_range = range(game_data.current_question)
        else:
            sync_range = range(game_data.current_question + 1)
        for i in sync_range:
            if str(i) in replayed_results:
                await sio.emit("score_sync", (replayed_results[str(i)], i), room=sid)
        current_question = game_data.questions[game_data.current_question]
        if current_question.type == QuizQuestionType.SLIDE:
            pass
        elif game_data.question_show:
            question_payload = build_question_payload(game_data, game_data.current_question)
            question_payload["time_left"] = await get_question_time_left(game_data, d.game_pin) or 0
            question_payload["answer_submitted"] = any(
                answer["username"] == d.username for answer in replayed_results.get(str(game_data.current_question), [])
            )
            await sio.emit(
                "set_question_number",
                question_payload,
                room=sid,
            )
        else:
            answer_data_list = await AnswerDataList.get_redis_or_empty(d.game_pin, str(game_data.current_question))
            await sio.emit(
                "question_results",
                (
                    answer_data_list.model_dump(mode="json"),
                    game_data.current_question,
                    {"poll": current_question.type == QuizQuestionType.VOTING, "hidden": current_question.hide_results},
                ),
                room=sid,
            )

    if not game_data.finished:
        try:
            game_session = await GameSession.get_from_redis(d.game_pin)
        except Exception:
            game_session = None
        if game_session is not None and not sio.manager.is_connected(game_session.admin, namespace="/"):
            await sio.emit("admin_disconnected", room=sid)


@sio.event
async def join_game(sid: str, data: dict):
    redis_res = await redis.get(f"game:{data['game_pin']}")
    if redis_res is None:
        await sio.emit("game_not_found", room=sid)
        return
    try:
        d = JoinGameData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    game_data = PlayGame.model_validate_json(redis_res)
    if game_data.started:
        await sio.emit("game_already_started", room=sid)
        return
    # +++ START checking captcha +++
    if game_data.captcha_enabled and d.captcha is not None:
        captcha_res = check_captcha(d.captcha)
        if not captcha_res:
            return
    # --- END checking captcha ---
    if await redis.get(f"game_session:{d.game_pin}:players:{d.username}") is not None:
        await sio.emit("username_already_exists", room=sid)
        return

    # Stable token for player
    player_token = os.urandom(16).hex()

    session = {
        "game_pin": d.game_pin,
        "username": d.username,
        "sid_custom": sid,
        "admin": False,
    }
    await save_session(sid, sio, session)
    await sio.emit(
        "joined_game",
        (game_data.to_player_data(), player_token),
        room=sid,
    )
    await redis.set(f"game_session:{d.game_pin}:players:{d.username}", sid, ex=7200)
    await redis.set(f"game_session:{d.game_pin}:players:{d.username}:token", player_token, ex=7200)
    await GamePlayer(username=d.username, sid=sid).to_player_stack(d.game_pin)

    if d.custom_field == "":
        d.custom_field = None
    if d.custom_field is not None:
        await redis.hset(
            f"game:{d.game_pin}:players:custom_fields",
            d.username,
            d.custom_field,
        )

    await sio.emit(
        "player_joined",
        {"username": d.username, "sid": sid},
        room=f"admin:{d.game_pin}",
    )
    # +++ Time-Sync +++
    encrypted_datetime = time_sync_token(sid)
    await sio.emit("time_sync", encrypted_datetime, room=sid)
    # --- Time-Sync ---
    await sio.enter_room(sid, d.game_pin)


@sio.event
async def start_game(sid: str, _data: dict):
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    game_data.started = True
    await game_data.save(session["game_pin"])
    await redis.delete(f"game_in_lobby:{game_data.user_id.hex}")
    await sio.emit("start_game", room=session["game_pin"])


@sio.event
async def register_as_admin(sid: str, data: dict):
    try:
        d = RegisterAsAdminData(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    game_pin = d.game_pin
    game_id = d.game_id
    try:
        game_data = await PlayGame.get_from_redis(game_pin)
    except (ValidationError, TypeError):
        await sio.emit("game_not_found", room=sid)
        return
    if await redis.get(f"game_session:{game_pin}") is not None:
        # only when old admin disconnected
        try:
            old_admin_sid = (await GameSession.get_from_redis(game_pin)).admin
        except Exception:
            old_admin_sid = None
        if old_admin_sid not in (None, sid) and sio.manager.is_connected(old_admin_sid, namespace="/"):
            await sio.emit("already_registered_as_admin", room=sid)
            return
    await GameSession(admin=sid, game_id=game_id, answers=[]).save(game_pin)
    can_view_poll = str(game_data.game_id) == game_id
    players = [GamePlayer.model_validate_json(p) for p in await redis.smembers(f"game_session:{game_pin}:players")]
    time_left = await get_question_time_left(game_data, game_pin)
    player_scores = {k: int(v) for k, v in (await redis.hgetall(f"game_session:{game_pin}:player_scores")).items()}
    current_answers: list[AnswerData] = []
    if 0 <= game_data.current_question < len(game_data.questions) and not game_data.finished:
        answers = await AnswerDataList.get_redis_or_empty(game_pin, str(game_data.current_question))
        current_answers = answers.root
        for answer in current_answers:
            if answer.username in player_scores:
                player_scores[answer.username] -= answer.score

    poll_counts = None
    if game_data.question_show and 0 <= game_data.current_question < len(game_data.questions):
        question = game_data.questions[game_data.current_question]
        if can_view_poll and has_live_poll(question):
            counts = Counter(answer.answer for answer in current_answers)
            poll_counts = {option.answer: counts[option.answer] for option in question.answers}

    question_results = None
    if not game_data.finished and game_data.question_results_shown:
        question_results = [answer.model_dump(mode="json") for answer in current_answers]

    final_results = await generate_final_results(game_data, game_pin) if game_data.finished else None
    session = {"game_pin": game_pin, "admin": True, "remote": False}
    await save_session(sid, sio, session)
    await sio.enter_room(sid, game_pin)
    await sio.enter_room(sid, f"admin:{d.game_pin}")
    if can_view_poll:
        await sio.enter_room(sid, f"presenter-poll:{game_pin}")
    await sio.emit(
        "registered_as_admin",
        {
            "game_id": game_id,
            "game": game_data.model_dump(mode="json"),
            "players": [p.model_dump(mode="json") for p in players],
            "time_left": time_left,
            "player_scores": player_scores,
            "answer_count": len(current_answers),
            "poll_counts": poll_counts,
            "question_results": question_results,
            "final_results": final_results,
            "results_saved": game_data.finished
            and await GameResults.objects.filter(id=game_data.game_id, user=game_data.user_id).exists(),
        },
        room=sid,
    )
    await sio.emit("admin_reconnected", room=game_pin)


@sio.event
async def get_question_results(sid: str, data: dict):
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_pin = session["game_pin"]
    answer_data_list = await AnswerDataList.get_redis_or_empty(game_pin, data["question_number"])
    game_data = await PlayGame.get_from_redis(game_pin)
    question_number = int(data["question_number"])
    if not 0 <= question_number < len(game_data.questions):
        return
    question = game_data.questions[question_number]
    if game_data.current_question == question_number:
        game_data.question_show = False
        game_data.question_results_shown = True
        await game_data.save(game_pin)
    await sio.emit(
        "question_results",
        (
            answer_data_list.model_dump(mode="json"),
            question_number,
            {"poll": question.type == QuizQuestionType.VOTING, "hidden": question.hide_results},
        ),
        room=game_pin,
    )


@sio.event
async def set_question_number(sid: str, data: str):
    # data is just a number (as a str) of the question
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_pin = session["game_pin"]
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    game_data.current_question = int(float(data))
    game_data.question_show = True
    game_data.question_results_shown = False
    game_data.question_timer_stopped = False
    await game_data.save(session["game_pin"])
    await redis.set(f"game:{session['game_pin']}:current_time", datetime.now().isoformat(), ex=7200)
    # For SLIDE-questions only the admin gets the index, the players keep their last screen
    if game_data.questions[int(float(data))].type == QuizQuestionType.SLIDE:
        await sio.emit(
            "set_question_number",
            {
                "question_index": int(float(data)),
            },
            room=sid,
        )
        return
    await sio.emit(
        "set_question_number",
        build_question_payload(game_data, int(float(data))),
        room=game_pin,
    )


@sio.event
async def submit_answer(sid: str, data: dict):
    now = datetime.now()
    try:
        d = SubmitAnswerData(**data)
    except ValidationError:
        await sio.emit("error", room=sid)
        return {"status": "invalid"}
    d.answer = str(d.answer)
    session = await get_session(sid, sio)
    question_index = int(float(d.question_index))
    if session.get("admin") or not session.get("username"):
        return {"status": "invalid"}

    game_data = await PlayGame.get_from_redis(session["game_pin"])
    already_answered = await has_already_answered(session["game_pin"], question_index, session["username"])
    if already_answered:
        await sio.emit("already_replied", room=sid)
        return {"status": "accepted"}
    if (
        not 0 <= question_index < len(game_data.questions)
        or question_index != game_data.current_question
        or game_data.finished
        or game_data.question_results_shown
        or game_data.question_timer_stopped
        or not game_data.question_show
    ):
        await sio.emit("question_not_active", room=sid)
        return {"status": "closed"}

    started_at = await redis.get(f"game:{session['game_pin']}:current_time")
    if started_at is None:
        return {"status": "retry"}
    try:
        answer_right, answer = check_answer(game_data, d)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        return {"status": "invalid"}
    latency = int(float(session.get("ping", 0)))
    time_q_started = datetime.fromisoformat(started_at)
    diff = (time_q_started - now).total_seconds() * 1000  # - timedelta(milliseconds=latency)
    score = 0
    if answer_right:
        score = calculate_score(
            abs(diff) - latency,
            int(float(game_data.questions[question_index].time)),
        )
        # An answer after the time is up gets no points, but must not cost any either
        score = max(0, min(score, 1000))
        multiplier = game_data.questions[question_index].score_multiplier
        score = score * (multiplier if multiplier is not None else 1)  # include multiplier or set 1 if unavailable
        score = round(score)
    answer_data = AnswerData(
        username=session["username"],
        answer=answer,
        right=answer_right,
        time_taken=abs(diff) - latency,
        score=score,
    )
    question = game_data.questions[question_index]
    live_poll = has_live_poll(question) and any(option.answer == answer_data.answer for option in question.answers)
    answer_count = await set_answer(
        game_pin=session["game_pin"], q_index=question_index, data=answer_data, live_poll=live_poll
    )
    if answer_count is None:
        if await has_already_answered(session["game_pin"], question_index, session["username"]):
            await sio.emit("already_replied", room=sid)
            return {"status": "accepted"}
        return {"status": "retry"}
    player_count = await redis.scard(f"game_session:{session['game_pin']}:players")
    await sio.emit("player_answer", {}, room=f"admin:{session['game_pin']}")
    if answer_count == player_count:
        game_data = await PlayGame.get_from_redis(session["game_pin"])
        if game_data.current_question == question_index:
            game_data.question_show = False
            await game_data.save(session["game_pin"])
            await sio.emit("everyone_answered", {}, room=session["game_pin"])
    return {"status": "accepted"}


@sio.event
async def get_final_results(sid: str, _data: dict):
    session: dict = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    results = await generate_final_results(game_data, session["game_pin"])
    game_data.finished = True
    await game_data.save(session["game_pin"])
    await sio.emit("final_results", results, room=session["game_pin"])


@sio.event
async def get_export_token(sid: str):
    session = await get_session(sid, sio)
    if not session["admin"]:
        return
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    results = await generate_final_results(game_data, session["game_pin"])
    token = os.urandom(32).hex()
    await redis.set(f"export_token:{token}", json.dumps(results), ex=7200)
    # The token is only valid for the game it was issued for (see export_quiz_answers).
    await redis.set(f"export_token:{token}:room", session["game_pin"], ex=7200)
    await sio.emit("export_token", token, room=sid)
    return {"token": token}


@sio.event
async def show_solutions(sid: str, _data: dict):
    session: dict = await get_session(sid, sio)
    game_data = await PlayGame.get_from_redis(session["game_pin"])
    if not session["admin"]:
        return
    game_data.question_timer_stopped = True
    await game_data.save(session["game_pin"])
    await sio.emit(
        "solutions",
        game_data.questions[game_data.current_question].model_dump(mode="json"),
        room=session["game_pin"],
    )


@sio.event
async def echo_time_sync(sid: str, data: str):
    try:
        plain = fernet.decrypt(data, ttl=TIME_SYNC_MAX_AGE_SECONDS).decode("utf-8")
    except (InvalidToken, TypeError, ValueError):
        return
    token_sid, _, then_dec = plain.partition("|")
    if token_sid != sid:
        return
    session = await get_session(sid, sio)
    if session.get("ping_measured"):
        return
    delta = datetime.now() - datetime.fromisoformat(then_dec)
    session["ping"] = max(0.0, min(MAX_LATENCY_CREDIT_MS, delta.total_seconds() * 1000))
    session["ping_measured"] = True
    await save_session(sid, sio, session)


@sio.event
async def kick_player(sid: str, data: dict):
    try:
        d = KickPlayerInput(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return

    session: dict = await get_session(sid, sio)
    if not session["admin"]:
        return

    player_sid = await redis.get(f"game_session:{session['game_pin']}:players:{d.username}")
    await redis.delete(f"game_session:{session['game_pin']}:players:{d.username}:token")
    await redis.srem(
        f"game_session:{session['game_pin']}:players",
        GamePlayer(username=d.username, sid=player_sid).model_dump_json(),
    )
    await sio.leave_room(player_sid, session["game_pin"])
    await sio.emit("kick", room=player_sid)


class _RegisterAsRemoteInput(BaseModel):
    game_pin: str
    game_id: str


@sio.event
async def register_as_remote(sid: str, data: dict):
    try:
        d = _RegisterAsRemoteInput(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    try:
        game = await PlayGame.get_from_redis(d.game_pin)
    except (ValidationError, TypeError):
        await sio.emit("game_not_found", room=sid)
        return

    time_left = await get_question_time_left(game, d.game_pin)
    question_results = None
    if game.question_results_shown and not game.finished:
        answers = await AnswerDataList.get_redis_or_empty(d.game_pin, str(game.current_question))
        question_results = answers.model_dump(mode="json")
    session = await get_session(sid, sio)
    session["game_pin"] = d.game_pin
    session["admin"] = True
    session["remote"] = True
    await save_session(sid, sio, session)
    await sio.enter_room(sid, d.game_pin)
    await sio.emit(
        "registered_as_admin",
        {
            "game_id": d.game_id,
            "game": game.model_dump_json(),
            "time_left": time_left,
            "question_results": question_results,
        },
        room=sid,
    )
    await sio.emit("control_visibility", {"visible": False}, room=f"admin:{d.game_pin}")
    await sio.enter_room(sid, f"admin:{d.game_pin}")


class _SetControlVisibilityInput(BaseModel):
    visible: bool


@sio.event
async def set_control_visibility(sid: str, data: dict):
    try:
        d = _SetControlVisibilityInput(**data)
    except ValidationError as e:
        await sio.emit("error", room=sid)
        print(e)
        return
    session: dict = await get_session(sid, sio)
    await sio.emit(
        "control_visibility",
        {"visible": d.visible},
        room=f"admin:{session['game_pin']}",
    )


@sio.event
async def save_quiz(sid: str):
    session: dict = await get_session(sid, sio)
    if not session["admin"]:
        return
    await save_quiz_to_storage(session["game_pin"])
    await sio.emit("results_saved_successfully", room=sid)
    return {"saved": True}


@sio.event
async def leave_game(sid: str):
    try:
        session = await get_session(sid, sio)
    except Exception:
        return
    if session.get("admin"):
        return
    game_pin = session.get("game_pin")
    username = session.get("username")
    if not game_pin or not username:
        return
    await redis.delete(
        f"game_session:{game_pin}:players:{username}",
        f"game_session:{game_pin}:players:{username}:token",
    )
    await redis.srem(
        f"game_session:{game_pin}:players",
        GamePlayer(username=username, sid=session.get("sid_custom")).model_dump_json(),
    )
    await sio.leave_room(sid, game_pin)
    await sio.emit("player_left", {"username": username}, room=f"admin:{game_pin}")


@sio.event
async def disconnect(sid: str, _reason: str):
    try:
        session = await get_session(sid, sio)
    except Exception:
        return
    if not session.get("admin") or session.get("remote"):
        return
    game_pin = session.get("game_pin")
    if not game_pin:
        return
    try:
        game_data = await PlayGame.get_from_redis(game_pin)
        game_session = await GameSession.get_from_redis(game_pin)
    except Exception:
        return
    if game_data.finished or game_session.admin != sid:
        return
    await sio.emit("admin_disconnected", room=game_pin)


@sio.event
async def connect(sid: str, _environ, _auth):
    session_id = os.urandom(16).hex()
    print("Connection opened with handler")
    sio_session = {"session_id": session_id}
    await sio.save_session(sid, sio_session)
    await sio.emit(
        "session_id",
        ConnectSessionIdEvent(session_id=session_id).model_dump(mode="json"),
        room=sid,
    )
