# SPDX-License-Identifier: MPL-2.0

"""Index owner-scoped result history and per-quiz history."""

from alembic import op

revision = "0c03f5bf9bb4"
down_revision = "3aa6ef880ce3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_game_results_owner_history", "game_results", ["user", "timestamp", "id"])
    op.create_index("ix_game_results_owner_quiz_history", "game_results", ["user", "quiz", "timestamp", "id"])


def downgrade() -> None:
    op.drop_index("ix_game_results_owner_quiz_history", table_name="game_results")
    op.drop_index("ix_game_results_owner_history", table_name="game_results")
