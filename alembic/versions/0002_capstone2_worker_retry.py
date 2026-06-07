"""capstone2 worker retry columns and indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-06

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # jobs: worker/retry columns
    op.add_column("jobs", sa.Column("priority", sa.Integer(), nullable=False, server_default="0"))
    op.add_column(
        "jobs",
        sa.Column(
            "run_after", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")
        ),
    )
    op.add_column(
        "jobs", sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0")
    )
    op.add_column(
        "jobs", sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5")
    )
    op.add_column("jobs", sa.Column("locked_by", sa.Text(), nullable=True))
    op.add_column("jobs", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column("jobs", sa.Column("last_error", sa.Text(), nullable=True))

    # job_attempts: worker tracking
    op.add_column("job_attempts", sa.Column("worker_id", sa.Text(), nullable=True))

    # indexes
    op.create_index("idx_jobs_ready", "jobs", ["status", "run_after", "priority", "created_at"])
    op.create_index("ix_jobs_locked_until", "jobs", ["status", "locked_until"])


def downgrade() -> None:
    op.drop_index("ix_jobs_locked_until", table_name="jobs")
    op.drop_index("idx_jobs_ready", table_name="jobs")

    op.drop_column("job_attempts", "worker_id")

    op.drop_column("jobs", "last_error")
    op.drop_column("jobs", "locked_until")
    op.drop_column("jobs", "locked_by")
    op.drop_column("jobs", "max_attempts")
    op.drop_column("jobs", "attempt_count")
    op.drop_column("jobs", "run_after")
    op.drop_column("jobs", "priority")
