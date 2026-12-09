# SPDX-License-Identifier: MPL-2.0

"""Deliver one durable answer set per learner, with retries after outages."""

import asyncio
import json
import time

import httpx
import sqlalchemy as sa

from classquiz.db import database

from . import security
from .store import all_rows, execute, players

CALLBACK = "/api/classroom-classquiz/v1/result"
BATCH = 25


async def claim():
    now = int(time.time())
    async with database.transaction():
        items = await all_rows(
            sa.select(players.c.room_id, players.c.id, players.c.answers, players.c.delivery_tries)
            .where(players.c.delivery == "pending", players.c.delivery_after <= now)
            .order_by(players.c.delivery_after, players.c.room_id, players.c.id)
            .limit(BATCH)
            .with_for_update(skip_locked=True)
        )
        if items:
            keys = [(item["room_id"], item["id"]) for item in items]
            await execute(
                players.update()
                .where(sa.tuple_(players.c.room_id, players.c.id).in_(keys))
                .values(
                    delivery_after=now + 90,
                    delivery_tries=players.c.delivery_tries + 1,
                )
            )
    return items


async def send(client, item):
    body = json.dumps(
        {
            "room": item["room_id"],
            "participant": item["id"],
            "answers": item["answers"],
        },
        separators=(",", ":"),
    ).encode()
    token = security.encode(security.RESULT_AUDIENCE, 90, body=security.digest(body))
    status = "pending"
    try:
        response = await client.post(
            security.hse_origin() + CALLBACK,
            content=body,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        if response.status_code == 200:
            verdict = response.json().get("status")
            if verdict in {"recorded", "ignored"}:
                status = "delivered" if verdict == "recorded" else "ignored"
        elif response.status_code in {409, 422}:
            status = "review"
    except (httpx.RequestError, ValueError, AttributeError):
        pass
    tries = item["delivery_tries"] + 1
    after = int(time.time()) + min(900, 15 * (2 ** min(tries - 1, 6)))
    await execute(
        players.update()
        .where(
            players.c.room_id == item["room_id"],
            players.c.id == item["id"],
            players.c.delivery == "pending",
            players.c.delivery_tries == tries,
        )
        .values(delivery=status, delivery_after=after if status == "pending" else 0)
    )


async def deliver_classroom_results(_context):
    if not security.enabled():
        return
    items = await claim()
    if items:
        async with httpx.AsyncClient(
            timeout=8,
            follow_redirects=False,
            trust_env=False,
            limits=httpx.Limits(max_connections=5),
        ) as client:
            for offset in range(0, len(items), 5):
                await asyncio.gather(*(send(client, item) for item in items[offset : offset + 5]))
