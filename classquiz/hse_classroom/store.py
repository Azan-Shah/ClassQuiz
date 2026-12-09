# SPDX-License-Identifier: MPL-2.0

"""PostgreSQL storage for private rounds and their result deliveries."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from classquiz.db import database, metadata
from classquiz.db.models import User

rooms = sa.Table(
    "hse_classroom_rooms",
    metadata,
    sa.Column("id", sa.String(32), primary_key=True),
    sa.Column("host_id", User.ormar_config.table.c.id.type, sa.ForeignKey("users.id", ondelete="SET NULL")),
    sa.Column("source_digest", sa.String(64), nullable=False),
    sa.Column("title", sa.Text, nullable=False),
    sa.Column("questions", JSONB, nullable=False),
    sa.Column("seconds", sa.Integer, nullable=False),
    sa.Column("phase", sa.String(12), nullable=False),
    sa.Column("question_index", sa.Integer, nullable=False),
    sa.Column("deadline", sa.BigInteger, nullable=False),
    sa.Column("expires_at", sa.BigInteger, nullable=False),
)

players = sa.Table(
    "hse_classroom_players",
    metadata,
    sa.Column("room_id", sa.String(32), sa.ForeignKey("hse_classroom_rooms.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("id", sa.String(32), primary_key=True),
    sa.Column("nickname", sa.String(160), nullable=False),
    sa.Column("answers", JSONB, nullable=False),
    sa.Column("delivery", sa.String(12), nullable=False),
    sa.Column("delivery_tries", sa.Integer, nullable=False),
    sa.Column("delivery_after", sa.BigInteger, nullable=False),
)

sa.Index(
    "ix_hse_classroom_delivery_due",
    players.c.delivery_after,
    players.c.room_id,
    players.c.id,
    postgresql_where=players.c.delivery == "pending",
)


async def one(statement):
    async with database.get_query_executor() as query:
        return await query.fetch_one(statement)


async def all_rows(statement):
    async with database.get_query_executor() as query:
        return await query.fetch_all(statement)


async def execute(statement):
    async with database.get_query_executor() as query:
        await query.execute(statement)
