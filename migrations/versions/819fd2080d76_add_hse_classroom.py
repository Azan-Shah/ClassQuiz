# SPDX-License-Identifier: MPL-2.0

"""Add private HSE classroom rooms, participant answers and result delivery."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "819fd2080d76"
down_revision = "0c03f5bf9bb4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "hse_classroom_rooms",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("host_id", sa.CHAR(32), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("source_digest", sa.String(64), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("questions", postgresql.JSONB(), nullable=False),
        sa.Column("seconds", sa.Integer(), nullable=False),
        sa.Column("phase", sa.String(12), nullable=False),
        sa.Column("question_index", sa.Integer(), nullable=False),
        sa.Column("deadline", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
    )
    op.create_table(
        "hse_classroom_players",
        sa.Column(
            "room_id", sa.String(32), sa.ForeignKey("hse_classroom_rooms.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("nickname", sa.String(160), nullable=False),
        sa.Column("answers", postgresql.JSONB(), nullable=False),
        sa.Column("delivery", sa.String(12), nullable=False),
        sa.Column("delivery_tries", sa.Integer(), nullable=False),
        sa.Column("delivery_after", sa.BigInteger(), nullable=False),
    )
    op.create_index(
        "ix_hse_classroom_delivery_due",
        "hse_classroom_players",
        ["delivery_after", "room_id", "id"],
        postgresql_where=sa.text("delivery = 'pending'"),
    )


def downgrade() -> None:
    op.drop_index("ix_hse_classroom_delivery_due", table_name="hse_classroom_players")
    op.drop_table("hse_classroom_players")
    op.drop_table("hse_classroom_rooms")
